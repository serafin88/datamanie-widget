"""Datamanie desktop widget, Windows and Linux (PySide6).

Start with --demo for mock values. Live mode uses a separate Playwright
browser profile and reads the O2 API from the authenticated web page.
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timedelta
from pathlib import Path
import os
import subprocess
import re
import shutil
import threading
from typing import Any
from o2_auth import get_credentials, configure_credentials, clear_credentials, login_automatically, save_credentials

from PySide6.QtCore import Qt, QThread, Signal, QTimer, QPoint
from PySide6.QtGui import QColor, QFont, QPainter, QPen, QActionGroup
from PySide6.QtWidgets import (QApplication, QFrame, QHBoxLayout, QLabel, QMenu,
                               QPushButton, QVBoxLayout, QWidget, QGridLayout, QDialog, QFormLayout, QLineEdit, QDialogButtonBox, QMessageBox)

from translations import tr, set_language, display_number, display_date, display_credit, display_percent

APP_NAME = 'Datamanie Widget'
BG = '#fcfcfc'
TEXT = '#141414'
MUTED = '#676767'
BLUE = '#188fe5'


# Explicit labels keep the Czech UI independent of the operating system locale.
BUTTON_LABELS = {'Ok': 'OK', 'Save': 'Uložit', 'Cancel': 'Zrušit',
                 'Yes': 'Ano', 'No': 'Ne', 'Close': 'Zavřít'}


def localize_buttons(box):
    """Translate standard buttons without changing their roles or results."""
    for name, label in BUTTON_LABELS.items():
        button = box.button(getattr(box.StandardButton, name))
        if button is not None:
            button.setText(tr(label))


def message_box(parent, title, text, icon, buttons=QMessageBox.Ok):
    """Show a localized modal message with a safe default for questions."""
    box = QMessageBox(parent)
    box.setIcon(icon)
    box.setWindowTitle(title)
    box.setText(text)
    box.setStandardButtons(buttons)
    localize_buttons(box)
    if buttons & QMessageBox.No:
        box.setDefaultButton(QMessageBox.No)
    return box.exec()


def show_information(parent, title, text, buttons=QMessageBox.Ok):
    """Show a localized informational dialog."""
    return message_box(parent, title, text, QMessageBox.Information, buttons)


def show_warning(parent, title, text, buttons=QMessageBox.Ok):
    """Show a localized warning dialog."""
    return message_box(parent, title, text, QMessageBox.Warning, buttons)


def show_critical(parent, title, text, buttons=QMessageBox.Ok):
    """Show a localized critical error dialog."""
    return message_box(parent, title, text, QMessageBox.Critical, buttons)


def show_question(parent, title, text, buttons=QMessageBox.Yes | QMessageBox.No):
    """Ask for confirmation using localized buttons."""
    return message_box(parent, title, text, QMessageBox.Question, buttons)


def config_root() -> Path:
    """Resolve the platform-specific configuration directory."""
    if sys.platform == 'win32':
        import os
        return Path(os.environ.get('APPDATA', str(Path.home()))) / 'DatamanieWidget'
    return Path.home() / '.config' / 'datamanie-widget'

ROOT = config_root()
CONFIG = ROOT / 'settings.json'
CACHE = ROOT / 'last_data.json'


def load_json(path: Path, default: dict) -> dict:
    """Read JSON or return the supplied default when unavailable."""
    try:
        return json.loads(path.read_text(encoding='utf-8'))
    except (FileNotFoundError, ValueError, OSError):
        return default.copy()


def write_json(path: Path, data: dict) -> None:
    """Write JSON configuration or cached data to disk."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix('.tmp')
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')
    tmp.replace(path)


def diagnostic(message: str) -> None:
    """Optional shape-only log, activated with DATAMANIE_DEBUG=1."""
    if os.environ.get('DATAMANIE_DEBUG') != '1' and not load_json(CONFIG, {}).get('diagnostics_enabled', False):
        return
    try:
        ROOT.mkdir(parents=True, exist_ok=True)
        with (ROOT / 'diagnostic.log').open('a', encoding='utf-8') as stream:
            stream.write(datetime.now().isoformat(sep=' ', timespec='seconds') + ' ' + message + '\n')
    except OSError:
        pass
    if os.environ.get('DATAMANIE_CONSOLE') == '1':
        try:
            print('O2 diagnostics:', message, flush=True)
        except Exception:
            pass


# Public-facing errors are short and deliberately avoid request URLs or account data.
def classify_error(message: str) -> tuple[str, str]:
    """Return (short UI label, diagnostic category); uncertain cases remain generic."""
    m = message.lower()
    if 'nepovolená přihlašovací doména' in m:
        return 'Nepovolená doména', 'login_origin_blocked'
    if 'číslo nenalezeno' in m or 'nenalezen balíček datamanie pro nastavené telefonní číslo' in m:
        return 'Číslo nenalezeno', 'phone_not_found'
    if 'nenalezen aktivní balíček datamanie' in m or 'datamanie nenalezena' in m:
        return 'Datamanie nenalezena', 'product_not_found'
    if 'chybí přihlášení' in m:
        return 'Chybí přihlášení', 'missing_credentials'
    if 'přihlášení nebylo potvrzeno' in m:
        return 'Přihlášení neověřeno', 'login_unconfirmed'
    if 'přihlášení odmítnuto' in m or 'nesprávné heslo' in m:
        return 'Chybné přihlášení', 'login_rejected'
    if '401' in m or 'relace vypršela' in m:
        return 'Přihlášení vypršelo', 'session_expired'
    if '403' in m:
        return 'Přístup zamítnut', 'access_denied'
    if any(k in m for k in ('internet není dostupný', 'name_not_resolved', 'err_internet_disconnected', 'network is unreachable', 'getaddrinfo failed')):
        return 'Bez připojení', 'network_offline'
    if any(k in m for k in ('http 500', 'http 502', 'http 503', 'http 504', 'server o2 neodpovídá')):
        return 'O₂ nedostupné', 'server_unavailable'
    if any(k in m for k in ('timeout', 'timed out', 'časový limit')):
        return 'Časový limit', 'timeout'
    if any(k in m for k in ('neplatné hodnoty datového', 'json', 'očekávaný datový balíček')):
        return 'Chyba dat O₂', 'invalid_data'
    if 'nepodařilo se spustit edge' in m or 'chybí chromium' in m:
        return 'Chyba prohlížeče', 'browser_error'
    return 'Jiná chyba', 'other'



def error_advice(category: str) -> str:
    """Return fixed Czech recovery guidance, never raw exception content."""
    return {
        'phone_not_found': 'Zkontrolujte filtr telefonního čísla.',
        'product_not_found': 'Ověřte aktivní balíček v Moje O₂.',
        'missing_credentials': 'Nastavte e-mail a heslo.',
        'login_rejected': 'Zkontrolujte e-mail a heslo.',
        'login_unconfirmed': 'Ověřte přihlášení v Moje O₂.',
        'session_expired': 'Zkuste nastavit přihlašovací údaje znovu.',
        'network_offline': 'Zkontrolujte připojení k internetu.',
        'server_unavailable': 'Zkuste aktualizaci později.',
        'login_origin_blocked': 'Přihlášení bylo z bezpečnostních důvodů zastaveno.',
        'browser_error': 'Zkontrolujte instalaci Microsoft Edge.',
    }.get(category, 'Zkuste aktualizaci později nebo otevřete diagnostiku.')


def safe_error_detail(message: str) -> str:
    """Return only a predefined category; never reproduce exception text."""
    return classify_error(message or '')[1]


def number(n: float, decimals: int = 2) -> str:
    """Format a display number using the selected language."""
    return display_number(n, decimals)


def _walk_containers(value, depth=0):
    """Walk JSON containers; no personal data is logged or persisted."""
    if depth > 24:
        return
    if isinstance(value, dict):
        yield value
        for child in value.values():
            if isinstance(child, (dict, list)):
                yield from _walk_containers(child, depth + 1)
    elif isinstance(value, list):
        for child in value:
            if isinstance(child, (dict, list)):
                yield from _walk_containers(child, depth + 1)


def response_shape(data: Any) -> str:
    """Safe diagnostic: schema names and counts only; NEVER values or URLs."""
    if not isinstance(data, (dict, list)):
        return 'unexpected response type'
    nodes = list(_walk_containers(data))
    names = ('dashboardProducts', 'consumptionInfo',
             'coreProductConsumptionInfo', 'consumptionBalances',
             'balances', 'availableAmount', 'billingInfo')
    counts = {name: sum(name in node for node in nodes) for name in names}
    top = ','.join(name for name in names if name in data) if isinstance(data, dict) else 'list'
    return 'root keys=[' + top + '], occurrences=' + str(counts)


