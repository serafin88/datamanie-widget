"""O2 browser communication without Qt dependencies."""
from __future__ import annotations

import sys
import re
import json
import tempfile
from enum import Enum
from error_types import ErrorKind, OperationError
from contextlib import contextmanager
from pathlib import Path
from o2_auth import get_credentials, login_automatically, is_trusted_origin
from request_budget import RequestBudget, RequestCancelled, RequestDeadlineExceeded
from o2_parser import response_shape, discover_refs, parse_data, phone_numbers, is_datamanie, parse_candidate
from log_manager import LogEvent
from data_validation import read_json_object

def _prepare_browser_profile(profile: Path) -> None:
    """Set credentials_enable_service to false before opening the persistent profile.

    Abort on unreadable or invalid preferences. Existing saved passwords
    are left untouched.
    """
    preferences = profile / "Default" / "Preferences"
    temporary = None
    try:
        data, status = read_json_object(preferences)
        if status not in ("ok", "missing"):
            raise ValueError("Invalid browser preferences")
        if data.get("credentials_enable_service") is False:
            return

        data["credentials_enable_service"] = False
        preferences.parent.mkdir(parents=True, exist_ok=True)

        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8",
            dir=preferences.parent, prefix=".Preferences-",
            suffix=".tmp", delete=False
        ) as stream:
            temporary = Path(stream.name)
            json.dump(data, stream, ensure_ascii=False, allow_nan=False)

        temporary.replace(preferences)
        temporary = None

    except (OSError, ValueError, RecursionError):
        raise OperationError(
            ErrorKind.BROWSER_ERROR,
            "Unable to prepare protected browser profile"
        ) from None
    finally:
        if temporary is not None:
            try:
                temporary.unlink(missing_ok=True)
            except OSError:
                pass


@contextmanager
def _preserve_cleanup_error(manager, *, diagnostic):
    """Preserve the primary exception when context cleanup also fails."""
    resource = manager.__enter__()
    try:
        yield resource
    except BaseException:
        primary = sys.exc_info()
        try:
            manager.__exit__(*primary)
        except Exception:
            try:
                diagnostic(LogEvent.RESOURCE_CLEANUP_FAILED)
            except Exception:
                pass
        raise
    else:
        manager.__exit__(None, None, None)


def _close_preserving_error(close, *, primary_error, diagnostic):
    """Close a resource without replacing an explicit primary failure."""
    try:
        close()
    except Exception:
        if not primary_error:
            raise
        try:
            diagnostic(LogEvent.CONTEXT_CLEANUP_FAILED)
        except Exception:
            pass


class TransientFailureKind(Enum):
    'Internal categories for confirmed temporary request failures.'
    DEADLINE = 'deadline'
    NETWORK = 'network'
    SERVER = 'server'


class TransientRequestError(RuntimeError):
    'A request failure with an explicit transient category.'

    def __init__(self, kind: TransientFailureKind, message: str, *, error_kind: ErrorKind = ErrorKind.OTHER):
        if not isinstance(kind, TransientFailureKind):
            raise TypeError('Invalid transient failure category')
        super().__init__(message)
        self.kind = kind
        if type(error_kind) is not ErrorKind:
            raise TypeError("Invalid public error category")
        self.error_kind = error_kind


def transient_failure_kind(error):
    'Return a confirmed transient category without inspecting error text.'
    if isinstance(error, RequestDeadlineExceeded):
        return TransientFailureKind.DEADLINE
    if isinstance(error, TransientRequestError):
        return error.kind
    return None


def api_transient_failure(response):
    'Classify only explicitly recognized transport outcomes.'
    if not isinstance(response, dict):
        return None
    status = response.get('status')
    if type(status) is not int:
        return None
    if status in (500, 502, 503, 504):
        return TransientFailureKind.SERVER
    if status == 0:
        error = response.get('error')
        if error == 'timeout':
            return TransientFailureKind.DEADLINE
        if error == 'network_error':
            return TransientFailureKind.NETWORK
    return None


