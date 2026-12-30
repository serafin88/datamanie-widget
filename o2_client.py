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
from o2_auth import (
    get_credentials, login_automatically, is_trusted_origin,
    require_no_auth_protection, wait_for_manual_verification,
)
from request_budget import RequestBudget, RequestCancelled, RequestDeadlineExceeded
from o2_parser import (
    response_shape, discover_refs, parse_data, phone_numbers,
    is_datamanie, parse_candidate, resolve_credit_account,
    parse_credit_balances,
)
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
    from urllib.parse import urlparse, urlencode
    from playwright.sync_api import Error as PlaywrightError, sync_playwright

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
        # Use the full browser engine in both visible and headless modes.
        # Linux uses the distribution-managed Chromium executable.
        if sys.platform == 'win32':
            browser_options['channel'] = 'msedge'
        elif sys.platform == 'linux':
            browser_options['executable_path'] = '/usr/bin/chromium'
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
            raise OperationError(ErrorKind.BROWSER_ERROR, 'Nepodařilo se spustit systémové Chromium') from exc
        primary_error = False
        try:
            budget.checkpoint()
            page = context.pages[0] if context.pages else context.new_page()
            observed = []
            # Keep account association payloads in worker-local memory only.
            # Never include these identifiers in diagnostics or cached data.
            account_responses = {
                'customers': [],
                'dashboard-products': [],
                'open-balances': [],
            }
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
                    else:
                        # Accept only explicitly recognized account endpoints.
                        # Origin, HTTP status and redirect checks apply above.
                        account_endpoint = {
                            '/api/bffgw-crm/customers': 'customers',
                            '/api/bffgw-crm/dashboard-products': 'dashboard-products',
                            '/api/bffgw-crmfin/open-balances': 'open-balances',
                        }.get(parsed.path.rstrip('/'))
                        if account_endpoint is None:
                            return
                        ref = account_endpoint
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
                        if ref not in account_responses:
                            shape = response_shape(payload)
                            checkpoint()
                            add_candidate(ref)
                            observed.append((ref, payload))
                            if shape not in diagnosed_shapes:
                                diagnosed_shapes.add(shape)
                                diagnostic(LogEvent.WEB_RESPONSE, shape=shape)
                        else:
                            # Retain completed account responses for exact
                            # association with the selected subscription.
                            # Do not log their contents or persist them.
                            account_responses[ref].append(payload)
                            if ref == 'dashboard-products':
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
            manual_verification_completed = False
            manual_verification_started = False

            def handle_auth_protection(error):
                """Allow one user-controlled verification in visible mode."""
                nonlocal manual_verification_started
                nonlocal manual_verification_completed

                if (
                    error.kind is not ErrorKind.CAPTCHA_REQUIRED
                    or not show_browser
                    or manual_verification_started
                ):
                    raise error

                checkpoint()
                manual_verification_started = True

                # All callbacks retain the same shared budget object.
                # Never restart the browser or repeat credential submission.
                try:
                    with budget.manual_verification() as manual_budget:
                        wait_for_manual_verification(page, manual_budget)
                        checkpoint()
                except RequestDeadlineExceeded:
                    raise OperationError(
                        ErrorKind.CAPTCHA_REQUIRED,
                        "Manual verification time limit reached"
                    ) from None

                manual_verification_completed = True

            def check_auth_protection():
                """Check remote protection before further client operations."""
                checkpoint()
                try:
                    require_no_auth_protection(page, budget)
                except OperationError as error:
                    handle_auth_protection(error)

                checkpoint()

            def require_result_session():
                """Reject protected or unconfirmed result sessions."""
                checkpoint()
                require_no_auth_protection(page, budget)
                if not is_trusted_origin(page.url, 'pwsc-a-moje.o2.cz'):
                    raise OperationError(
                        ErrorKind.LOGIN_UNCONFIRMED,
                        'Result session is not confirmed'
                    )
                checkpoint()

            def navigate(url):
                """Classify confirmed Chromium offline navigation failures.

                Preserve cancellation, deadlines and existing retry policy.
                Propagate all other Playwright errors unchanged.
                """
                try:
                    return page.goto(url, wait_until='domcontentloaded', timeout=budget.timeout_ms(30000))
                except PlaywrightError as exc:
                    checkpoint()
                    if re.search(r'(?<!\S)net::ERR_INTERNET_DISCONNECTED(?:\s|$)', str(exc).splitlines()[0] if str(exc).splitlines() else ''):
                        raise OperationError(ErrorKind.NETWORK_OFFLINE, 'Network connection unavailable') from None
                    raise

            navigate('https://pwsc-a-moje.o2.cz/')
            checkpoint()
            check_auth_protection()


            empty_candidates = {}

            def remember_empty_candidate(payload, ref):
                """Retain only identity-checked intermediate records."""
                checkpoint()
                try:
                    candidate = parse_candidate(
                        payload, ref, auto=auto, phone=phone,
                        allow_empty=True,
                    )
                except (ValueError, KeyError, TypeError):
                    return

                if candidate is None:
                    return

                if (all(candidate.get(key) is None for key in (
                        'total_gb', 'remaining_gb', 'credit'))
                        and not candidate.get('expiry_iso')):
                    empty_candidates[ref] = candidate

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
                        remember_empty_candidate(payload, ref)
                        continue
                return None

            def fetch_api(url, *, maximum_ms=15000, attempts=3):
                """Fetch an approved API URL using the authenticated browser session.

                Preserve origin checks, redirect rejection and the shared
                request deadline. Optional endpoints may use a shorter
                timeout and disable navigation retries.
                """
                checkpoint()
                if not is_trusted_origin(url, 'api-a-moje.o2.cz'):
                    return {'status': 0, 'error': 'origin_rejected'}
                for retry in range(attempts):
                    try:
                        checkpoint()
                        if not is_trusted_origin(page.url, 'pwsc-a-moje.o2.cz'):
                            return {'status': 0, 'error': 'mimo samoobsluhu'}
                        checkpoint()
                        require_no_auth_protection(page, budget)
                        timeout_ms = budget.timeout_ms(maximum_ms)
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
                        require_no_auth_protection(page, budget)
                        return response
                    except (OperationError, RequestCancelled, RequestDeadlineExceeded):
                        raise
                    except Exception as exc:
                        checkpoint()
                        message = str(exc)
                        if ('Execution context was destroyed' not in message
                                and 'Cannot find context with specified id' not in message
                                and 'navigation' not in message.lower()):
                            raise
                        if retry == attempts - 1:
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

            def direct_fetch(ref):
                """Preserve the established tile request and retry policy."""
                return fetch_api(endpoint_for(ref))

            def enrich_credit_balances(values):
                """Attach independently verified prepaid monetary balances.

                Preserve the original tile amount separately because its
                standard-versus-bonus composition is not established.
                Never persist account association identifiers.
                """
                checkpoint()
                result = dict(values)
                result['credit_reported'] = result.get('credit')

                # Do not present an unclassified tile balance as standard credit.
                fields = (
                    'credit',
                    'credit_expiry_iso',
                    'bonus_credit',
                    'bonus_credit_expiry_iso',
                )
                result.update(dict.fromkeys(fields))

                # Process account responses completed since tile parsing.
                drain_completed()
                identity = resolve_credit_account(
                    account_responses['customers'],
                    account_responses['dashboard-products'],
                    result.get('dashboard_ref'),
                )
                if identity is None:
                    return result

                # Reuse observed responses without combining different snapshots.
                observed_balances = []
                for payload in account_responses['open-balances']:
                    balances = parse_credit_balances(payload, identity)
                    if any(value is not None for value in balances.values()):
                        observed_balances.append(balances)

                if observed_balances:
                    first = observed_balances[0]
                    if all(item == first for item in observed_balances):
                        result.update(first)

                    # Conflicting snapshots must not produce mixed credit values.
                    return result

                # Reserve time for processing and browser cleanup without extending
                # the original shared request deadline.
                if budget.remaining_seconds() < 5:
                    return result

                query = urlencode({
                    'channel': 'PWSC',
                    'forceCheck': 'false',
                    'customerMasterSource': 'O2PRP',
                    'cuRefNoList': identity[0],
                })
                url = api_origin + '/api/bffgw-crmfin/open-balances?' + query

                try:
                    response = fetch_api(url, maximum_ms=3000, attempts=1)
                    checkpoint()

                    # Optional HTTP and transport failures leave balances unknown.
                    if isinstance(response, dict) and response.get('status') == 200:
                        drain_completed()
                        confirmed = resolve_credit_account(
                            account_responses['customers'],
                            account_responses['dashboard-products'],
                            result.get('dashboard_ref'),
                        )
                        if confirmed == identity:
                            result.update(
                                parse_credit_balances(response.get('data'), identity)
                            )

                except (RequestCancelled, RequestDeadlineExceeded):
                    # Cancellation and the shared deadline remain terminal.
                    raise
                except PlaywrightError:
                    # Never log optional request errors containing account identifiers.
                    checkpoint()

                return result

            def finalize_result(values):
                """Return data only from an unprotected dashboard session."""
                require_result_session()
                result = enrich_credit_balances(values)
                require_result_session()
                return result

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
                            remember_empty_candidate(response.get('data'), ref)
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
                # Preserve timeout and invalid-data precedence over transport failures.
                # NETWORK_OFFLINE represents a failed network request, not proof that
                # the entire system is disconnected from the Internet.
                if any(x == 0 for x in statuses):
                    return None, 'Časový limit nebo chyba komunikace s API', (ErrorKind.TIMEOUT if any(isinstance(r, dict) and type(r.get("status")) is int and r.get("status") == 0 and r.get("error") == "timeout" for r in responses) else ErrorKind.INVALID_DATA if any(isinstance(r, dict) and type(r.get("status")) is int and r.get("status") == 0 and r.get("error") == "json_error" for r in responses) else ErrorKind.NETWORK_OFFLINE if any(isinstance(r, dict) and type(r.get("status")) is int and r.get("status") == 0 and r.get("error") == "network_error" for r in responses) else ErrorKind.OTHER), False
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
            check_auth_protection()
            values = from_observed()
            if values:
                checkpoint()
                return finalize_result(values)

            values, _, _, _ = check_data()
            if values:
                checkpoint()
                return finalize_result(values)

            # Dashboard can be logged in even when an early fetch returns 401.
            # Let the real application issue its tile request before login.
            if is_trusted_origin(page.url, 'pwsc-a-moje.o2.cz'):
                try:
                    tile = page.get_by_text('DATAMANIE', exact=True).first
                    checkpoint()
                    if tile.is_visible():
                        previous_url = page.url
                        previous_verification = manual_verification_completed
                        check_auth_protection()
                        if (page.url == previous_url
                                and manual_verification_completed == previous_verification
                                and is_trusted_origin(page.url, 'pwsc-a-moje.o2.cz')):
                            tile.click(timeout=budget.timeout_ms(5000))
                        budget.wait_ms(2500, page.wait_for_timeout)
                        check_auth_protection()
                        values = from_observed()
                        if values:
                            checkpoint()
                            return finalize_result(values)
                        values, _, _, _ = check_data()
                        if values:
                            checkpoint()
                            return finalize_result(values)
                except (OperationError, RequestCancelled, RequestDeadlineExceeded):
                    raise
                except Exception:
                    checkpoint()
                    pass

            # Never initiate sign-in from a recognized protection page.
            check_auth_protection()
            # If not authenticated, sign in with locally stored credentials.
            if (not manual_verification_completed
                    and is_trusted_origin(page.url, 'pwsc-a-moje.o2.cz')):
                for selector in ('a:has-text("Přihlásit")', 'button:has-text("Přihlásit")'):
                    link = page.locator(selector)
                    checkpoint()
                    if link.count() and link.first.is_visible():
                        check_auth_protection()
                        if manual_verification_completed:
                            break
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
            if not creds and not dashboard_signed_in and not manual_verification_completed:
                raise OperationError(ErrorKind.MISSING_CREDENTIALS, 'Chybí přihlášení: nastavte přihlašovací údaje ve widgetu')
            check_auth_protection()
            if not dashboard_signed_in and not manual_verification_completed:
                try:
                    login_submitted = login_automatically(page, creds, budget=budget)
                except OperationError as error:
                    handle_auth_protection(error)
                    login_submitted = False

                check_auth_protection()
                if not login_submitted and not manual_verification_completed:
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
                    r'nesouhlasí\s+(e-mail|heslo))', re.I)
                for _login_poll in range(12):
                    check_auth_protection()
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

            check_auth_protection()
            # O2 may still be redirecting/initializing after login.
            try:
                page.wait_for_url('**/dashboard**', timeout=budget.timeout_ms(20000))
            except (RequestCancelled, RequestDeadlineExceeded):
                raise
            except Exception:
                checkpoint()
                pass
            # Do not navigate away from an active protection page.
            check_auth_protection()
            if not is_trusted_origin(page.url, 'pwsc-a-moje.o2.cz'):
                if manual_verification_completed:
                    raise OperationError(
                        ErrorKind.LOGIN_UNCONFIRMED,
                        'Manual verification session was not retained'
                    )
                navigate('https://pwsc-a-moje.o2.cz/dashboard')
                check_auth_protection()
            budget.wait_ms(2500, page.wait_for_timeout)
            check_auth_protection()

            # Click the Datamanie card if necessary: it opens the service
            # detail and can trigger a new tile request, but changes nothing.
            if not from_observed():
                try:
                    service = page.get_by_text('DATAMANIE', exact=True).first
                    checkpoint()
                    if service.is_visible():
                        previous_url = page.url
                        previous_verification = manual_verification_completed
                        check_auth_protection()
                        if (page.url == previous_url
                                and manual_verification_completed == previous_verification
                                and is_trusted_origin(page.url, 'pwsc-a-moje.o2.cz')):
                            service.click(timeout=budget.timeout_ms(5000))
                        budget.wait_ms(2000, page.wait_for_timeout)
                        check_auth_protection()
                except (OperationError, RequestCancelled, RequestDeadlineExceeded):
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
                check_auth_protection()
                values, last, last_kind, stop_if_idle = check_data()
                if values:
                    checkpoint()
                    return finalize_result(values)
                diagnostic(LogEvent.RETRY, attempt=attempt + 1, status=last_kind.value)
                if last_kind is ErrorKind.ACCESS_DENIED:
                    break
                if stop_if_idle:
                    if not pending_responses and not completed_responses:
                        break
                budget.wait_ms(1800, page.wait_for_timeout)
            checkpoint()
            check_auth_protection()
            values = from_observed()
            if values:
                checkpoint()
                return finalize_result(values)
            checkpoint()
            if (last_kind is ErrorKind.INVALID_DATA
                    and last_transient_failure is None
                    and len(empty_candidates) == 1
                    and is_trusted_origin(page.url, 'pwsc-a-moje.o2.cz')):
                from data_validation import validate_account_data

                candidate = next(iter(empty_candidates.values()))
                result = enrich_credit_balances(candidate)
                checkpoint()

                # Metadata alone must never replace a successful record.
                validated = validate_account_data(result)
                if validated:
                    require_result_session()
                    return validated

            checkpoint()
            require_no_auth_protection(page, budget)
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