def parse_data(data: dict[str, Any]) -> dict:
    """Find data balance anywhere inside O2 JSON, with legacy layouts supported."""
    if not isinstance(data, dict):
        raise ValueError('API nevrátilo JSON objekt.')
    candidates = []
    billing = None
    for node in _walk_containers(data):
        if 'currentOpenBalance' in node and billing is None:
            billing = node.get('currentOpenBalance')
        if (node.get('balanceElementType') == 'data'
                and node.get('balanceElementUOM') == 'kB'
                and 'grantedAmount' in node and 'availableAmount' in node):
            candidates.append(node)
    if not candidates:
        raise ValueError('O₂ odpověď neobsahuje očekávaný datový balíček.')
    # For Datamanie only one data balance is expected; favor the 100 GiB allowance.
    bal = next((v for v in candidates if abs(float(v['grantedAmount']) - 104857600) < 1), candidates[0])
    total = float(bal['grantedAmount']) / 1048576
    available = float(bal['availableAmount']) / 1048576
    if total <= 0 or not 0 <= available <= total:
        raise ValueError('Neplatné hodnoty datového balíčku.')
    expiry = bal.get('validTo') or ''
    if expiry:
        try:
            expiry = datetime.fromisoformat(expiry).strftime('%d.%m.%Y')
        except ValueError:
            pass
    return {
        'total_gb': total,
        'remaining_gb': available,
        'credit': billing,
        'expiry': expiry or '—',
        'expiry_iso': bal.get('validTo', ''),
        'updated_at': datetime.now().astimezone().isoformat(timespec='seconds'),
    }


def format_expiry(value: Any) -> str:
    """Format cached dates for display without changing their stored representation."""
    if value is None or str(value).strip() in ('', '—'):
        return '—'
    raw = str(value).strip()
    try:
        if 'T' in raw:
            return display_date(datetime.fromisoformat(raw))
        return display_date(datetime.strptime(raw.replace(' ', ''), '%d.%m.%Y'))
    except ValueError:
        return raw


def discover_refs(payload: Any) -> list[str]:
    """Find service refs in O2's dashboard listing (no raw values are logged)."""
    refs = []
    for node in _walk_containers(payload):
        for field in ('dashboardProductRefNo', 'productRefNo'):
            ref = node.get(field)
            if (isinstance(ref, str)
                    and re.fullmatch(r'O2PRP\.TARIFF\.[0-9]+', ref)
                    and ref not in refs):
                refs.append(ref)
    return refs


def normalize_phone(value: str) -> str:
    """Normalize a Czech mobile number without logging or exposing it."""
    digits = re.sub(r'\D', '', value or '')
    if len(digits) == 9:
        digits = '420' + digits
    if len(digits) != 12 or not digits.startswith('420'):
        raise ValueError('Zadej české telefonní číslo (9 číslic nebo +420…).')
    return digits


def phone_numbers(payload: Any) -> set[str]:
    """Search the API response for subscriber phone identifiers."""
    found = set()
    for node in _walk_containers(payload):
        for field in ('displayIdentifier', 'mainIdentifier', 'msisdn'):
            raw = node.get(field)
            if not isinstance(raw, str):
                continue
            try:
                found.add(normalize_phone(raw))
            except ValueError:
                pass
    return found


def is_datamanie(payload: Any) -> bool:
    """Only accept the specific Datamanie 100 GB pack, not another O2 service."""
    return any(str(node.get('productCode', '')) == '-1900182'
               or node.get('displayName') == 'Balíček 100 GB dat'
               for node in _walk_containers(payload))


class FetchThread(QThread):
    """Fetch account data off the GUI thread using the authenticated browser."""
    result = Signal(dict)
    error = Signal(str)

    def __init__(self, dashboard_ref: str, show_browser: bool = False, phone: str = '', parent=None):
        """Initialize worker request parameters."""
        super().__init__(parent)
        self.dashboard_ref = dashboard_ref
        self.show_browser = show_browser
        self.phone = phone

    def run(self):
        """Capture O2's own tile response; fall back to a same-origin fetch.

        Debug messages contain only status codes, never cookies, tokens or bodies.
        """
        try:
            if not get_credentials():
                raise RuntimeError('Chybí přihlášení')
            from urllib.parse import urlparse
            from playwright.sync_api import sync_playwright

            with sync_playwright() as p:
                ROOT.mkdir(parents=True, exist_ok=True)
                browser_options = {
                    'headless': not self.show_browser,
                    'viewport': {'width': 1050, 'height': 800},
                }
                if sys.platform == 'win32':
                    browser_options['channel'] = 'msedge'
                try:
                    context = p.chromium.launch_persistent_context(
                        str(ROOT / 'browser-profile'), **browser_options
                    )
                except Exception as exc:
                    if sys.platform == 'win32':
                        raise RuntimeError('Nepodařilo se spustit Edge: ' + str(exc)) from exc
                    raise RuntimeError('Chybí Chromium: python -m playwright install chromium') from exc
                try:
                    page = context.pages[0] if context.pages else context.new_page()
                    observed = []
                    diagnosed_shapes = set()
                    auto = not self.dashboard_ref or self.dashboard_ref.lower() == 'auto'
                    selected_ref = None if auto else self.dashboard_ref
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

                    def observe_response(response):
                        """Inspect matching O2 responses and collect candidate subscription data."""
                        try:
                            parsed = urlparse(response.url)
                            if parsed.hostname != 'api-a-moje.o2.cz' or response.status != 200:
                                return
                            match = tile_re.fullmatch(parsed.path)
                            if match:
                                ref = match.group(1)
                                if selected_ref and ref != selected_ref:
                                    return
                                payload = response.json()
                                add_candidate(ref)
                                observed.append((ref, payload))
                                if response_shape(payload) not in diagnosed_shapes:
                                    shape = response_shape(payload)
                                    diagnosed_shapes.add(shape)
                                    diagnostic('web response: ' + shape)
                            elif parsed.path.rstrip('/') == '/api/bffgw-crm/dashboard-products':
                                for ref in discover_refs(response.json()):
                                    add_candidate(ref)
                        except Exception as exc:
                            diagnostic('API response could not be processed')

                    context.on('response', observe_response)
                    page.goto('https://pwsc-a-moje.o2.cz/',
                              wait_until='domcontentloaded', timeout=45000)

                    def parse_candidate(payload, ref):
                        """Validate the tariff and optional phone filter before parsing data."""
                        if auto and not is_datamanie(payload):
                            return None
                        if self.phone:
                            numbers = phone_numbers(payload)
                            # A matched number is required: don't silently pick another SIM.
                            if self.phone not in numbers:
                                return None
                        values = parse_data(payload)
                        values['dashboard_ref'] = ref
                        if self.phone:
                            values['phone'] = self.phone
                        return values

                    def from_observed():
                        """Try the most recently observed matching responses first."""
                        for ref, payload in reversed(observed):
                            try:
                                value = parse_candidate(payload, ref)
                                if value:
                                    return value
                            except (ValueError, KeyError, TypeError):
                                continue
                        return None

                    def direct_fetch(ref):
                        """Fetch a tile in the browser session, retrying navigation interruptions."""
                        url = endpoint_for(ref)
                        for retry in range(3):
                            try:
                                if urlparse(page.url).hostname != 'pwsc-a-moje.o2.cz':
                                    return {'status': 0, 'error': 'mimo samoobsluhu'}
                                return page.evaluate("""async (url) => {
                                    try {
                                        const r = await fetch(url, {credentials: 'include'});
                                        if (!r.ok) return {status:r.status};
                                        return {status:r.status, data:await r.json()};
                                    } catch (e) { return {status:0, error:String(e)}; }
                                }""", url)
                            except Exception as exc:
                                message = str(exc)
                                if ('Execution context was destroyed' not in message
                                        and 'Cannot find context with specified id' not in message
                                        and 'navigation' not in message.lower()):
                                    raise
                                if retry == 2:
                                    return {'status': 0, 'error': 'stránka se přesměrovává'}
                                try:
                                    page.wait_for_load_state('domcontentloaded', timeout=5000)
                                    page.wait_for_timeout(900)
                                except Exception:
                                    pass
                        return {'status': 0, 'error': 'stránka se přesměrovává'}

                    def check_data():
                        """Prefer observed data, then query candidate tile endpoints."""
                        hit = from_observed()
                        if hit:
                            return hit, 'odpověď webu'
                        refs = [selected_ref] if selected_ref else candidates[:]
                        statuses = []
                        for ref in refs:
                            response = direct_fetch(ref)
                            statuses.append(response.get('status'))
                            if response.get('status') == 200:
                                try:
                                    hit = parse_candidate(response['data'], ref)
                                    if hit:
                                        return hit, 'přímý dotaz'
                                except (ValueError, KeyError, TypeError):
                                    shape = response_shape(response.get('data'))
                                    if shape not in diagnosed_shapes:
                                        diagnosed_shapes.add(shape)
                                        diagnostic('direct response: ' + shape)
                        if not statuses:
                            return None, 'Jiná chyba: API zatím neposkytlo žádný identifikátor služby'
                        if 401 in statuses:
                            return None, 'HTTP 401: relace vypršela'
                        if 403 in statuses:
                            return None, 'HTTP 403: přístup zamítnut'
                        if any(x in (500, 502, 503, 504) for x in statuses):
                            return None, 'HTTP 503: server O2 neodpovídá'
                        if any(x == 0 for x in statuses):
                            return None, 'Časový limit nebo chyba komunikace s API'
                        return None, ('Číslo nenalezeno: nenalezen balíček Datamanie pro nastavené telefonní číslo' if self.phone else 'Datamanie nenalezena: nenalezen aktivní balíček Datamanie 100 GB')

                    # Give the dashboard a moment to initialize its own API requests.
                    try:
                        page.wait_for_url('**/dashboard**', timeout=7000)
                    except Exception:
                        pass
                    page.wait_for_timeout(1800)
                    values = from_observed()
                    if values:
                        self.result.emit(values)
                        return

                    values, _ = check_data()
                    if values:
                        self.result.emit(values)
                        return

                    # Dashboard can be logged in even when an early fetch returns 401.
                    # Let the real application issue its tile request before login.
                    if urlparse(page.url).hostname == 'pwsc-a-moje.o2.cz':
                        try:
                            tile = page.get_by_text('DATAMANIE', exact=True).first
                            if tile.is_visible(timeout=2500):
                                tile.click(timeout=5000)
                                page.wait_for_timeout(2500)
                                values = from_observed()
                                if values:
                                    self.result.emit(values)
                                    return
                                values, _ = check_data()
                                if values:
                                    self.result.emit(values)
                                    return
                        except Exception:
                            pass

                    # If not authenticated, sign in with locally stored credentials.
                    if urlparse(page.url).hostname == 'pwsc-a-moje.o2.cz':
                        for selector in ('a:has-text("Přihlásit")', 'button:has-text("Přihlásit")'):
                            link = page.locator(selector)
                            if link.count() and link.first.is_visible():
                                link.first.click(timeout=5000)
                                break
                    # If the account is visibly signed in, do not attempt to
                    # type a password into a dashboard with no login form.
                    dashboard_signed_in = False
                    if urlparse(page.url).hostname == 'pwsc-a-moje.o2.cz':
                        try:
                            dashboard_signed_in = page.get_by_text('Moje služby', exact=True).first.is_visible(timeout=1500)
                        except Exception:
                            pass
                    creds = get_credentials()
                    if not creds and not dashboard_signed_in:
                        raise RuntimeError('Chybí přihlášení: spusť py app.py --setup')
                    if not dashboard_signed_in:
                        if not login_automatically(page, creds):
                            raise RuntimeError('Nepodařilo se vyplnit přihlašovací formulář.')
                        # Classify a wrong password only when the login page explicitly says so.
                        try:
                            rejection = page.get_by_text(re.compile(r'nesprávn.{0,15}(heslo|údaje)|chybné (heslo|přihlášení)', re.I)).first
                            if rejection.is_visible(timeout=1200):
                                raise RuntimeError('Přihlášení odmítnuto: nesprávné heslo nebo přihlašovací údaje')
                        except RuntimeError:
                            raise
                        except Exception:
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
                                if page.get_by_text(login_error_re).first.is_visible(timeout=350):
                                    raise RuntimeError('Přihlášení odmítnuto: nesprávné heslo nebo přihlašovací údaje')
                                # Check dashboard only for early exit, never infer
                                # successful login solely from a redirect.
                                if urlparse(page.url).hostname == 'pwsc-a-moje.o2.cz':
                                    break
                                page.wait_for_timeout(650)
                            except RuntimeError:
                                raise
                            except Exception:
                                pass

                    # O2 may still be redirecting/initializing after login.
                    try:
                        page.wait_for_url('**/dashboard**', timeout=20000)
                    except Exception:
                        pass
                    if urlparse(page.url).hostname != 'pwsc-a-moje.o2.cz':
                        page.goto('https://pwsc-a-moje.o2.cz/dashboard',
                                  wait_until='domcontentloaded', timeout=45000)
                    page.wait_for_timeout(2500)

                    # Click the Datamanie card if necessary: it opens the service
                    # detail and can trigger a new tile request, but changes nothing.
                    if not from_observed():
                        try:
                            service = page.get_by_text('DATAMANIE', exact=True).first
                            if service.is_visible(timeout=2000):
                                service.click(timeout=5000)
                                page.wait_for_timeout(2000)
                        except Exception:
                            pass

                    # Do not mislabel an unsuccessful sign-in as 'missing API
                    # identifier'. Verify that the application reached the
                    # dashboard, or allow a valid API response captured above.
                    if not dashboard_signed_in and urlparse(page.url).hostname != 'pwsc-a-moje.o2.cz':
                        raise RuntimeError('Přihlášení nebylo potvrzeno; formulář nebo relace O₂ nereaguje')

                    last = 'žádná odpověď'
                    for attempt in range(8):
                        if self.isInterruptionRequested():
                            return
                        values, last = check_data()
                        if values:
                            self.result.emit(values)
                            return
                        diagnostic(f'attempt {attempt+1}/8, status {safe_error_detail(last)}')
                        if ('HTTP 403' in last or 'Jiná chyba: API zatím' in last
                                or 'Číslo nenalezeno' in last or 'Datamanie nenalezena' in last):
                            break
                        page.wait_for_timeout(1800)
                    raise RuntimeError('API nevrátilo data (poslední stav: ' + last + ')')
                finally:
                    context.close()
        except Exception as exc:
            self.error.emit(str(exc))