def combined_transient_failure(responses):
    'Require every attempted endpoint to have a confirmed transient failure.'
    kinds = [api_transient_failure(response) for response in responses]
    if not kinds or None in kinds:
        return None
    for kind in (TransientFailureKind.DEADLINE, TransientFailureKind.NETWORK, TransientFailureKind.SERVER):
        if kind in kinds:
            return kind
    return None


def fetch_account_data(budget: RequestBudget, *, dashboard_ref: str, phone: str, show_browser: bool, root: Path, diagnostic, safe_error_detail) -> dict:
    """Prefer observed tile responses, then fetch from the approved API origin.

    Direct requests use the dashboard session credentials and reject redirects.
    Diagnostics use structured events, including allowlisted schema keys,
    counts and retry categories. Do not log response bodies or credentials.
    """
    budget.checkpoint()
    if not get_credentials():
        raise OperationError(ErrorKind.MISSING_CREDENTIALS, 'Chybí přihlášení')
    budget.checkpoint()
    from collections import deque
    from urllib.parse import urlparse
    from playwright.sync_api import sync_playwright

    _prepare_browser_profile(root / 'browser-profile')
    budget.checkpoint()

    with _preserve_cleanup_error(sync_playwright(), diagnostic=diagnostic) as p:
        budget.checkpoint()
        root.mkdir(parents=True, exist_ok=True)
        browser_options = {
            'headless': not show_browser,
            'chromium_sandbox': True,
            'viewport': {'width': 1050, 'height': 800},
        }
        if sys.platform == 'win32':
            browser_options['channel'] = 'msedge'
        try:
            context = p.chromium.launch_persistent_context(
                str(root / 'browser-profile'), timeout=budget.timeout_ms(30000), **browser_options
            )
        except (RequestCancelled, RequestDeadlineExceeded):
            raise
        except Exception as exc:
            budget.checkpoint()
            if sys.platform == 'win32':
                raise OperationError(ErrorKind.BROWSER_ERROR, 'Nepodařilo se spustit Edge: ' + str(exc)) from exc
            raise OperationError(ErrorKind.BROWSER_ERROR, 'Chybí Chromium: python -m playwright install chromium') from exc
        primary_error = False
        try:
            budget.checkpoint()
            page = context.pages[0] if context.pages else context.new_page()
            observed = []
            diagnosed_shapes = set()
            auto = not dashboard_ref or dashboard_ref.lower() == 'auto'
            selected_ref = None if auto else dashboard_ref
            candidates = []
            api_origin = 'https://api-a-moje.o2.cz'
            tile_re = re.compile(r'^/api/bffgw-crm/dashboard-products/(O2PRP\.TARIFF\.[0-9]+)/tile$')

            def add_candidate(ref):
                """Collect unique subscription references in discovery order."""
                if ref not in candidates:
                    candidates.append(ref)

            def endpoint_for(ref):
                """Construct the tile endpoint for a subscription reference."""
                path = '/api/bffgw-crm/dashboard-products/' + ref + '/tile'
                return (api_origin + path
                        + '?channel=PWSC&customerMasterSource=O2PRP&forceCheck=false')

            # Preserve the first terminal callback failure so cancellation or
            # deadline expiry is raised at a worker checkpoint rather than
            # relying on exception propagation from an event callback.
            callback_terminal = None
            pending_responses = {}
            completed_responses = deque()
            seen_requests = set()

            def checkpoint():
                if callback_terminal is not None:
                    raise callback_terminal
                budget.checkpoint()

            def remember_terminal(exc):
                nonlocal callback_terminal
                if callback_terminal is None:
                    callback_terminal = exc

            def callback_failure():
                try:
                    budget.checkpoint()
                except (RequestCancelled, RequestDeadlineExceeded) as exc:
                    remember_terminal(exc)

            def observe_response(response):
                """Record matching response metadata without reading its body."""
                if callback_terminal is not None:
                    return
                try:
                    budget.checkpoint()
                    # Reject responses reached through an HTTP redirect.
                    if response.request.redirected_from is not None:
                        return
                    parsed = urlparse(response.url)
                    if not is_trusted_origin(response.url, "api-a-moje.o2.cz") or response.status != 200:
                        return
                    match = tile_re.fullmatch(parsed.path)
                    if match:
                        ref = match.group(1)
                        if selected_ref and ref != selected_ref:
                            return
                    elif parsed.path.rstrip("/") == "/api/bffgw-crm/dashboard-products":
                        ref = None
                    else:
                        return
                    budget.checkpoint()
                    request = response.request
                    if request not in seen_requests:
                        seen_requests.add(request)
                        pending_responses[request] = (response, ref)
                except (RequestCancelled, RequestDeadlineExceeded) as exc:
                    remember_terminal(exc)
                except Exception:
                    callback_failure()

            def observe_finished(request):
                """Queue a completed matching response for processing by the worker."""
                if callback_terminal is not None:
                    return
                try:
                    budget.checkpoint()
                    item = pending_responses.pop(request, None)
                    if item is not None:
                        completed_responses.append(item)
                except (RequestCancelled, RequestDeadlineExceeded) as exc:
                    remember_terminal(exc)
                except Exception:
                    callback_failure()

            def observe_failed(request):
                """Discard a failed request without accessing its response body."""
                try:
                    pending_responses.pop(request, None)
                    if callback_terminal is None:
                        budget.checkpoint()
                except (RequestCancelled, RequestDeadlineExceeded) as exc:
                    remember_terminal(exc)
                except Exception:
                    callback_failure()

            def drain_completed():
                """Read completed response bodies only from the main worker flow."""
                checkpoint()
                while completed_responses:
                    checkpoint()
                    response, ref = completed_responses.popleft()
                    try:
                        payload = response.json()
                        checkpoint()
                        if ref is not None:
                            shape = response_shape(payload)
                            checkpoint()
                            add_candidate(ref)
                            observed.append((ref, payload))
                            if shape not in diagnosed_shapes:
                                diagnosed_shapes.add(shape)
                                diagnostic(LogEvent.WEB_RESPONSE, shape=shape)
                        else:
                            refs = list(discover_refs(payload))
                            checkpoint()
                            for discovered_ref in refs:
                                add_candidate(discovered_ref)
                    except (RequestCancelled, RequestDeadlineExceeded) as exc:
                        remember_terminal(exc)
                        raise callback_terminal
                    except Exception:
                        try:
                            checkpoint()
                        except (RequestCancelled, RequestDeadlineExceeded) as exc:
                            remember_terminal(exc)
                            raise callback_terminal
                        diagnostic(LogEvent.API_RESPONSE_FAILED)
                checkpoint()

            checkpoint()
            context.on('response', observe_response)
            context.on('requestfinished', observe_finished)
            context.on('requestfailed', observe_failed)
            page.goto('https://pwsc-a-moje.o2.cz/',
                      wait_until='domcontentloaded', timeout=budget.timeout_ms(30000))
            checkpoint()


            def from_observed():
                """Try the most recently observed matching responses first."""
                checkpoint()
                drain_completed()
                for ref, payload in reversed(observed):
                    try:
                        value = parse_candidate(payload, ref, auto=auto, phone=phone)
                        if value:
                            return value
                    except (ValueError, KeyError, TypeError):
                        continue
                return None

            def direct_fetch(ref):
                """Fetch a tile in the browser session, retrying navigation interruptions."""
                checkpoint()
                url = endpoint_for(ref)
                if not is_trusted_origin(url, 'api-a-moje.o2.cz'):
                    return {'status': 0, 'error': 'origin_rejected'}
                for retry in range(3):
                    try:
                        checkpoint()
                        if not is_trusted_origin(page.url, 'pwsc-a-moje.o2.cz'):
                            return {'status': 0, 'error': 'mimo samoobsluhu'}
                        checkpoint()
                        timeout_ms = budget.timeout_ms(15000)
                        response = page.evaluate("""async ({url, timeout}) => {
                                const target = new URL(url);
                                if (window.location.origin !== 'https://pwsc-a-moje.o2.cz' ||
                                    target.origin !== 'https://api-a-moje.o2.cz' ||
                                    target.username || target.password) {
                                    return {status:0, error:'origin_rejected'};
                                }
                                const controller = new AbortController();
                                let expired = false;
                                const timer = setTimeout(() => {
                                    expired = true;
                                    controller.abort();
                                }, timeout);
                                try {
                                    const r = await fetch(url, {
                                        credentials: 'include',
                                        redirect: 'error',
                                        signal: controller.signal
                                    });
                                    if (!r.ok) return {status:r.status};
                                    const data = await r.json();
                                    return {status:r.status, data};
                                } catch (error) {
                                    return {status:0, error:expired ? 'timeout' :
                                        error instanceof SyntaxError ? 'json_error' : 'network_error'};
                                } finally {
                                    clearTimeout(timer);
                                }
                            }""", {'url': url, 'timeout': timeout_ms})
                        checkpoint()
                        return response
                    except (RequestCancelled, RequestDeadlineExceeded):
                        raise
                    except Exception as exc:
                        checkpoint()
                        message = str(exc)
                        if ('Execution context was destroyed' not in message
                                and 'Cannot find context with specified id' not in message
                                and 'navigation' not in message.lower()):
                            raise
                        if retry == 2:
                            return {'status': 0, 'error': 'stránka se přesměrovává'}
                        try:
                            page.wait_for_load_state('domcontentloaded', timeout=budget.timeout_ms(5000))
                            budget.wait_ms(900, page.wait_for_timeout)
                        except (RequestCancelled, RequestDeadlineExceeded):
                            raise
                        except Exception:
                            checkpoint()
                            pass
                return {'status': 0, 'error': 'stránka se přesměrovává'}

            last_transient_failure = None

            def check_data():
                """Prefer observed data, then query candidate tile endpoints."""
                nonlocal last_transient_failure
                last_transient_failure = None
                checkpoint()
                hit = from_observed()
                if hit:
                    return hit, 'odpověď webu', ErrorKind.OTHER, False
                refs = [selected_ref] if selected_ref else candidates[:]
                statuses = []
                responses = []
                invalid_data = False
                confirmed_mismatches = 0
                matching_phone_mismatch = False
                for ref in refs:
                    checkpoint()
                    response = direct_fetch(ref)
                    responses.append(response)
                    status = response.get('status') if isinstance(response, dict) else None
                    statuses.append(status if type(status) is int else None)
                    if type(status) is int and status == 200:
                        try:
                            hit = parse_candidate(response['data'], ref, auto=auto, phone=phone)
                            if hit:
                                return hit, 'přímý dotaz', ErrorKind.OTHER, False
                            confirmed_mismatches += 1
                            if phone and phone in phone_numbers(response["data"]):
                                matching_phone_mismatch = True
                        except (ValueError, KeyError, TypeError):
                            invalid_data = True
                            shape = response_shape(response.get('data'))
                            if shape not in diagnosed_shapes:
                                diagnosed_shapes.add(shape)
                                diagnostic(LogEvent.DIRECT_RESPONSE, shape=shape)
                last_transient_failure = combined_transient_failure(responses)
                if not statuses:
                    return None, 'Jiná chyba: API zatím neposkytlo žádný identifikátor služby', ErrorKind.OTHER, True
                if 401 in statuses:
                    return None, 'HTTP 401: relace vypršela', ErrorKind.SESSION_EXPIRED, False
                if 403 in statuses:
                    return None, 'HTTP 403: přístup zamítnut', ErrorKind.ACCESS_DENIED, False
                if any(x in (500, 502, 503, 504) for x in statuses):
                    return None, 'HTTP 503: server O2 neodpovídá', ErrorKind.SERVER_UNAVAILABLE, False
                if any(x == 0 for x in statuses):
                    return None, 'Časový limit nebo chyba komunikace s API', (ErrorKind.TIMEOUT if any(isinstance(r, dict) and type(r.get("status")) is int and r.get("status") == 0 and r.get("error") == "timeout" for r in responses) else ErrorKind.INVALID_DATA if any(isinstance(r, dict) and type(r.get("status")) is int and r.get("status") == 0 and r.get("error") == "json_error" for r in responses) else ErrorKind.OTHER), False
                if invalid_data:
                    return None, 'Invalid API data', ErrorKind.INVALID_DATA, True
                if confirmed_mismatches != len(responses):
                    return None, 'Unconfirmed API outcome', ErrorKind.OTHER, True
                return None, ('Číslo nenalezeno: nenalezen balíček Datamanie pro nastavené telefonní číslo' if phone and not matching_phone_mismatch else 'Datamanie nenalezena: nenalezen aktivní balíček Datamanie 100 GB'), (ErrorKind.PHONE_NOT_FOUND if phone and not matching_phone_mismatch else ErrorKind.PRODUCT_NOT_FOUND), True

            # Give the dashboard a moment to initialize its own API requests.
            try:
                page.wait_for_url('**/dashboard**', timeout=budget.timeout_ms(7000))
            except (RequestCancelled, RequestDeadlineExceeded):
                raise
            except Exception:
                checkpoint()
                pass
            budget.wait_ms(1800, page.wait_for_timeout)
            values = from_observed()
            if values:
                checkpoint()
                return values

            values, _, _, _ = check_data()
            if values:
                checkpoint()
                return values

            # Dashboard can be logged in even when an early fetch returns 401.
            # Let the real application issue its tile request before login.
            if is_trusted_origin(page.url, 'pwsc-a-moje.o2.cz'):
                try:
                    tile = page.get_by_text('DATAMANIE', exact=True).first
                    checkpoint()
                    if tile.is_visible():
                        tile.click(timeout=budget.timeout_ms(5000))
                        budget.wait_ms(2500, page.wait_for_timeout)
                        values = from_observed()
                        if values:
                            checkpoint()
                            return values
                        values, _, _, _ = check_data()
                        if values:
                            checkpoint()
                            return values
                except (RequestCancelled, RequestDeadlineExceeded):
                    raise
                except Exception:
                    checkpoint()
                    pass

            # If not authenticated, sign in with locally stored credentials.
            if is_trusted_origin(page.url, 'pwsc-a-moje.o2.cz'):
                for selector in ('a:has-text("Přihlásit")', 'button:has-text("Přihlásit")'):
                    link = page.locator(selector)
                    checkpoint()
                    if link.count() and link.first.is_visible():
                        link.first.click(timeout=budget.timeout_ms(5000))
                        break
            # If the account is visibly signed in, do not attempt to
            # type a password into a dashboard with no login form.
            dashboard_signed_in = False
            if is_trusted_origin(page.url, 'pwsc-a-moje.o2.cz'):
                try:
                    checkpoint()
                    dashboard_signed_in = page.get_by_text('Moje služby', exact=True).first.is_visible()
                except (RequestCancelled, RequestDeadlineExceeded):
                    raise
                except Exception:
                    checkpoint()
                    pass
            checkpoint()
            creds = get_credentials()
            checkpoint()
            if not creds and not dashboard_signed_in:
                raise OperationError(ErrorKind.MISSING_CREDENTIALS, 'Chybí přihlášení: nastavte přihlašovací údaje ve widgetu')
            if not dashboard_signed_in:
                if not login_automatically(page, creds, budget=budget):
                    raise OperationError(ErrorKind.OTHER, 'Nepodařilo se vyplnit přihlašovací formulář.')
                # Classify a wrong password only when the login page explicitly says so.
                try:
                    rejection = page.get_by_text(re.compile(r'nesprávn.{0,15}(heslo|údaje)|chybné (heslo|přihlášení)', re.I)).first
                    checkpoint()
                    if rejection.is_visible():
                        raise OperationError(ErrorKind.LOGIN_REJECTED, 'Přihlášení odmítnuto: nesprávné heslo nebo přihlašovací údaje')
                except RuntimeError:
                    raise
                except (RequestCancelled, RequestDeadlineExceeded):
                    raise
                except Exception:
                    checkpoint()
                    pass

            # Confirm login against visible O2 error text. Playwright
            # selectors use semantics and text, never screen coordinates.
            # Only report invalid credentials when the website actually
            # shows a rejection; otherwise use an uncertain category.
            if not dashboard_signed_in:
                login_error_re = re.compile(
                    r'(nesprávn.{0,45}(heslo|přihlašovac|údaj)|'
                    r'chybné?\s+(heslo|přihlášen|údaj)|'
                    r'neplatné?\s+(heslo|přihlašovac|údaj)|'
                    r'nesouhlasí\s+(e-mail|heslo)|'
                    r'zkuste\s+to\s+znovu)', re.I)
                for _login_poll in range(12):
                    try:
                        checkpoint()
                        if page.get_by_text(login_error_re).first.is_visible():
                            raise OperationError(ErrorKind.LOGIN_REJECTED, 'Přihlášení odmítnuto: nesprávné heslo nebo přihlašovací údaje')
                        # Check dashboard only for early exit, never infer
                        # successful login solely from a redirect.
                        if is_trusted_origin(page.url, 'pwsc-a-moje.o2.cz'):
                            break
                        budget.wait_ms(650, page.wait_for_timeout)
                    except RuntimeError:
                        raise
                    except (RequestCancelled, RequestDeadlineExceeded):
                        raise
                    except Exception:
                        checkpoint()
                        pass

            # O2 may still be redirecting/initializing after login.
            try:
                page.wait_for_url('**/dashboard**', timeout=budget.timeout_ms(20000))
            except (RequestCancelled, RequestDeadlineExceeded):
                raise
            except Exception:
                checkpoint()
                pass
            if not is_trusted_origin(page.url, 'pwsc-a-moje.o2.cz'):
                page.goto('https://pwsc-a-moje.o2.cz/dashboard',
                          wait_until='domcontentloaded', timeout=budget.timeout_ms(30000))
            budget.wait_ms(2500, page.wait_for_timeout)

            # Click the Datamanie card if necessary: it opens the service
            # detail and can trigger a new tile request, but changes nothing.
            if not from_observed():
                try:
                    service = page.get_by_text('DATAMANIE', exact=True).first
                    checkpoint()
                    if service.is_visible():
                        service.click(timeout=budget.timeout_ms(5000))
                        budget.wait_ms(2000, page.wait_for_timeout)
                except (RequestCancelled, RequestDeadlineExceeded):
                    raise
                except Exception:
                    checkpoint()
                    pass

            # Do not mislabel an unsuccessful sign-in as 'missing API
            # identifier'. Verify that the application reached the
            # dashboard, or allow a valid API response captured above.
            if not dashboard_signed_in and not is_trusted_origin(page.url, 'pwsc-a-moje.o2.cz'):
                raise OperationError(ErrorKind.LOGIN_UNCONFIRMED, 'Přihlášení nebylo potvrzeno; formulář nebo relace O₂ nereaguje')

            last = 'žádná odpověď'
            for attempt in range(8):
                checkpoint()
                values, last, last_kind, stop_if_idle = check_data()
                if values:
                    checkpoint()
                    return values
                diagnostic(LogEvent.RETRY, attempt=attempt + 1, status=last_kind.value)
                if last_kind is ErrorKind.ACCESS_DENIED:
                    break
                if stop_if_idle:
                    if not pending_responses and not completed_responses:
                        break
                budget.wait_ms(1800, page.wait_for_timeout)
            checkpoint()
            values = from_observed()
            if values:
                checkpoint()
                return values
            checkpoint()
            if last_transient_failure is not None:
                raise TransientRequestError(last_transient_failure, 'API nevrátilo data (poslední stav: ' + last + ')', error_kind=last_kind)
            raise OperationError(last_kind, 'API nevrátilo data (poslední stav: ' + last + ')')
        except BaseException:
            primary_error = True
            raise
        finally:
            _close_preserving_error(context.close, primary_error=primary_error, diagnostic=diagnostic)
            if not primary_error:
                checkpoint()