class ProgressTrack(QFrame):
    """Notify the widget when the track receives its final layout geometry."""

    resized = Signal()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.resized.emit()


class Widget(QWidget):
    """Display account data and coordinate UI state and background refreshes."""
    def __init__(self, demo: bool, show_browser: bool = False):
        """Initialize widget state, controls and refresh timers."""
        super().__init__()
        self.demo = demo
        self.show_browser = show_browser
        self.settings = load_json(CONFIG, {'dashboard_ref': 'auto', 'phone': '', 'x': None, 'y': None, 'theme': 'light'})
        self.language = self.settings.get('language', initial_language())
        if self.language not in ('cs', 'en'):
            self.language = 'cs'
        set_language(self.language)
        self.interval = self.settings.get('refresh_minutes', 15)
        if type(self.interval) is not int or self.interval not in (5, 10, 15, 30, 60):
            self.interval = 15
        self.configured = demo or bool(get_credentials())
        self.blocked = bool(self.settings.get('session_reset_pending', False))
        self.theme = self.settings.get('theme', 'light')
        if self.theme not in ('light', 'dark'):
            self.theme = 'light'
        self._labels = []
        self.scale = self.settings.get("widget_scale", 100)
        if self.scale not in (50, 75, 100, 125, 150, 175, 200):
            self.scale = 100
        self.fetching = False
        self.paused = bool(self.settings.get('paused', False))
        self.last_error = False
        self.error_label = ''
        self.values = ({'remaining_gb': 80.25, 'total_gb': 100, 'credit': 408,
                        'expiry': '20.11.2026', 'updated_at': None}
                       if demo else load_json(CACHE, {}))
        if not self.configured or self.blocked:
            self.values = {}
        cache_ref = self.values.get('dashboard_ref')
        configured_ref = self.settings.get('dashboard_ref', 'auto')
        if cache_ref and configured_ref not in ('auto', cache_ref):
            self.values = {}
        if self.settings.get('phone') and self.values.get('phone') != self.settings.get('phone'):
            self.values = {}
        self.fetcher = None
        self.drag_start = None
        self.setWindowTitle(APP_NAME)
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setFixedSize(self.px(280), self.px(250))
        self.build_ui()
        self.update_values()
        if self.settings.get('x') is not None:
            self.move(int(self.settings['x']), int(self.settings['y']))
        self.keep_on_screen()
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.refresh)
        if self.configured and not self.blocked and not self.paused and not demo:
            self.timer.start(self.interval * 60 * 1000)
        self.age_timer = QTimer(self)
        self.age_timer.timeout.connect(self.update_status)
        self.age_timer.start(60 * 1000)
        # Poll the effective DPR and debounce Windows display scaling changes.
        self._dpi_last = None
        self._dpi_timer = QTimer(self)
        self._dpi_timer.setInterval(250)
        self._dpi_timer.timeout.connect(self._poll_dpi)
        self._dpi_timer.start()
        self._dpi_rebuild_timer = QTimer(self)
        self._dpi_rebuild_timer.setSingleShot(True)
        self._dpi_rebuild_timer.setInterval(600)
        self._dpi_rebuild_timer.timeout.connect(self._dpi_rebuild)
        if not demo and not self.paused and self.configured and not self.blocked:
            QTimer.singleShot(500, self.refresh)

    def _dpi_signature(self):
        """Read effective window and screen DPI and logical screen geometry."""
        window = self.windowHandle()
        screen = window.screen() if window else None
        if screen is None:
            return None
        return (round(window.devicePixelRatio(), 3), round(screen.devicePixelRatio(), 3),
                round(screen.logicalDotsPerInch(), 2), round(screen.physicalDotsPerInch(), 2),
                screen.geometry().width(), screen.geometry().height())

    def _poll_dpi(self):
        """Detect DPI transitions and debounce the Windows rendering workaround."""
        current = self._dpi_signature()
        if current != self._dpi_last:
            diagnostic(f'DPI transition old={self._dpi_last} new={current}')
            previous = self._dpi_last
            self._dpi_last = current
            if sys.platform == "win32" and previous is not None and current is not None and previous[:2] != current[:2]:
                self._dpi_rebuild_timer.start()

    def _dpi_rebuild(self):
        """Restore rendering after a Windows DPI transition (BUG-01).

        A distinct temporary size is intentional: repainting or rebuilding at
        the same size did not reliably repair clipping. Keep both transitions
        and the debounce delay unless dynamic DPI regression tests pass.
        Neither temporary size nor position is persisted by this operation.
        See docs/DPI_WORKAROUND.md for the investigation and validation.
        """
        if not self.isVisible():
            return
        if self.drag_start is not None or QApplication.activePopupWidget() is not None or QApplication.activeModalWidget() is not None:
            self._dpi_rebuild_timer.start()
            return
        selected = self.scale
        position = self.pos()
        diagnostic(f'DPI workaround start scale={selected}')
        try:
            self.set_scale(90, force=True)
        finally:
            self.set_scale(selected, force=True)
            self.move(position)
            self.keep_on_screen()
            self.update()
        diagnostic(f'DPI workaround end scale={self.scale}')

    def px(self, value):
        """Scale logical pixels; Qt handles system DPI independently."""
        return round(value * self.scale / 100)

    def keep_on_screen(self):
        """Clamp the widget position to the available logical screen area."""
        screen = QApplication.screenAt(self.geometry().center()) or QApplication.primaryScreen()
        if screen:
            area = screen.availableGeometry()
            self.move(max(area.left(), min(self.x(), area.right() - self.width() + 1)),
                      max(area.top(), min(self.y(), area.bottom() - self.height() + 1)))

    def set_scale(self, value, *, force=False):
        """Rebuild visual controls, retaining session and worker state.

        A forced DPI refresh preserves the selected scale and avoids writing
        settings merely because the operating system changed its DPI.
        """
        if value == self.scale and not force:
            return
        self.scale = value
        if not force:
            self.settings['widget_scale'] = value
        old = self.layout()
        def clear_layout(layout):
            """Detach old layout items and schedule their widgets for deletion."""
            while layout.count():
                item = layout.takeAt(0)
                if item.widget():
                    item.widget().hide()
                    item.widget().deleteLater()
                elif item.layout():
                    clear_layout(item.layout())
        clear_layout(old)
        holder = QWidget()
        holder.setLayout(old)
        holder.deleteLater()
        self._labels = []
        self.setFixedSize(self.px(280), self.px(250))
        self.build_ui()
        self.layout().activate()
        self.update_values()
        self.keep_on_screen()
        if not force:
            self.settings.update({'x': self.x(), 'y': self.y()})
            write_json(CONFIG, self.settings)


    def paintEvent(self, event):
        """Paint the rounded widget background."""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setPen(QPen(QColor('#39404d' if self.theme == 'dark' else '#e4e4e4'), 1))
        painter.setBrush(QColor('#20242d' if self.theme == 'dark' else BG))
        painter.drawRoundedRect(self.rect().adjusted(1, 1, -1, -1), self.px(20), self.px(20))

    def mousePressEvent(self, event):
        """Capture the pointer offset at the start of a drag."""
        if event.button() == Qt.LeftButton:
            self.drag_start = event.globalPosition().toPoint() - self.pos()

    def mouseMoveEvent(self, event):
        """Move the widget while the left mouse button is held."""
        if self.drag_start is not None and event.buttons() & Qt.LeftButton:
            self.move(event.globalPosition().toPoint() - self.drag_start)

    def mouseReleaseEvent(self, event):
        """Finish dragging and persist the widget position."""
        if self.drag_start is not None:
            self.drag_start = None
            self.settings.update({'x': self.x(), 'y': self.y()})
            write_json(CONFIG, self.settings)

    def label(self, s='', size=12, color=TEXT, bold=False):
        """Create a label using the current widget scale."""
        l = QLabel(s)
        f = QFont('Segoe UI' if sys.platform == 'win32' else 'DejaVu Sans')
        f.setPointSizeF(size * self.scale / 100)
        f.setBold(bold)
        l.setFont(f)
        l.setProperty('colorRole', 'muted' if color == MUTED else ('accent' if color == BLUE else 'text'))
        self._labels.append(l)
        l.setStyleSheet(f'color:{color}; background: transparent;')
        return l

    def build_ui(self):
        """Construct the visual controls and their layout."""
        root = QVBoxLayout(self)
        root.setContentsMargins(*(self.px(n) for n in (14, 12, 14, 11)))
        root.setSpacing(0)
        header = QHBoxLayout()
        header.setSpacing(max(1, self.px(5)))
        header.addWidget(self.label('◉', 14, BLUE))
        header.addWidget(self.label('O₂ DATAMANIE', 12, TEXT, True))
        header.addStretch()
        self.status = self.label(tr('● Ukázka') if self.demo else tr('● Načítání'), 8, '#157740')
        self.status.setStyleSheet(self.scaled_style('background:#d9f5e4; border-radius:11px; color:#14733e; padding:4px 7px;'))
        header.addWidget(self.status)
        root.addLayout(header)
        root.addSpacing(max(1, self.px(10)))
        amount = QHBoxLayout()
        amount.setSpacing(max(1, self.px(3)))
        self.remaining = self.label('— GB', 19, TEXT, True)
        amount.addWidget(self.remaining)
        amount.addWidget(self.label('/ 100 GB', 9, MUTED))
        amount.addStretch()
        root.addLayout(amount)
        root.addSpacing(max(1, self.px(9)))
        self.progress = ProgressTrack()
        self.progress.setFixedHeight(max(1, self.px(10)))
        self.progress.setStyleSheet(self.scaled_style('background:#ededed; border-radius:5px;'))
        self.fill = QFrame(self.progress)
        self.fill.setStyleSheet(self.scaled_style(f'background:{BLUE}; border-radius:5px;'))
        # The track can resize independently of the fixed-size outer widget.
        # Recalculate the fill after layout changes, including language rebuilds.
        self.progress.resized.connect(self.update_bar)
        root.addWidget(self.progress)
        root.addSpacing(max(1, self.px(8)))
        metrics = QHBoxLayout()
        self.spent = self.label('', 9, MUTED)
        self.percent = self.label('', 9, MUTED)
        metrics.addWidget(self.spent)
        metrics.addStretch()
        metrics.addWidget(self.percent)
        root.addLayout(metrics)
        root.addSpacing(max(1, self.px(12)))
        line = QFrame()
        line.setFixedHeight(max(1, self.px(1)))
        line.setStyleSheet('background:#e8e8e8;')
        root.addWidget(line)
        root.addSpacing(max(1, self.px(12)))
        # Two shared rows align the values on the same baseline.
        # Both heading and date share the right edge of the available area;
        # no fixed positions, no wrapping, and the widget stays 280x250.
        columns = QGridLayout()
        columns.setContentsMargins(0, 0, 0, 0)
        columns.setHorizontalSpacing(0)
        columns.setVerticalSpacing(max(1, self.px(5)))
        columns.setColumnMinimumWidth(0, self.px(125))
        columns.setColumnStretch(1, 1)  # right column fills remaining width
        credit_title = self.label(tr('Kredit'), 9, MUTED)
        date_title = self.label(tr('Obnova balíčku'), 9, MUTED)
        self.credit = self.label(display_credit(None), 12, TEXT, True)
        self.expiry = self.label('—', 12, TEXT, True)
        self.expiry.setWordWrap(False)
        self.expiry.setMinimumWidth(max(1, self.px(107)))  # DD.MM.YYYY, prevent clipped November
        for label in (credit_title, self.credit):
            label.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        for label in (date_title, self.expiry):
            label.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        columns.addWidget(credit_title, 0, 0)
        columns.addWidget(date_title, 0, 1)
        columns.addWidget(self.credit, 1, 0)
        columns.addWidget(self.expiry, 1, 1)
        root.addLayout(columns)
        root.addStretch()
        footer = QGridLayout()
        footer.setContentsMargins(0, 0, 0, 0)
        footer.setHorizontalSpacing(0)
        footer.setVerticalSpacing(max(1, self.px(4)))
        footer.setColumnStretch(0, 1)
        footer.setRowMinimumHeight(0, self.px(21))
        self.footer_info = self.label((tr('⟳ Aktualizace každých ') + str(self.interval) + ' min'), 9, MUTED)
        footer.addWidget(self.footer_info, 0, 0)
        self.updated = self.label('', 8, MUTED)
        footer.addWidget(self.updated, 1, 0)
        settings = QPushButton('⚙')
        settings.setFixedSize(self.px(21), self.px(21))
        self.settings_button = settings
        settings.setStyleSheet(self.scaled_style('QPushButton {border:0;background:transparent;color:#666;font-size:17px;}'))
        settings.clicked.connect(self.open_menu)
        # Match the right inset (14 logical pixels) at the bottom edge.
        gear_layout = QVBoxLayout()
        gear_layout.setContentsMargins(0, 0, 0, self.px(14) - self.px(11))
        gear_layout.addStretch()
        gear_layout.addWidget(settings)
        footer.addLayout(gear_layout, 0, 1, 2, 1)
        root.addLayout(footer)
        self.divider = line
        self.apply_theme()

    def scaled_style(self, style):
        """Scale pixel dimensions in a stylesheet."""
        return re.sub(r'(\d+)px', lambda m: f'{max(1, self.px(int(m[1])))}px', style)

    def apply_theme(self):
        """Apply the selected palette to existing visual controls."""
        fg = '#f2f4f8' if self.theme == 'dark' else TEXT
        muted = '#b8bfcc' if self.theme == 'dark' else MUTED
        for item in self._labels:
            role = item.property('colorRole')
            color = BLUE if role == 'accent' else (muted if role == 'muted' else fg)
            item.setStyleSheet(f'color:{color}; background:transparent;')
        self.progress.setStyleSheet(self.scaled_style('background:#424956; border-radius:5px;' if self.theme == 'dark' else 'background:#ededed; border-radius:5px;'))
        self.fill.setStyleSheet(self.scaled_style(f'background:{BLUE}; border-radius:5px;'))
        self.divider.setStyleSheet('background:#3b424e;' if self.theme == 'dark' else 'background:#e8e8e8;')
        self.settings_button.setStyleSheet(self.scaled_style('QPushButton {border:0;background:transparent;color:%s;font-size:17px;}' % muted))
        self.setToolTip('Datamanie Widget')
        self.update_status()
        self.update()

    def set_theme(self, name):
        """Change and persist the selected theme."""
        if name == self.theme:
            return
        self.theme = name
        self.settings['theme'] = name
        write_json(CONFIG, self.settings)
        self.apply_theme()

    def resizeEvent(self, event):
        """Update the progress bar after a resize."""
        super().resizeEvent(event)
        self.update_bar()

    def update_bar(self):
        """Size the progress fill from the remaining allowance."""
        if not hasattr(self, 'fill'):
            return
        total = self.values.get('total_gb', 100) or 100
        available = self.values.get('remaining_gb', 0) or 0
        ratio = max(0, min(1, available / total))
        self.fill.setGeometry(0, 0, int(self.progress.width() * ratio), self.progress.height())

    def data_age(self):
        """Calculate the age of the last successful data update."""
        stamp = self.values.get('updated_at') if self.values else None
        if not stamp:
            return None
        try:
            ts = datetime.fromisoformat(stamp)
            if ts.tzinfo is None:
                ts = ts.astimezone()
            return datetime.now().astimezone() - ts
        except (ValueError, TypeError):
            return None

    def expired_period(self):
        """Determine whether the cached package period has expired."""
        if not self.values:
            return False
        iso = self.values.get('expiry_iso')
        if not iso:
            # Older saved data contains only the formatted day; its exact
            # expiry instant is unknown, so conservatively flag on the next day.
            try:
                old = datetime.strptime(self.values.get('expiry', '').replace(' ', ''), '%d.%m.%Y').date()
                return datetime.now().date() > old
            except (ValueError, TypeError):
                return False
        try:
            end = datetime.fromisoformat(iso)
            return datetime.now(end.tzinfo) >= end if end.tzinfo else datetime.now() >= end
        except ValueError:
            return False

    def daily_average(self):
        # The 100GB Datamanie allowance lasts 30 days; calculate the
        # average from the beginning of the active 30-day period.
        """Calculate average daily usage from the package period."""
        try:
            end = datetime.fromisoformat(self.values['expiry_iso'])
            now = datetime.now(end.tzinfo) if end.tzinfo else datetime.now()
            elapsed = (now - (end - timedelta(days=30))).total_seconds() / 86400
            if not 0 < elapsed <= 30.1 or self.expired_period():
                return None
            used = float(self.values['total_gb']) - float(self.values['remaining_gb'])
            return max(0, used / elapsed)
        except (KeyError, ValueError, TypeError, ZeroDivisionError):
            return None

    def update_status(self):
        """Refresh the visible status using current state and data age."""
        if not hasattr(self, 'status'):
            return
        if self.demo:
            message, bg, fg = tr('● Ukázka'), '#d9f5e4', '#14733e'
        elif self.blocked:
            message, bg, fg = tr('● Relace blokována'), '#ffe4df', '#9b3026'
        elif not self.configured:
            message, bg, fg = tr('● Nenastaveno'), '#fff0cb', '#7a5300'
        elif self.paused:
            message, bg, fg = tr('● Pozastaveno'), '#fff0cb', '#7a5300'
        elif self.fetching:
            message, bg, fg = tr('● Načítání'), '#dcecff', '#164f85'
        elif self.last_error:
            message, bg, fg = '● ' + (tr(self.error_label) if self.error_label else tr('Chyba')), '#ffe4df', '#9b3026'
        elif not self.values:
            message, bg, fg = tr('● Bez dat'), '#ffe4df', '#9b3026'
        elif self.expired_period() or self.data_age() is None or self.data_age() > timedelta(minutes=2 * self.interval):
            message, bg, fg = tr('● Neaktuální'), '#ffe4df', '#9b3026'
        else:
            message, bg, fg = tr('● Aktuální'), '#d9f5e4', '#14733e'
        self.status.setToolTip(message)
        available = max(1, self.width() - self.px(164))
        self.status.setText(self.status.fontMetrics().elidedText(message, Qt.ElideRight, available))
        self.status.setStyleSheet(self.scaled_style(f'background:{bg};border-radius:11px;color:{fg};padding:4px 7px;'))

    def update_values(self):
        """Render current values and status without initiating network requests."""
        if self.values:
            total = float(self.values.get('total_gb', 100))
            avail = float(self.values.get('remaining_gb', 0))
            self.remaining.setText(f'{number(avail)} GB')
            self.spent.setText((tr('Spotřebováno ') + str(number(max(0, total - avail))) + ' GB'))
            self.percent.setText((display_percent(100 * avail / total) + tr(' zbývá')))
            credit = self.values.get('credit')
            self.credit.setText(display_credit(credit))
            self.expiry.setText(format_expiry(self.values.get('expiry', '—')))
            self.update_bar()
            avg = self.daily_average()
            if avg is not None and not self.demo:
                self.footer_info.setText(('⟳ ' + str(self.interval) + ' min  ·  Ø ' + str(number(avg, 2)) + tr(' GB/den')))
                self.footer_info.setToolTip(tr('Průměrná denní spotřeba od začátku aktuálního 30denního období.'))
            else:
                self.footer_info.setText((tr('⟳ Aktualizace každých ') + str(self.interval) + ' min'))
            at = self.values.get('updated_at')
            if at:
                try:
                    self.updated.setText(tr('Aktualizováno ') + display_date(datetime.fromisoformat(at), timestamp=True))
                except ValueError:
                    self.updated.setText(tr('Údaje z poslední aktualizace'))
            else:
                self.updated.setText(tr('Ukázkové údaje z 6. 11. 2026'))
            if self.expired_period():
                self.updated.setText(tr('Pozor: může jít o předchozí balíček'))
        else:
            self.remaining.setText('— GB')
            self.credit.setText(display_credit(None))
            self.expiry.setText('—')
            self.spent.setText('')
            self.percent.setText('')
            self.update_bar()
            self.updated.setText(tr('Dokončete odhlášení') if self.blocked else tr('Nastavte e-mail a heslo') if not self.configured else tr('Zatím nemáme žádná data z O₂'))
            self.footer_info.setText((tr('⟳ Aktualizace každých ') + str(self.interval) + ' min'))
        self.update_status()

    def refresh(self):
        """Start a refresh only when the current session permits it."""
        if self.demo or self.paused or (self.fetcher and self.fetcher.isRunning()):
            return
        if self.blocked:
            return
        self.configured = bool(get_credentials())
        if not self.configured:
            self.timer.stop()
            self.values = {}
            self.update_values()
            return
        ref = self.settings.get('dashboard_ref', 'auto').strip() or 'auto'
        self.fetching = True
        self.update_status()
        phone = self.settings.get('phone', '')
        self.fetcher = FetchThread(ref, self.show_browser, phone, self)
        self.fetcher.result.connect(self.got_result)
        self.fetcher.error.connect(self.set_error)
        self.fetcher.finished.connect(self.fetch_finished)
        diagnostic('Starting O2 refresh')
        self.fetcher.start()

    def got_result(self, values):
        """Accept a completed fetch and update the displayed account data."""
        if self.paused:
            return
        diagnostic('Usage and credit loaded successfully')
        self.fetching = False
        self.last_error = False
        self.error_label = ''
        self.updated.setToolTip('')
        self.values = values
        # Do not overwrite the user's choice of automatic discovery.
        write_json(CACHE, values)
        self.update_values()
        self.update_status()

    def set_error(self, message):
        """Display a classified fetch failure unless loading is paused."""
        if self.paused:
            return
        self.fetching = False
        self.last_error = True
        self.error_label, category = classify_error(message)
        self.update_status()
        # Keep cached values but explicitly mark them as potentially stale.
        if self.values:
            stamp = self.values.get('updated_at', '')
            try:
                stamp = datetime.fromisoformat(stamp).strftime('%H:%M')
            except (ValueError, TypeError):
                stamp = '?'
            self.updated.setText((tr(self.error_label) + tr(' · údaje z ') + str(stamp)))
        else:
            self.updated.setText(tr(self.error_label))
        advice = error_advice(category)
        if not self.values and category == 'phone_not_found':
            self.updated.setText(tr('Číslo nenalezeno · zkontrolujte filtr'))
        self.updated.setToolTip(tr('Poslední načtení selhalo: ') + tr(self.error_label) + '. ' + tr(advice))
        diagnostic('error [' + category + ']')

    def fetch_finished(self):
        """Release the completed worker and restore refresh state."""
        if self.paused:
            self.fetching = False
            self.update_status()
        diagnostic('Refresh worker finished')

    def toggle_pause(self):
        """Toggle loading and its refresh schedule."""
        self.paused = not self.paused
        self.settings['paused'] = self.paused
        write_json(CONFIG, self.settings)
        if self.paused:
            self.timer.stop()
            diagnostic('User paused refresh')
            if self.fetcher and self.fetcher.isRunning():
                self.fetcher.requestInterruption()
            self.fetching = False
            self.update_status()
        else:
            if self.configured and not self.blocked and not self.demo:
                self.timer.start(self.interval * 60 * 1000)
            diagnostic('User resumed refresh')
            self.update_status()
            self.refresh()

    def toggle_diagnostics(self):
        """Toggle persistent diagnostic logging."""
        self.settings['diagnostics_enabled'] = not bool(self.settings.get('diagnostics_enabled', False))
        write_json(CONFIG, self.settings)
        diagnostic('Diagnostic logging enabled')
        if self.settings['diagnostics_enabled']:
            show_information(self, tr('Diagnostika'),
                tr('Diagnostika se zapisuje do souboru diagnostic.log ve složce nastavení.\nDiagnostickou konzoli lze otevřít přepnutím režimu v menu Diagnostika.\nObě varianty nesmí běžet současně.'))

    def switch_variant(self, target_debug: bool):
        """Hand off to the other packaged variant, without two live widgets.

        The destination process waits for this PID to exit before acquiring the
        shared single-instance lock; the original GUI closes only after spawn.
        """
        if sys.platform != 'win32':
            show_information(self, tr('Diagnostika'), tr('Přepínání EXE je dostupné na Windows.'))
            return
        name = 'DatamanieWidgetDebug' if target_debug else 'DatamanieWidget'
        target = Path(sys.executable).resolve().parent / (name + '.exe')
        if not getattr(sys, 'frozen', False):
            target = Path(__file__).resolve().parent / 'dist' / 'DatamanieWidget' / (name + '.exe')
        if not target.is_file():
            show_warning(self, tr('Přepnutí režimu'),
                tr('Cílová verze není sestavená nebo není ve vedlejší složce.\nOčekávané umístění:\n') + str(target))
            return
        try:
            flags = getattr(subprocess, 'CREATE_NEW_CONSOLE', 0) if target_debug else getattr(subprocess, 'CREATE_NO_WINDOW', 0)
            subprocess.Popen([str(target), '--handoff-from', str(os.getpid())],
                             cwd=str(target.parent), creationflags=flags, close_fds=True)
        except OSError as exc:
            show_warning(self, tr('Přepnutí režimu'), tr('Nelze spustit cílové EXE: ') + str(exc))
            return
        diagnostic('Switching to ' + ('diagnostic' if target_debug else 'normal') + ' executable')
        self.close()

    def switch_to_debug(self):
        """Request a switch to the diagnostic executable."""
        self.switch_variant(True)

    def switch_to_normal(self):
        """Request a switch to the normal executable."""
        self.switch_variant(False)

    def open_log(self):
        """Open the diagnostic log interface."""
        ROOT.mkdir(parents=True, exist_ok=True)
        path = ROOT / 'diagnostic.log'
        if not path.exists():
            path.write_text('No diagnostic entries yet.\n', encoding='utf-8')
        if sys.platform == 'win32':
            os.startfile(path)
        else:
            subprocess.Popen(['xdg-open', str(path)])

    def open_menu(self):
        """Build and display the widget context menu."""
        menu = QMenu(self)
        if self.theme == 'dark':
            menu.setStyleSheet('QMenu {background:#282e38;color:#f2f4f8;border:1px solid #454d5b;} QMenu::item:selected {background:#3f5066;}')
        menu.addAction(tr('Aktualizovat'), self.refresh)
        intervals = menu.addMenu(tr('Interval aktualizace'))
        for minutes in (5, 10, 15, 30, 60):
            action = intervals.addAction((str(minutes) + tr(' minut')))
            action.setCheckable(True)
            action.setChecked(minutes == self.interval)
            action.triggered.connect(lambda checked=False, m=minutes: self.set_interval(m))
        menu.addAction(tr('Pokračovat v načítání') if self.paused else tr('Zastavit načítání'), self.toggle_pause)
        diagnostics = menu.addMenu(tr('Diagnostika'))
        log_action = diagnostics.addAction(tr('Zapisovat diagnostické výpisy'))
        log_action.setCheckable(True)
        log_action.setChecked(bool(self.settings.get('diagnostics_enabled', False)))
        log_action.triggered.connect(self.toggle_diagnostics)
        diagnostics.addAction(tr('Otevřít diagnostický protokol'), self.open_log)
        if Path(sys.executable).stem.lower() == 'datamaniewidgetdebug':
            diagnostics.addAction(tr('Přepnout do běžného režimu'), self.switch_to_normal)
        else:
            diagnostics.addAction(tr('Spustit diagnostickou konzoli'), self.switch_to_debug)

        themes = menu.addMenu(tr('Motiv'))
        light = themes.addAction(tr('Světlý'))
        dark = themes.addAction(tr('Tmavý'))
        for action, key in ((light, 'light'), (dark, 'dark')):
            action.setCheckable(True)
            action.setChecked(self.theme == key)
            action.triggered.connect(lambda checked=False, name=key: self.set_theme(name))
        sizes = menu.addMenu(tr('Velikost widgetu'))
        group = QActionGroup(sizes)
        group.setExclusive(True)
        for value in (50, 75, 100, 125, 150, 175, 200):
            action = sizes.addAction(f'{value} %')
            action.setCheckable(True)
            group.addAction(action)
            action.setChecked(value == self.scale)
            action.triggered.connect(lambda checked=False, v=value: QTimer.singleShot(0, lambda: self.set_scale(v)))
        languages = menu.addMenu('Jazyk / Language' if self.language == 'cs' else 'Language / Jazyk')
        language_group = QActionGroup(languages)
        language_group.setExclusive(True)
        for code, name in (('cs', 'Čeština'), ('en', 'English')):
            action = languages.addAction(name)
            action.setCheckable(True)
            language_group.addAction(action)
            action.setChecked(code == self.language)
            action.triggered.connect(lambda checked=False, c=code: QTimer.singleShot(0, lambda: self.change_language(c)))
        if sys.platform == 'win32' and not self.demo:
            startup = menu.addAction(tr('Spouštět automaticky s Windows'))
            startup.setCheckable(True)
            try:
                startup.setChecked(windows_startup_enabled())
            except OSError:
                startup.setEnabled(False)
            startup.triggered.connect(self.toggle_startup)
        autodetect = menu.addAction(tr('Vyhledat Datamanii automaticky'), self.enable_autodetect)
        autodetect.setCheckable(True)
        autodetect.setChecked(self.settings.get('dashboard_ref', 'auto') == 'auto')
        menu.addSeparator()
        menu.addAction(tr('Filtr telefonního čísla…'), self.edit_phone)
        menu.addAction(tr('Nastavit e-mail / heslo…'), self.edit_credentials)
        menu.addAction(tr('Odhlásit se…'), self.logout)
        menu.addAction(tr('Spustit test s viditelným Edge'), self.refresh_visible)
        menu.addAction(tr('Otevřít složku nastavení'), lambda: self.open_settings())
        menu.addSeparator()
        menu.addAction(tr('O aplikaci'), self.show_about)
        menu.addAction(tr('Ukončit'), self.close)
        menu.exec(self.mapToGlobal(QPoint(self.width() - 45, self.height() - 48)))

    def show_about(self):
        """Display localized version and independent-project information."""
        show_information(self, tr('O aplikaci'),
                         APP_NAME + ' 1.1.0\n\n' +
                         tr('Autor') + ': Tomáš Vafek (serafin88)\n' +
                         tr('Licence') + ': MIT\n' +
                         tr('Projekt') + ': https://github.com/serafin88/datamanie-widget\n\n' +
                         tr('Qt, PySide6 a Shiboken6: LGPLv3. Licenční texty a informace o zdrojích jsou v instalační složce.') + '\n\n' +
                         tr('Neoficiální aplikace pro předplacenou Datamanii 100 GB.\nAplikace není vyvíjena ani podporována společností O₂.'))

    def change_language(self, code):
        """Rebuild presentation only; preserve session, worker and selected scale."""
        if code not in ('cs', 'en') or code == self.language:
            return
        self.language = code
        set_language(code)
        self.settings['language'] = code
        write_json(CONFIG, self.settings)
        self.set_scale(self.scale, force=True)

    def toggle_startup(self, enabled):
        """Change Windows autostart and report failures."""
        try:
            set_windows_startup(enabled)
        except (OSError, RuntimeError):
            show_warning(self, tr('Automatické spouštění'), tr('Nastavení automatického spouštění se nezdařilo.'))

    def set_interval(self, minutes):
        """Change and persist the automatic refresh interval."""
        self.interval = minutes
        self.settings['refresh_minutes'] = minutes
        write_json(CONFIG, self.settings)
        if self.configured and not self.blocked and not self.paused and not self.demo:
            self.timer.start(minutes * 60 * 1000)
        self.update_values()

    def begin_session_reset(self):
        """Persist the blocked state before attempting to remove session data."""
        self.timer.stop()
        self.blocked = True
        self.settings['session_reset_pending'] = True
        write_json(CONFIG, self.settings)
        self.values = {}
        self.update_values()
        CACHE.unlink(missing_ok=True)
        try:
            shutil.rmtree(ROOT / 'browser-profile')
        except FileNotFoundError:
            pass

    def finish_session_reset(self):
        """Clear the session reset barrier after successful cleanup."""
        self.settings['session_reset_pending'] = False
        self.settings['dashboard_ref'] = 'auto'
        self.settings['phone'] = ''
        write_json(CONFIG, self.settings)
        self.blocked = False
        self.configured = bool(get_credentials())
        self.last_error = False
        self.update_values()

    def logout(self):
        """Remove account credentials and session data while retaining preferences."""
        if self.fetcher and self.fetcher.isRunning():
            show_information(self, tr('Odhlášení'), tr('Počkejte na dokončení načítání.'))
            return
        if show_question(self, tr('Odhlášení'), tr('Odstranit přihlášení, relaci a uložená data?')) != QMessageBox.Yes:
            return
        if self.fetcher and self.fetcher.isRunning():
            return
        try:
            self.begin_session_reset()
            clear_credentials()
            self.finish_session_reset()
        except Exception:
            diagnostic('error [session_reset_failed_logout]')
            show_warning(self, tr('Odhlášení'), tr('Odstranění se nezdařilo. Načítání je blokováno. Zkuste odhlášení znovu.'))

    def enable_autodetect(self):
        """Enable subscription discovery and discard previously displayed data."""
        if self.fetcher and self.fetcher.isRunning():
            return
        # A different O2 login may belong to a different phone number.
        # Never display the previously cached account as if it were current.
        self.settings['dashboard_ref'] = 'auto'
        write_json(CONFIG, self.settings)
        self.values = {}
        try:
            CACHE.unlink(missing_ok=True)
        except OSError:
            pass
        self.remaining.setText('— GB')
        self.credit.setText(display_credit(None))
        self.expiry.setText('—')
        self.spent.setText('')
        self.percent.setText('')
        self.fill.setGeometry(0, 0, 0, self.progress.height())
        self.update_values()
        self.refresh()

    def _reset_for_account_change(self):
        """Avoid showing data belonging to the previously selected subscription."""
        self.values = {}
        self.last_error = False
        self.error_label = ''
        try:
            CACHE.unlink(missing_ok=True)
        except OSError:
            pass
        self.update_values()

    def edit_phone(self):
        """Edit the independent phone filter and rediscover the subscription."""
        if self.fetcher and self.fetcher.isRunning():
            show_information(self, tr('Telefonní číslo'), tr('Probíhá načítání. Zkuste nastavení znovu po dokončení.'))
            return
        dialog = QDialog(self)
        dialog.setWindowTitle(tr('Sledované číslo Datamanie'))
        form = QFormLayout(dialog)
        number_input = QLineEdit(self.settings.get('phone', ''))
        number_input.setPlaceholderText(tr('9 číslic; prázdné = bez omezení'))
        form.addRow(tr('Filtr telefonního čísla:'), number_input)
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        localize_buttons(buttons)
        form.addRow(buttons)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        if dialog.exec() != QDialog.Accepted:
            return
        if self.fetcher and self.fetcher.isRunning():
            show_information(self, tr('Nastavení'), tr('Probíhá načítání. Zkuste znovu po dokončení.'))
            return
        raw = number_input.text().strip()
        try:
            new_phone = normalize_phone(raw) if raw else ''
        except ValueError as exc:
            show_warning(self, tr('Telefonní číslo'), tr(str(exc)))
            return
        if new_phone == self.settings.get('phone', ''):
            return
        self.settings['phone'] = new_phone
        # Force discovery rather than using a ref tied to the previous SIM.
        self.settings['dashboard_ref'] = 'auto'
        write_json(CONFIG, self.settings)
        self._reset_for_account_change()
        diagnostic('Phone filter changed; refresh will restart unless paused')
        self.refresh()

    def first_run_guide(self):
        """Explain initial setup without starting an unauthenticated worker."""
        self.settings['welcome_seen'] = True
        write_json(CONFIG, self.settings)
        answer = show_question(self, tr('První spuštění'),
            tr('Widget je určen pro předplacenou Datamanii 100 GB.\nPro načítání údajů nastavte e-mail a heslo účtu Moje O₂. Heslo se ukládá do systémového úložiště přihlašovacích údajů.\n\nNastavit přihlašovací údaje nyní?'), QMessageBox.Yes | QMessageBox.No)
        if answer == QMessageBox.Yes:
            self.edit_credentials()

    def edit_credentials(self):
        """Edit credentials using the guarded session-reset workflow."""
        if self.fetcher and self.fetcher.isRunning():
            show_information(self, tr('Přihlášení'), tr('Probíhá načítání. Zkuste změnu po dokončení.'))
            return
        previous = get_credentials()
        dialog = QDialog(self)
        dialog.setWindowTitle(tr('Přihlašovací údaje Moje O₂'))
        form = QFormLayout(dialog)
        email_input = QLineEdit(previous[0] if previous else '')
        email_input.setPlaceholderText(tr('E-mail účtu O₂'))
        password_input = QLineEdit()
        password_input.setEchoMode(QLineEdit.Password)
        password_input.setPlaceholderText(tr('Nové nebo současné heslo'))
        form.addRow(tr('E-mail:'), email_input)
        form.addRow(tr('Heslo:'), password_input)
        buttons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        localize_buttons(buttons)
        form.addRow(buttons)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        if dialog.exec() != QDialog.Accepted:
            return
        if self.fetcher and self.fetcher.isRunning():
            show_information(self, tr('Nastavení'), tr('Probíhá načítání. Zkuste znovu po dokončení.'))
            return
        email = email_input.text().strip()
        secret = password_input.text()
        if not email or not secret:
            show_warning(self, tr('Přihlášení'), tr('Vyplňte e-mail i heslo.'))
            return
        try:
            self.begin_session_reset()
            save_credentials(email, secret)
            self.finish_session_reset()
        except Exception:
            diagnostic('error [session_reset_failed_credentials]')
            show_critical(self, tr('Přihlášení'), tr('Změna se nezdařila. Načítání je blokováno. Zkuste nastavení nebo odhlášení znovu.'))
            return
        self.paused = False
        self.settings['paused'] = False
        write_json(CONFIG, self.settings)
        self.timer.start(self.interval * 60 * 1000)
        diagnostic('Credentials changed; previous session cleared')
        self.refresh()

    def refresh_visible(self):
        """Request a refresh with a visible browser for troubleshooting."""
        if self.fetcher and self.fetcher.isRunning():
            return
        self.show_browser = True
        self.refresh()
        self.show_browser = False

    def open_settings(self):
        """Open the platform configuration directory."""
        ROOT.mkdir(parents=True, exist_ok=True)
        if not CONFIG.exists():
            write_json(CONFIG, self.settings)
        import subprocess
        if sys.platform == 'win32':
            import os
            os.startfile(ROOT)
        else:
            subprocess.Popen(['xdg-open', str(ROOT)])

    def closeEvent(self, event):
        # Qt.Tool windows do not necessarily trigger the Qt default
        # quit-on-last-window-closed behavior. Explicitly terminate the app
        # so Windows releases the single-instance mutex.
        """Stop timers and defer application exit until an active worker finishes."""
        self.timer.stop()
        self.age_timer.stop()
        if self.fetcher and self.fetcher.isRunning():
            self.fetcher.requestInterruption()
            # Do not destroy a live QThread while Playwright is shutting down.
            # Hide immediately, then exit once the fetch thread has finished.
            self.fetcher.finished.connect(QApplication.instance().quit)
            self.hide()
            event.ignore()
            return
        event.accept()
        QApplication.instance().quit()


def startup_command() -> str:
    """Windows per-user startup, without an admin account."""
    if getattr(sys, 'frozen', False):
        target = Path(sys.executable).resolve()
        if target.stem.lower() == 'datamaniewidgetdebug':
            target = target.parent / 'DatamanieWidget.exe'
    else:
        target = Path(__file__).resolve().parent / 'dist' / 'DatamanieWidget' / 'DatamanieWidget.exe'
    if not target.is_file() or target.stem.lower() != 'datamaniewidget':
        raise RuntimeError('Normal widget executable unavailable')
    return '"' + str(target) + '"'


def windows_startup_enabled():
    """Read the existing per-user Run entry rather than a cached preference."""
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r'Software\Microsoft\Windows\CurrentVersion\Run') as key:
            value, _ = winreg.QueryValueEx(key, 'DatamanieWidget')
            return value == startup_command()
    except (FileNotFoundError, RuntimeError):
        return False


def set_windows_startup(enabled: bool) -> None:
    """Update the current Windows user's Run entry."""
    if sys.platform != 'win32':
        raise RuntimeError('Automatický start je v této verzi připraven pro Windows.')
    import winreg
    key_path = r'Software\Microsoft\Windows\CurrentVersion\Run'
    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_SET_VALUE) as key:
        if enabled:
            winreg.SetValueEx(key, 'DatamanieWidget', 0, winreg.REG_SZ, startup_command())
            print('Autostart enabled for the current Windows user.')
        else:
            try:
                winreg.DeleteValue(key, 'DatamanieWidget')
            except FileNotFoundError:
                pass
            print('Autostart disabled.')

def acquire_single_instance():
    """Reserve one GUI instance per Windows login session.

    The named mutex is held until the process ends. Windows releases it even
    if the application crashes, so it cannot leave a stale lock behind.
    """
    if sys.platform == 'win32':
        import ctypes
        from ctypes import wintypes

        kernel32 = ctypes.WinDLL('kernel32', use_last_error=True)
        create_mutex = kernel32.CreateMutexW
        create_mutex.argtypes = [ctypes.c_void_p, wintypes.BOOL, wintypes.LPCWSTR]
        create_mutex.restype = wintypes.HANDLE
        close_handle = kernel32.CloseHandle
        close_handle.argtypes = [wintypes.HANDLE]
        close_handle.restype = wintypes.BOOL

        handle = create_mutex(None, False, 'Local\\DatamanieWidget_SingleInstance_v1')
        if not handle:
            raise OSError(ctypes.get_last_error(), 'Nelze vytvořit zámek aplikace')
        if ctypes.get_last_error() == 183:  # ERROR_ALREADY_EXISTS
            close_handle(handle)
            return None
        return lambda: close_handle(handle)

    # On Linux keep an advisory flock until process termination.
    import fcntl
    lock_path = ROOT / 'instance.lock'
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(str(lock_path), os.O_CREAT | os.O_RDWR, 0o600)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        os.close(fd)
        return None
    return lambda: os.close(fd)


def _report_uncaught(exc_type, exc, tb):
    # Do not log exception text, paths, source lines or traceback contents.
    """Record a sanitized uncaught error without traceback contents."""
    detail = 'Unexpected error [' + safe_error_detail(str(exc)) + ']'
    try:
        ROOT.mkdir(parents=True, exist_ok=True)
        with (ROOT / 'crash.log').open('a', encoding='utf-8') as stream:
            stream.write(datetime.now().isoformat(sep=' ', timespec='seconds') + ' ' + detail + '\n')
    except OSError:
        pass
    if os.environ.get('DATAMANIE_CONSOLE') == '1':
        try:
            print(detail, flush=True)
        except Exception:
            pass


def await_previous_instance(pid: int, timeout_ms: int = 120000) -> bool:
    """Wait for the original GUI to terminate before requesting its mutex.

    Running in the debug EXE itself means even a failed handoff leaves visible
    console diagnostics instead of silently swallowing the error.
    """
    if sys.platform != 'win32':
        return False
    import ctypes
    from ctypes import wintypes
    kernel32 = ctypes.WinDLL('kernel32', use_last_error=True)
    open_process = kernel32.OpenProcess
    open_process.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    open_process.restype = wintypes.HANDLE
    wait = kernel32.WaitForSingleObject
    wait.argtypes = [wintypes.HANDLE, wintypes.DWORD]
    wait.restype = wintypes.DWORD
    close = kernel32.CloseHandle
    close.argtypes = [wintypes.HANDLE]
    close.restype = wintypes.BOOL
    handle = open_process(0x00100000, False, pid)
    if not handle:
        print('Switch: previous process is no longer available.', flush=True) if Path(sys.executable).stem.lower() == 'datamaniewidgetdebug' else None
        return True
    try:
        result = wait(handle, timeout_ms)
    finally:
        close(handle)
    if result != 0:
        print('Switch: previous widget did not exit in time (wait code: %s).' % result, flush=True) if Path(sys.executable).stem.lower() == 'datamaniewidgetdebug' else None
        return False
    print('Switch: previous widget exited.', flush=True) if Path(sys.executable).stem.lower() == 'datamaniewidgetdebug' else None
    return True


def initial_language():
    """Use the installer language only when no saved preference exists."""
    if sys.platform == 'win32':
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r'Software\DatamanieWidget') as key:
                value, _ = winreg.QueryValueEx(key, 'InitialLanguage')
                if value in ('cs', 'en'):
                    return value
        except OSError:
            pass
    return 'cs'


def uninstall_cleanup(keep_preferences=False):
    """Remove account data before uninstall; fail closed if cleanup fails."""
    if sys.platform != 'win32':
        return 1
    release = acquire_single_instance()
    if release is None:
        return 2
    try:
        saved = load_json(CONFIG, {})
        preferences = {k: saved[k] for k in ('language', 'theme', 'widget_scale', 'refresh_minutes') if k in saved}
        saved['session_reset_pending'] = True
        write_json(CONFIG, saved)
        set_windows_startup(False)
        clear_credentials()
        if ROOT.exists():
            shutil.rmtree(ROOT)
        if keep_preferences:
            write_json(CONFIG, preferences)
        return 0
    except Exception:
        return 1
    finally:
        release()


def main():
    """Handle command-line options and start the single-instance GUI."""
    sys.excepthook = _report_uncaught
    parser = argparse.ArgumentParser()
    parser.add_argument('--demo', action='store_true', help='Show sample data, no network')
    parser.add_argument('--visible-browser', action='store_true', help='Show Edge for debugging login')
    parser.add_argument('--install-startup', action='store_true', help='Start automatically when signing in to Windows')
    parser.add_argument('--remove-startup', action='store_true', help='Disable Windows auto-start')
    parser.add_argument('--setup', action='store_true', help='Store O2 credentials securely')
    parser.add_argument('--clear-credentials', action='store_true', help='Delete saved credentials')
    parser.add_argument('--handoff-from', type=int, metavar='PID', help=argparse.SUPPRESS)
    parser.add_argument('--uninstall-cleanup', action='store_true', help=argparse.SUPPRESS)
    parser.add_argument('--keep-preferences', action='store_true', help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.uninstall_cleanup:
        return uninstall_cleanup(args.keep_preferences)
    if args.handoff_from is not None:
        if not await_previous_instance(args.handoff_from):
            return 1
    if Path(sys.executable).stem.lower() == 'datamaniewidgetdebug':
        os.environ.setdefault('DATAMANIE_CONSOLE', '1')
        os.environ.setdefault('DATAMANIE_DEBUG', '1')
    if args.install_startup:
        set_windows_startup(True)
        return 0
    if args.remove_startup:
        set_windows_startup(False)
        return 0
    if args.setup:
        configure_credentials()
        return 0
    if args.clear_credentials:
        clear_credentials()
        return 0
    release_instance = acquire_single_instance()
    if release_instance is None:
        if args.handoff_from is not None:
            print('Diagnostics: mutex is still held by another widget.', flush=True)
            return 2
        # Already running: leave the existing widget untouched.
        return 0
    try:
        app = QApplication(sys.argv)
        app.setApplicationName(APP_NAME)
        # Qt.Tool windows plus closing settings dialogs can otherwise quit the process.
        app.setQuitOnLastWindowClosed(False)
        widget = Widget(args.demo, args.visible_browser)
        widget.show()
        if not args.demo and not widget.configured and not widget.blocked and not widget.settings.get('welcome_seen', False):
            QTimer.singleShot(0, widget.first_run_guide)
        return app.exec()
    finally:
        release_instance()

if __name__ == '__main__':
    raise SystemExit(main())
