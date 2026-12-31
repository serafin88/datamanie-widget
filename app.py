"""Datamanie desktop widget, Windows and Linux (PySide6).

Start with --demo for mock values. Live mode uses a separate Playwright
browser profile and reads the O2 API from the authenticated web page.
"""
from __future__ import annotations

import argparse
import setup_commit
from html import escape as html_escape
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
from error_types import ErrorKind, error_kind
from data_validation import REFRESH_INTERVALS
from data_validation import read_json_object, validate_settings, validate_session_settings, validate_account_data, validate_refresh_session, validate_session_write
from data_validation import SESSION_BLOCK_REASONS
from o2_auth import credential_state
from o2_auth import get_credentials, configure_credentials, clear_credentials, login_automatically, save_credentials
from request_budget import RequestBudget, RequestCancelled, RequestDeadlineExceeded
from o2_client import (fetch_account_data, TransientFailureKind, TransientRequestError,
                       transient_failure_kind, api_transient_failure, combined_transient_failure)
from o2_parser import _walk_containers, response_shape, parse_data, discover_refs, normalize_phone, phone_numbers, is_datamanie
from contextlib import contextmanager

from PySide6.QtCore import QLocale, Qt, QThread, Signal, QTimer, QPoint, Slot
from PySide6.QtGui import QColor, QFont, QPainter, QPen, QActionGroup, QIcon
from PySide6.QtWidgets import (QApplication, QFrame, QHBoxLayout, QLabel, QMenu,
                               QPushButton, QVBoxLayout, QWidget, QGridLayout, QDialog, QFormLayout, QLineEdit, QDialogButtonBox, QMessageBox, QSystemTrayIcon)

from translations import tr, set_language, display_number, display_date, display_credit, display_percent, display_credit_balances

APP_NAME = 'Datamanie Widget'
BG = '#fcfcfc'
TEXT = '#141414'
MUTED = '#676767'
BLUE = '#188fe5'


# Explicit labels keep the Czech UI independent of the operating system locale.
BUTTON_LABELS = {'Ok': 'OK', 'Save': 'Uložit', 'Cancel': 'Zrušit',
                 'Yes': 'Ano', 'No': 'Ne', 'Close': 'Zavřít'}


def safe_tooltip(text: str) -> str:
    """Render tooltip content as escaped text with explicit line breaks."""
    if not text:
        return ""
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    escaped = html_escape(normalized, quote=True)
    return "<qt>" + escaped.replace("\n", "<br>") + "</qt>"

def localize_buttons(box):
    """Translate standard buttons without changing their roles or results."""
    for name, label in BUTTON_LABELS.items():
        button = box.button(getattr(box.StandardButton, name))
        if button is not None:
            button.setText(tr(label))


def apply_window_icon(window):
    """Set the bundled application icon without changing message severity icons."""
    icon = QIcon(str(Path(__file__).resolve().with_name("DatamanieWidget.ico")))
    if not icon.isNull():
        window.setWindowIcon(icon)


def message_box(parent, title, text, icon, buttons=QMessageBox.Ok):
    """Show a localized modal message with a safe default for questions."""
    box = QMessageBox(parent)
    # Dialog messages are plain text only.
    box.setTextFormat(Qt.TextFormat.PlainText)
    apply_window_icon(box)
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
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False), encoding='utf-8')
    tmp.replace(path)


def account_artifacts_present() -> bool:
    """Treat inaccessible account artifacts as potentially present."""
    for path in (CACHE, ROOT / "browser-profile"):
        try:
            path.lstat()
            return True
        except FileNotFoundError:
            continue
        except OSError:
            return True
    return False


def load_session_settings(demo=False) -> dict:
    """Load validated settings and preserve the fail-closed session barrier."""
    data, status = read_json_object(CONFIG)
    language = initial_language()
    if demo:
        return validate_session_settings(data, status, "missing", False, language)
    result = validate_session_settings(data, status, credential_state(), account_artifacts_present(), language)
    if result["session_reset_pending"] and status != "invalid":
        if data.get("session_reset_pending") is not True or data.get("session_block_reason") != result["session_block_reason"]:
            try:
                write_json(CONFIG, result)
            except (OSError, ValueError, TypeError):
                result["session_block_reason"] = "config_write_failed"
    return result

from translations import session_block_message


def diagnostic(event: LogEvent, **fields) -> None:
    """Write validated diagnostic events when diagnostics are enabled."""
    if os.environ.get('DATAMANIE_DEBUG') != '1' and (not validate_settings(*read_json_object(CONFIG))['diagnostics_enabled']):
        return
    if event is LogEvent.CRASH:
        return
    write_event(ROOT, event, console=os.environ.get("DATAMANIE_CONSOLE") == "1", **fields)


# Public-facing errors are short and deliberately avoid request URLs or account data.
def classify_error(message: str) -> tuple[str, str]:
    """Resolve an exact public category token to its fixed UI label."""
    labels = {
        'other': 'Jiná chyba',
        'login_origin_blocked': 'Nepovolená doména',
        'phone_not_found': 'Číslo nenalezeno',
        'product_not_found': 'Datamanie nenalezena',
        'missing_credentials': 'Chybí přihlášení',
        'login_unconfirmed': 'Přihlášení neověřeno',
        'login_rejected': 'Přihlášení odmítnuto',
        'captcha_required': 'Vyžadováno ověření',
        'request_blocked': 'Přístup zablokován',
        'session_expired': 'Přihlášení vypršelo',
        'access_denied': 'Přístup zamítnut',
        'network_offline': 'Bez připojení',
        'server_unavailable': 'O₂ nedostupné',
        'timeout': 'Časový limit',
        'invalid_data': 'Chyba dat O₂',
        'browser_error': 'Chyba prohlížeče',
    }
    category = message if type(message) is str and message in labels else ErrorKind.OTHER.value
    return labels[category], category



def error_advice(category: str) -> str:
    """Return fixed Czech recovery guidance, never raw exception content."""
    return {
        'phone_not_found': 'Zkontrolujte filtr telefonního čísla.',
        'product_not_found': 'Ověřte aktivní balíček v Moje O₂.',
        'missing_credentials': 'Nastavte e-mail a heslo.',
        'login_rejected': 'Zkontrolujte e-mail a heslo.',
        'captcha_required': 'O₂ vyžaduje ruční ověření v prohlížeči.\nDiagnostika > Spustit test s viditelným prohlížečem',
        'request_blocked': 'O₂ zablokovalo přístup. Zkuste aktualizaci později.',
        'login_unconfirmed': 'Ověřte přihlášení v Moje O₂.',
        'session_expired': 'Zkuste nastavit přihlašovací údaje znovu.',
        'network_offline': 'Zkontrolujte připojení k internetu.',
        'server_unavailable': 'Zkuste aktualizaci později.',
        'login_origin_blocked': 'Přihlášení bylo z bezpečnostních důvodů zastaveno.',
        'browser_error': 'Zkontrolujte instalaci prohlížeče a přístup k jeho profilu.',
    }.get(category, 'Zkuste aktualizaci později nebo otevřete diagnostiku.')


def safe_error_detail(error: object) -> str:
    """Classify exception objects without inspecting their messages."""
    if isinstance(error, RequestDeadlineExceeded):
        return ErrorKind.TIMEOUT.value
    if isinstance(error, TransientRequestError):
        kind = error.error_kind
        return kind.value if type(kind) is ErrorKind else ErrorKind.OTHER.value
    return error_kind(error).value


def number(n: float, decimals: int = 2) -> str:
    """Format a display number using the selected language."""
    return display_number(n, decimals)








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














from enum import Enum
from log_manager import LogEvent, write_event, clear_logs, inspect_log








def effective_refresh_minutes(base_minutes: int, transient_failures: int) -> int:
    'Return the bounded automatic refresh interval without changing preferences.'
    if type(base_minutes) is not int or base_minutes <= 0:
        raise ValueError('Invalid base refresh interval')
    if type(transient_failures) is not int or transient_failures < 0:
        raise ValueError('Invalid transient failure count')
    multiplier = 2 ** min(transient_failures, 3)
    return max(base_minutes, min(60, base_minutes * multiplier))


class FetchThread(QThread):
    """Fetch account data off the GUI thread using the authenticated browser."""
    result = Signal(dict)
    error = Signal(str)

    def __init__(self, dashboard_ref: str, show_browser: bool = False, phone: str = '', parent=None, *, generation: int):
        """Initialize worker request parameters."""
        super().__init__(parent)
        self.dashboard_ref = dashboard_ref
        self.generation = generation
        self.transient_failure = None
        self.show_browser = show_browser
        self.phone = phone

    def run(self):
        """Own the request budget and publish at most one terminal signal."""
        self.transient_failure = None
        budget = RequestBudget(120, self.isInterruptionRequested)
        try:
            budget.checkpoint()
            values = self._fetch(budget)
            budget.checkpoint()
        except RequestCancelled:
            return
        except RequestDeadlineExceeded:
            if not self.isInterruptionRequested():
                self.transient_failure = TransientFailureKind.DEADLINE
                self.error.emit(ErrorKind.TIMEOUT.value)
        except Exception as exc:
            if not self.isInterruptionRequested():
                self.transient_failure = transient_failure_kind(exc)
                self.error.emit(safe_error_detail(exc))
        else:
            self.result.emit(values)

    def _fetch(self, budget: RequestBudget) -> dict:
        return fetch_account_data(budget, dashboard_ref=self.dashboard_ref,
                                  phone=self.phone, show_browser=self.show_browser,
                                  root=ROOT, diagnostic=diagnostic,
                                  safe_error_detail=safe_error_detail)

class ProgressTrack(QFrame):
    """Notify the widget when the track receives its final layout geometry."""

    resized = Signal()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.resized.emit()


def setup_install_id():
    """Read an installation event only from a verified installed copy."""
    from setup_install import installation_id
    return installation_id()


def windows_registration():
    """Return exact managed registration or absence; reject foreign entries."""
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                            r'Software\Microsoft\Windows\CurrentVersion\Run') as key:
            value, kind = winreg.QueryValueEx(key, 'DatamanieWidget')
    except FileNotFoundError:
        return ()
    if kind != winreg.REG_SZ or value not in (startup_command(), startup_command(legacy=True)):
        raise RuntimeError('Unrecognized startup registration')
    return (value, kind)


def setup_registration():
    """Distinguish verified absence from an unavailable or unsafe OS state."""
    try:
        if startup_supported():
            if sys.platform == 'win32':
                startup_command()  # A missing executable cannot be registered.
                return windows_registration()
            from startup_linux import setup_registration as inspect_linux
            return inspect_linux()
    except (OSError, RuntimeError, ValueError):
        pass
    return None


def change_registration(previous, enabled, *, restore=None):
    """Recheck ownership and verify the resulting registration after mutation."""
    if previous is None or setup_registration() != previous:
        raise setup_commit.Conflict()
    legacy = False
    if sys.platform == 'win32':
        target = startup_command() if enabled else None
        if restore:
            target = restore[0]
            legacy = target == startup_command(legacy=True)
            if target != startup_command(legacy=legacy):
                raise setup_commit.Conflict()
    else:
        import startup_linux as backend
        if restore:
            legacy = restore[0] == backend._entry_content(legacy=True)
        target = backend._entry_content(legacy=legacy) if enabled else None
        if restore and target != restore[0]:
            raise setup_commit.Conflict()
    try:
        if sys.platform == 'win32':
            set_windows_startup(enabled, previous=previous, legacy=legacy)
        else:
            backend.set_linux_startup(enabled, previous=previous, legacy=legacy)
        observed = setup_registration()
        if observed is None or (observed[0] if observed else None) != target:
            raise setup_commit.PartialChange()
        return observed
    except Exception as error:
        if setup_registration() != previous:
            raise setup_commit.PartialChange() from error
        raise setup_commit.StartupFailure() from error


def setup_pending(settings):
    """Compare the current native event with the last acknowledged event."""
    from data_validation import valid_setup_install_id
    event = setup_install_id()
    return valid_setup_install_id(event) and event != settings.get('setup_install_id')


def setup_snapshot():
    """Capture the profile, account authorization, install event and OS registration."""
    return setup_commit.snapshot(CONFIG, credential_state(), account_artifacts_present(),
                                 setup_install_id(), setup_registration())


def edit_setup(parent, active, mode):
    """Return (settings, prompt for login, cancelled) without adopting another account."""
    from setup_dialog import SetupDialog
    from setup_flow import setup_action, preference_draft
    try:
        before = setup_snapshot()
        allowed, reason = validate_session_write(
            active, before.saved, before.status, before.credentials, before.artifacts)
        if not allowed:
            if parent is not None:
                parent.activate_session_block(reason, before.status)
                return None, False, True
            raise setup_commit.Conflict()
        action = setup_action(before.saved, before.status, before.credentials,
                              before.artifacts, mode=mode, install_id=before.installation)
        if action in ('none', 'recovery'):
            return None, False, False
        actual = None if before.startup is None else bool(before.startup)
        current = preference_draft(before.saved, initial_language=active['language'],
                                   actual_autostart=actual)
        defaults = preference_draft({}, use_current=False, initial_language=initial_language(),
                                    actual_autostart=actual)
        dialog = SetupDialog(current, defaults, action=action, parent=parent)
        dialog.actual_startup = actual
        dialog._startup_notice_changed()
        try:
            if dialog.exec() != QDialog.DialogCode.Accepted:
                return None, False, True
            draft = dialog.result_draft
        finally:
            dialog.deleteLater()
        if parent is not None and (parent._closing or parent.blocked):
            return None, False, True
        try:
            result = setup_commit.commit(CONFIG, before, active, draft,
                                         setup_snapshot, change_registration)
        except setup_commit.StartupFailure:
            # Retry without touching startup only after explicit user consent.
            if show_question(parent, APP_NAME, tr(
                    'Automatické spuštění se nepodařilo změnit. Uložit ostatní předvolby?')) != QMessageBox.Yes:
                return None, False, True
            if parent is not None and (parent._closing or parent.blocked):
                return None, False, True
            from dataclasses import replace
            result = setup_commit.commit(CONFIG, before, active, replace(draft, autostart=None),
                                         setup_snapshot, change_registration)
        return result, before.credentials == 'missing', False
    except setup_commit.PartialChange:
        message = 'Ověřte nastavení widgetu i automatické spouštění. Změny mohly být uloženy jen částečně.'
    except setup_commit.Conflict:
        if parent is not None and not parent._closing and not parent.blocked:
            saved, status = read_json_object(CONFIG)
            allowed, reason = validate_session_write(
                active, saved, status, credential_state(), account_artifacts_present())
            if not allowed:
                parent.activate_session_block(reason, status)
                return None, False, True
        message = 'Nastavení se změnilo. Otevřete průvodce znovu.'
    except (OSError, ValueError, RuntimeError, TypeError):
        message = 'Nastavení se nepodařilo uložit. Zkuste to znovu.'
    show_warning(parent, APP_NAME, tr(message))
    return None, False, True


def startup_setup(args):
    """Run manual setup before widget creation; return (stop, login, cancelled).

    Autostart, demo, handoff and recovery bypass the initial wizard.
    Cancellation stops a clean launch only while the profile remains absent.
    """
    if args.demo or args.autostart or args.handoff_from is not None:
        return False, False, False
    active = load_session_settings()
    if active['session_reset_pending']:
        return False, False, False
    set_language(active['language'])
    if not setup_pending(active) and (active['welcome_seen'] or credential_state() == 'present'):
        return False, False, False
    result, login, cancelled = edit_setup(None, active, 'manual')
    return cancelled and not CONFIG.exists(), login, cancelled


class Widget(QWidget):
    """Display account data and coordinate UI state and background refreshes."""
    def __init__(self, demo: bool, show_browser: bool = False):
        """Initialize widget state, controls and refresh timers."""
        super().__init__()
        self._setup_active = self._setup_pending = self._setup_refresh = False
        self.demo = demo
        self.show_browser = show_browser
        self.settings = load_session_settings(demo)
        self.language = self.settings["language"]
        set_language(self.language)
        self.interval = self.settings["refresh_minutes"]
        self._transient_failures = 0
        self._auth_protection_hold = None
        self.blocked = not demo and self.settings["session_reset_pending"]
        self.configured = demo or (not self.blocked and bool(get_credentials()))
        self.theme = self.settings["theme"]
        self._labels = []
        self.scale = self.settings["widget_scale"]
        self.fetching = False
        self.paused = self.settings["paused"]
        self.last_error = False
        self.error_label = ""
        self.values = {}
        if demo:
            self.values = dict(remaining_gb=33.3, total_gb=100, credit=333, bonus_credit=33, expiry="3.3.3333", updated_at=None, phone="999 333 333")
        elif self.configured and not self.blocked:
            cached, cache_status = read_json_object(CACHE)
            if cache_status == "ok":
                self.values = validate_account_data(cached)
            if self.values:
                cache_ref = self.values["dashboard_ref"]
                configured_ref = self.settings["dashboard_ref"]
                if configured_ref not in ("auto", cache_ref) or self.values.get("phone", "") != self.settings["phone"]:
                    self.values = {}
        self.fetcher = None
        # Track request validity independently of worker execution.
        self._fetch_generation = 0
        self._refresh_pending = False
        # A pending edit waits until the owned worker is released.
        # An active edit excludes refreshes and duplicate dialogs.
        self._credentials_edit_pending = False
        self._credentials_edit_active = False
        self._closing = False
        self.drag_start = None
        self.setWindowTitle(APP_NAME)
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setFixedSize(self.px(280), self.px(250))
        self.build_ui()
        self._init_tray()
        self.update_values()
        if self.settings.get('x') is not None:
            self.move(int(self.settings['x']), int(self.settings['y']))
        self.keep_on_screen()
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.refresh)
        if self.configured and not self.blocked and not self.paused and not demo:
            self._restart_refresh_timer()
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


    def _init_tray(self):
        """Create a shared Windows and Linux notification-area icon."""
        self._tray = None
        self._tray_hidden = False
        # Temporary minimization is never stored in preferences.
        self._tray_minimized = False
        if not QSystemTrayIcon.isSystemTrayAvailable():
            return

        # The same resource is available in source and frozen builds.
        icon = QIcon(str(Path(__file__).resolve().with_name("DatamanieWidget.ico")))
        if icon.isNull():
            return

        self._tray = QSystemTrayIcon(icon, self)
        self._tray_menu = QMenu(self)
        # The checked action represents the actual persistent hide mode.
        self._tray_hide_action = self._tray_menu.addAction(
            tr("Skr\u00fdt widget")
        )
        self._tray_hide_action.setCheckable(True)
        self._tray_hide_action.setChecked(False)
        self._tray_hide_action.triggered.connect(self._set_tray_hidden)
        self._tray_menu.addSeparator()
        self._tray_exit_action = self._tray_menu.addAction(
            tr("Ukon\u010dit"), self.close
        )
        self._tray.setContextMenu(self._tray_menu)
        self._tray.activated.connect(self._tray_activated)
        self._tray.setToolTip(APP_NAME)
        self._tray.show()

    def _tray_activated(self, reason):
        """Toggle temporary minimization without changing preferences."""
        if reason != QSystemTrayIcon.ActivationReason.Trigger:
            return
        if self._closing or self._tray_hidden:
            return
        if QApplication.activeModalWidget() is not None:
            return

        # Qt.Tool activity can disagree with the X11 window manager.
        # Use the native state only for explicit notification-area clicks.
        native = None
        if sys.platform == 'linux' and QApplication.platformName() == 'xcb':
            from tray_linux import is_active, activate
            native = (is_active, activate)

        active = False
        if self.isVisible():
            if native is not None:
                active = native[0]('xcb', int(self.winId()))
            else:
                active = None
                # The Windows shell may take foreground focus before
                # Qt delivers the notification-area activation signal.
                if sys.platform == 'win32':
                    tracker = getattr(self, '_windows_tray_tracker', None)
                    if tracker is not None:
                        active = tracker.is_active()
            # None means native tracking is unavailable, not inactive.
            # Preserve the Qt fallback for unsupported or failed tracking.
            if active is None:
                active = self.isActiveWindow()

        # A visible but inactive widget must be raised, not hidden.
        if active:
            self._minimize_to_tray()
        elif native is not None:
            self._show_from_tray(native_activate=native[1])
        else:
            self._show_from_tray()

    def _minimize_to_tray(self):
        """Temporarily hide the widget while retaining background activity."""
        if self._closing or self._tray_hidden:
            return False
        if QApplication.activeModalWidget() is not None:
            return False
        if self._tray is None or not self._tray.isVisible():
            return False
        if not QSystemTrayIcon.isSystemTrayAvailable():
            return False

        # Do not change the persistent action or saved hide preference.
        # Explicit visibility changes invalidate remembered activity.
        self._tray_minimized = True
        if sys.platform == 'win32':
            tracker = getattr(self, '_windows_tray_tracker', None)
            if tracker is not None:
                tracker.reset()
        self.hide()
        return True

    def _show_from_tray(self, native_activate=None):
        """Restore presentation without changing the saved preference."""
        if self._closing:
            return
        self._tray_hidden = False
        self._tray_minimized = False
        if self._tray is not None:
            self._tray_hide_action.setChecked(False)
        # Preserve the accepted X11 activation sequence without
        # unnecessarily remapping an already visible normal window.
        if native_activate is not None:
            if not self.isVisible() or self.isMinimized():
                self.showNormal()
            if native_activate('xcb', int(self.winId())):
                return

        if sys.platform == 'win32':
            tracker = getattr(self, '_windows_tray_tracker', None)
            if tracker is not None:
                tracker.reset()

        # Keep the original Qt path for unsupported platforms,
        # recoverable native failures and automatic recovery.
        self.showNormal()
        self.raise_()
        self.activateWindow()

    def _hide_to_tray(self):
        """Hide presentation only when a recovery path is available."""
        if self._closing or QApplication.activeModalWidget() is not None:
            return False
        if self._tray is None or not self._tray.isVisible():
            return False
        if not QSystemTrayIcon.isSystemTrayAvailable():
            return False
        self._tray_hidden = True
        self._tray_minimized = False
        if sys.platform == 'win32':
            tracker = getattr(self, '_windows_tray_tracker', None)
            if tracker is not None:
                tracker.reset()
        self._tray_hide_action.setChecked(True)
        self.hide()
        return True

    def _set_tray_hidden(self, checked):
        """Apply an explicit user choice and persist ordinary preferences."""
        if self._closing or getattr(self, '_setup_active', False) is True:
            return
        if checked:
            if not self._hide_to_tray():
                self._tray_hide_action.setChecked(self._tray_hidden)
                return
        else:
            self._show_from_tray()

        # Use the existing guarded preference writer.
        # Blocked sessions may change presentation in memory only.
        self.settings["hide_widget"] = bool(checked)
        self.persist_preferences()

    def _restore_tray_visibility(self):
        """Restore saved visibility without rewriting preferences."""
        # Setup and account recovery must remain accessible.
        if (
            self.settings.get("hide_widget", False)
            and self.configured
            and not self.blocked
            and self._hide_to_tray()
        ):
            return
        self.show()

    def _update_tray(self):
        """Reflect validated account state without requesting new data."""
        tray = getattr(self, "_tray", None)
        if tray is None or self._closing:
            return

        # Recover either hidden state if its tray becomes unavailable.
        if (self._tray_hidden or self._tray_minimized) and (
            not tray.isVisible()
            or not QSystemTrayIcon.isSystemTrayAvailable()
        ):
            self._show_from_tray()

        text = APP_NAME

        # Never expose cached account data across a blocked session.
        if self.values and (self.demo or (self.configured and not self.blocked)):
            remaining = self.values.get("remaining_gb")
            if remaining is not None:
                text += "\n" + tr("Zb\u00fdvaj\u00edc\u00ed data: ") + number(float(remaining)) + " GB"
                if not self.demo and (self.last_error or self._auth_protection_hold is not None or self.is_data_stale()):
                    text += "\n" + tr("Neaktu\u00e1ln\u00ed data")
        if not self.demo and not self.blocked and self._auth_protection_hold is not None:
            label, _ = classify_error(self._auth_protection_hold)
            text += '\n' + tr(label)
        if tray.toolTip() != text:
            tray.setToolTip(text)

    def _translate_tray(self):
        """Update existing actions without recreating the tray icon."""
        if getattr(self, "_tray", None) is None:
            return
        self._tray_hide_action.setText(tr("Skr\u00fdt widget"))
        self._tray_exit_action.setText(tr("Ukon\u010dit"))
        self._update_tray()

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
        if self._closing:
            return
        current = self._dpi_signature()
        if current != self._dpi_last:
            diagnostic(LogEvent.DPI_TRANSITION, old=self._dpi_last, new=current)
            previous = self._dpi_last
            self._dpi_last = current
            if sys.platform == "win32" and previous is not None and current is not None and previous[:2] != current[:2]:
                self._dpi_rebuild_timer.start()

    def _dpi_rebuild(self):
        """Restore rendering after a Windows DPI transition (BUG-01).

        A distinct temporary size is intentional: repainting or rebuilding at
        the same size did not reliably repair clipping. Keep both transitions
        and the debounce delay unless dynamic DPI regression tests pass.
        The temporary 90% scale is outside the selectable user scale steps.
        It is distinct from the selected scale and is not a user preference.
        Neither temporary size nor position is persisted by this operation.
        See docs/DPI_WORKAROUND.md for the investigation and validation.
        """
        if self._closing:
            return
        if not self.isVisible():
            return
        if self.drag_start is not None or QApplication.activePopupWidget() is not None or QApplication.activeModalWidget() is not None:
            self._dpi_rebuild_timer.start()
            return
        selected = self.scale
        position = self.pos()
        diagnostic(LogEvent.DPI_START, scale=selected)
        try:
            self.set_scale(90, force=True)
        finally:
            self.set_scale(selected, force=True)
            self.move(position)
            self.keep_on_screen()
            self.update()
        diagnostic(LogEvent.DPI_END, scale=self.scale)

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
        if self._closing:
            return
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
            self.persist_preferences()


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
            self.persist_preferences()

    def label(self, s='', size=12, color=TEXT, bold=False):
        """Create a label using the current widget scale."""
        l = QLabel()
        # Widget labels never interpret input as rich text.
        l.setTextFormat(Qt.TextFormat.PlainText)
        l.setText(s)
        f = QFont('Segoe UI' if sys.platform == 'win32' else 'DejaVu Sans')
        f.setPointSizeF(size * self.scale / 100)
        f.setBold(bold)
        l.setFont(f)
        l.setProperty('colorRole', 'muted' if color == MUTED else ('accent' if color == BLUE else 'text'))
        self._labels.append(l)
        l.setStyleSheet(f'QLabel {{ color:{color}; background:transparent; }}')
        return l

    def build_ui(self):
        """Construct the visual controls and their layout."""
        root = QVBoxLayout(self)
        root.setContentsMargins(*(self.px(n) for n in (14, 12, 14, 11)))
        root.setSpacing(0)
        header = QHBoxLayout()
        header.setSpacing(max(1, self.px(5)))
        header.addWidget(self.label('◉', 14, BLUE))
        header.addWidget(self.label('O₂ DATAMANIE', 10, TEXT, True))
        header.addStretch()
        self.status = self.label(tr('● Ukázka') if self.demo else tr('● Načítání'), 7, '#157740')
        self.status.setStyleSheet(self.scaled_style(
            'QLabel { background:#d9f5e4; border-radius:9px; '
            'color:#14733e; padding:4px 7px; }'
            'QToolTip { background-color:#d9f5e4; color:#14733e; '
            'border:1px solid #14733e; border-radius:0; '
            'padding:4px 7px; }'
        ))
        header.addWidget(self.status)
        root.addLayout(header)
        root.addSpacing(max(1, self.px(10)))
        amount = QHBoxLayout()
        amount.setSpacing(max(1, self.px(3)))
        self.remaining = self.label('— GB', 19, TEXT, True)
        amount.addWidget(self.remaining)
        self.total = self.label('/ — GB', 9, MUTED)
        amount.addWidget(self.total)
        amount.addStretch()
        root.addLayout(amount)
        # Show package renewal directly below the remaining allowance.
        self.expiry = self.label(tr('Obnova: ') + '\u2014', 9, MUTED)
        self.expiry.setWordWrap(False)
        root.addWidget(self.expiry)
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
        # Keep credit in a single row with a shared tooltip surface.
        # Detailed balance information and expiry dates are rendered separately.
        self.credit_row = QWidget()
        credit_layout = QHBoxLayout(self.credit_row)
        credit_layout.setContentsMargins(0, 0, 0, 0)
        credit_layout.setSpacing(max(1, self.px(4)))

        self.credit_title = self.label(tr('Kredit') + ':', 9, MUTED)
        self.credit = self.label(display_credit(None), 12, TEXT, True)

        self.credit_title.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        self.credit.setAlignment(Qt.AlignRight | Qt.AlignVCenter)

        credit_layout.addWidget(self.credit_title)
        credit_layout.addStretch(1)
        # Keep the fallback marker compact and visually secondary.
        credit_amount_layout = QHBoxLayout()
        credit_amount_layout.setContentsMargins(0, 0, 0, 0)
        credit_amount_layout.setSpacing(0)
        credit_amount_layout.addWidget(self.credit)
        self.credit_marker = self.label('*', 8, MUTED)
        self.credit_marker.setAlignment(Qt.AlignLeft | Qt.AlignTop)
        self.credit_marker.hide()
        credit_amount_layout.addWidget(self.credit_marker)
        credit_layout.addLayout(credit_amount_layout)

        root.addWidget(self.credit_row)
        root.addSpacing(max(1, self.px(12)))

        self.credit_divider = QFrame()
        self.credit_divider.setFixedHeight(max(1, self.px(1)))
        self.credit_divider.setStyleSheet('background:#e8e8e8;')
        root.addWidget(self.credit_divider)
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
            item.setStyleSheet(f'QLabel {{ color:{color}; background:transparent; }}')
        self.progress.setStyleSheet(self.scaled_style('background:#424956; border-radius:5px;' if self.theme == 'dark' else 'background:#ededed; border-radius:5px;'))
        self.fill.setStyleSheet(self.scaled_style(f'background:{BLUE}; border-radius:5px;'))
        divider_style = 'background:#3b424e;' if self.theme == 'dark' else 'background:#e8e8e8;'
        self.divider.setStyleSheet(divider_style)
        self.credit_divider.setStyleSheet(divider_style)
        self.settings_button.setStyleSheet(self.scaled_style('QPushButton {border:0;background:transparent;color:%s;font-size:17px;}' % muted))
        # Apply a consistent tooltip style throughout this process.
        # Preserve the native platform style for menus and dialogs.
        dark = self.theme == 'dark'
        tooltip_bg = '#20242d' if dark else BG
        tooltip_fg = muted
        # Match the rectangular tooltip border to its text color.
        tooltip_border = tooltip_fg

        tooltip_style = self.scaled_style(
            f'QToolTip {{ background-color:{tooltip_bg};'
            f'color:{tooltip_fg}; border:1px solid {tooltip_border};'
            'border-radius:0; padding:6px; }'
        )

        from PySide6.QtWidgets import QToolTip

        QToolTip.hideText()
        QApplication.instance().setStyleSheet(tooltip_style)

        self.setToolTip(safe_tooltip('Datamanie Widget'))
        self.update_status()
        self.update()

    def set_theme(self, name):
        """Change and persist the selected theme."""
        if name == self.theme:
            return
        self.theme = name
        self.settings['theme'] = name
        self.persist_preferences()
        self.apply_theme()

        # Rebuild credit details using the new theme separator color.
        # Never restore account details from a blocked session.
        values = self.values if (
            self.demo or (self.configured and not self.blocked)
        ) else None
        self.update_credit_presentation(values)

    def resizeEvent(self, event):
        """Update the progress bar after a resize."""
        super().resizeEvent(event)
        self.update_bar()

    def update_bar(self):
        """Size the progress fill from the remaining allowance."""
        if not hasattr(self, 'fill'):
            return
        total = self.values.get('total_gb')
        available = self.values.get('remaining_gb')
        # Unknown allowance values must not produce a misleading fill.
        if total is None or available is None or total <= 0:
            self.fill.setGeometry(0, 0, 0, self.progress.height())
            return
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
        except (ValueError, TypeError, OverflowError, OSError):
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
                legacy = self.values.get('expiry', '')
                if not isinstance(legacy, str):
                    return False
                old = datetime.strptime(legacy.replace(' ', ''), '%d.%m.%Y').date()
                return datetime.now().date() > old
            except (ValueError, TypeError, OverflowError, OSError):
                return False
        try:
            end = datetime.fromisoformat(iso)
            return datetime.now(end.tzinfo) >= end if end.tzinfo else datetime.now() >= end
        except (ValueError, TypeError, OverflowError, OSError):
            return False

    def daily_average(self):
        'Calculate finite average daily usage from the active package period.'
        from math import isfinite
        # Assume a 30-day allowance period for the calculation.
        try:
            end = datetime.fromisoformat(self.values['expiry_iso'])
            now = datetime.now(end.tzinfo) if end.tzinfo else datetime.now()
            elapsed = (now - (end - timedelta(days=30))).total_seconds() / 86400
            if not 0 < elapsed <= 30.1 or self.expired_period():
                return None
            used = float(self.values['total_gb']) - float(self.values['remaining_gb'])
            average = max(0, used / elapsed)
            # Finite inputs can still produce an infinite quotient.
            return average if isfinite(average) else None
        except (KeyError, ValueError, TypeError, ZeroDivisionError, OverflowError, OSError):
            return None

    def block_details(self):
        return session_block_message(self.settings.get('session_block_reason'))

    def show_session_block_warning(self):
        if self.demo or not self.blocked:
            return
        label, hint = self.block_details()
        show_warning(self, tr('● Relace blokována'), label + chr(10)*2 + hint)

    def is_data_stale(self):
        'Evaluate data freshness using a single age measurement.'
        if self.expired_period():
            return True
        age = self.data_age()
        # Future timestamps cannot establish reliable data freshness.
        return age is None or age < timedelta(0) or age > timedelta(minutes=2 * self.interval)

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
        elif self._auth_protection_hold is not None:
            label, category = classify_error(self._auth_protection_hold)
            message = '● ' + tr(label)
            if category == ErrorKind.CAPTCHA_REQUIRED.value:
                bg, fg = '#fff0cb', '#7a5300'
            else:
                bg, fg = '#ffe4df', '#9b3026'
        elif self.last_error:
            message, bg, fg = '● ' + (tr(self.error_label) if self.error_label else tr('Chyba')), '#ffe4df', '#9b3026'
        elif not self.values:
            message, bg, fg = tr('● Bez dat'), '#ffe4df', '#9b3026'
        elif self.is_data_stale():
            message, bg, fg = tr('● Neaktuální'), '#ffe4df', '#9b3026'
        else:
            message, bg, fg = tr('● Aktuální'), '#d9f5e4', '#14733e'
        if self.blocked and not self.demo:
            label, hint = self.block_details()
            self.status.setToolTip(safe_tooltip(chr(10).join((message, label, hint))))
        elif not self.demo and self._auth_protection_hold is not None:
            self.status.setToolTip(safe_tooltip(
                message + '\n' + tr(error_advice(self._auth_protection_hold))
                + '\n' + tr('Automatické aktualizace jsou pozastaveny.')
            ))
        else:
            self.status.setToolTip(safe_tooltip(message))
        available = max(1, self.width() - self.px(164))
        self._update_tray()
        self.status.setText(self.status.fontMetrics().elidedText(message, Qt.ElideRight, available))
        self.status.setStyleSheet(self.scaled_style(
            f'QLabel {{ background:{bg}; border-radius:9px; '
            f'color:{fg}; padding:4px 7px; }}'
            f'QToolTip {{ background-color:{bg}; color:{fg}; '
            f'border:1px solid {fg}; border-radius:0; '
            'padding:4px 7px; }'
        ))

    def update_allowance_labels(self, available=None, total=None):
        'Fit allowance labels into the available width without losing full values.'
        remaining_text = number(available) + ' GB' if available is not None else '— GB'
        total_text = '/ ' + (number(total) if total is not None else '—') + ' GB'
        # Match the amount row margins and spacing at the current scale.
        budget = max(1, self.width() - self.px(28) - 2 * max(1, self.px(3)))
        remaining_width = self.remaining.fontMetrics().horizontalAdvance(remaining_text)
        total_width = self.total.fontMetrics().horizontalAdvance(total_text)
        # Reserve space for the smaller total label while sharing excess width.
        total_limit = min(total_width, max(1, budget // 3))
        remaining_limit = max(1, budget - total_limit)
        if remaining_width < remaining_limit:
            total_limit = max(1, budget - remaining_width)
        for label, full_text, limit in ((self.remaining, remaining_text, remaining_limit), (self.total, total_text, total_limit)):
            shown = label.fontMetrics().elidedText(full_text, Qt.ElideRight, limit)
            label.setText(shown)
            label.setToolTip(safe_tooltip(full_text if shown != full_text else str()))

    def update_credit_presentation(self, values=None):
        """Render credit and expiry details without network or storage access."""
        values = values or {}
        credit = values.get('credit')
        bonus = values.get('bonus_credit')
        reported = values.get('credit_reported')

        formatted = display_credit_balances(credit, bonus, reported)
        fallback = credit is None and bonus is None and reported is not None

        # Display the marker only for an unclassified reported balance.
        self.credit.setText(formatted.removesuffix('*') if fallback else formatted)
        self.credit_marker.setVisible(fallback)

        def expiry_text(key):
            """Display an available timestamp using the selected language."""
            value = values.get(key)
            if isinstance(value, str) and 'T' in value:
                try:
                    return display_date(
                        datetime.fromisoformat(value), timestamp=True
                    )
                except (ValueError, TypeError, OverflowError):
                    pass
            return '\u2014'

        details = []

        # Explain the asterisk only when the unclassified fallback is shown.
        if credit is None and bonus is None and reported is not None:
            details.extend((
                tr('* Rozd\u011blen\u00ed kreditu nen\u00ed dostupn\u00e9.'),
                tr('Dostupn\u00fd \u00fadaj o kreditu') + ': '
                + display_credit_balances(reported, 0),
                '',
            ))

        details.extend((
            tr('Standardn\u00ed kredit') + ': '
            + display_credit_balances(credit, 0),
            tr('Platnost') + ': ' + expiry_text('credit_expiry_iso'),
            '',
            tr('Bonusov\u00fd kredit') + ': '
            + display_credit_balances(bonus, 0),
            tr('Platnost') + ': ' + expiry_text('bonus_credit_expiry_iso'),
        ))

        # Render only trusted markup; escape every dynamic text fragment.
        # Separate standard and bonus balances with a horizontal rule.
        sections = []
        lines = []
        for detail in details:
            if detail:
                lines.append(html_escape(detail, quote=True))
            elif lines:
                sections.append('<br>'.join(lines))
                lines = []

        if lines:
            sections.append('<br>'.join(lines))

        divider_color = '#3b424e' if self.theme == 'dark' else '#e8e8e8'
        separator = f'<hr color="{divider_color}">'
        tooltip = '<qt>' + separator.join(sections) + '</qt>'

        # Replace previous details on every surface, including after sign-out.
        for widget in (
            self.credit_row, self.credit_title,
            self.credit, self.credit_marker,
        ):
            widget.setToolTip(tooltip)

    def update_values(self):
        """Render current values and status without initiating network requests."""
        # Clear derived presentation state before rendering current values.
        self.footer_info.setToolTip(safe_tooltip(str()))
        if getattr(self, '_block_tooltip_active', False):
            self.updated.setToolTip(safe_tooltip(str()))
            self._block_tooltip_active = False
        if self.values and (self.demo or not self.blocked):
            total = self.values.get('total_gb')
            avail = self.values.get('remaining_gb')
            self.update_allowance_labels(avail, total)
            # Derive usage only when both allowance values are known.
            if total is not None and avail is not None and total > 0:
                self.spent.setText(tr('Spotřebováno ') + str(number(max(0, total - avail))) + ' GB')
                # Divide first to avoid overflow for large finite allowances.
                self.percent.setText(display_percent(100 * (avail / total)) + tr(' zbývá'))
            else:
                self.spent.setText(tr('Spotřebováno ') + '\u2014 GB')
                self.percent.setText('\u2014 %' + tr(' zbývá'))
            self.update_credit_presentation(self.values)
            # Prefer the exact API timestamp; older caches may contain only a date.
            renewal = format_expiry(self.values.get('expiry', '\u2014'))
            expiry_iso = self.values.get('expiry_iso')
            if isinstance(expiry_iso, str) and 'T' in expiry_iso:
                try:
                    renewal = display_date(datetime.fromisoformat(expiry_iso), timestamp=True)
                except ValueError:
                    pass
            self.expiry.setText(tr('Obnova: ') + renewal)
            self.update_bar()
            avg = self.daily_average()
            if avg is not None and not self.demo:
                self.footer_info.setText(('⟳ ' + str(self.interval) + ' min  ·  Ø ' + str(number(avg, 2)) + tr(' GB/den')))
                self.footer_info.setToolTip(safe_tooltip(tr('Průměrná denní spotřeba od začátku aktuálního 30denního období.')))
            else:
                self.footer_info.setText((tr('⟳ Aktualizace každých ') + str(self.interval) + ' min'))
            at = self.values.get('updated_at')
            if at:
                try:
                    self.updated.setText(tr('Aktualizováno ') + display_date(datetime.fromisoformat(at), timestamp=True))
                except ValueError:
                    self.updated.setText(tr('Údaje z poslední aktualizace'))
            else:
                if self.demo:
                    self.updated.setText(tr('Ukázkové číslo: ') + self.values['phone'])
                else:
                    self.updated.setText(tr('Ukázkové údaje z 6. 11. 2026'))
            if self.expired_period():
                self.updated.setText(tr('Pozor: může jít o předchozí balíček'))
        else:
            self.update_allowance_labels()
            self.update_credit_presentation()
            self.expiry.setText(tr('Obnova: ') + '\u2014')
            self.spent.setText('')
            self.percent.setText('')
            self.update_bar()
            if self.blocked and not self.demo:
                label, hint = self.block_details()
                self.updated.setText(label)
                self.updated.setToolTip(safe_tooltip(chr(10).join((label, hint))))
                self._block_tooltip_active = True
            else:
                self.updated.setText(tr('Nastavte e-mail a heslo') if not self.configured else tr('Zatím nemáme žádná data z O₂'))
            self.footer_info.setText((tr('⟳ Aktualizace každých ') + str(self.interval) + ' min'))
        if not self.demo and not self.blocked and self._auth_protection_hold is not None:
            self.footer_info.setText(tr('Autoaktualizace pozastaveny.'))
            self.footer_info.setToolTip(safe_tooltip(tr(error_advice(self._auth_protection_hold))))
        self.update_status()

    def activate_session_block(self, reason, status):
        'Activate a fail-closed account barrier and hide previously loaded data.'
        if self.demo or self.blocked:
            return
        # Invalidate outstanding callbacks and cancel deferred refresh before blocking.
        self._invalidate_fetch_generation()
        self._refresh_pending = False
        # A newly activated session barrier cancels a deferred edit.
        self._credentials_edit_pending = False
        self.blocked = True
        self.configured = False
        self.timer.stop()
        self._reset_refresh_backoff()
        self.fetching = False
        self.values = {}
        self.last_error = False
        self.error_label = str()
        self.settings.update(session_reset_pending=True, session_block_reason=reason)
        if self.fetcher is not None and self.fetcher.isRunning():
            self.fetcher.requestInterruption()
        # Preserve external settings without adopting them into the active session.
        if status in ('ok', 'missing'):
            try:
                saved, current_status = read_json_object(CONFIG)
                if current_status in ('ok', 'missing'):
                    candidate = dict(saved if current_status == 'ok' else self.settings)
                    previous = candidate.get('session_block_reason')
                    if candidate.get('session_reset_pending') is True and isinstance(previous, str) and previous in SESSION_BLOCK_REASONS:
                        self.settings['session_block_reason'] = previous
                    candidate.update(session_reset_pending=True, session_block_reason=self.settings['session_block_reason'])
                    write_json(CONFIG, candidate)
            except (OSError, ValueError, TypeError):
                self.settings['session_block_reason'] = 'config_write_failed'
        diagnostic(LogEvent.SESSION_VALIDATION_FAILED)
        self.update_values()
        if self._tray_hidden or self._tray_minimized:
            self._show_from_tray()
        self.show_session_block_warning()


    def check_session_before_refresh(self):
        'Revalidate the account state before allowing another refresh.'
        if self.demo or self.blocked:
            return False
        saved, status = read_json_object(CONFIG)
        state, reason = validate_refresh_session(self.settings, saved, status, credential_state(), account_artifacts_present())
        if state == 'ready':
            self.configured = True
            return True
        if state == 'blocked':
            self.activate_session_block(reason, status)
            return False
        # A clean unconfigured account needs no persistent reset barrier.
        self.timer.stop()
        self.configured = False
        self.fetching = False
        self.values = {}
        self.last_error = False
        self.error_label = str()
        self.update_values()
        return False

    def _next_fetch_generation(self):
        'Allocate a new request generation on the GUI thread.'
        self._fetch_generation += 1
        return self._fetch_generation

    def _invalidate_fetch_generation(self):
        'Invalidate outstanding request callbacks before cancellation.'
        self._fetch_generation += 1

    def _is_current_fetch(self, worker, generation):
        'Accept callbacks only from the current valid worker generation.'
        return (not self._closing and worker is not None
                and worker is self.fetcher
                and generation == self._fetch_generation)

    def _restart_refresh_timer(self):
        'Schedule the effective interval only while automatic refresh is allowed.'
        if self._closing or self.demo or self.blocked or self.paused or not self.configured:
            return
        if self._auth_protection_hold is not None:
            self.timer.stop()
            return
        minutes = effective_refresh_minutes(self.interval, self._transient_failures)
        self.timer.start(minutes * 60 * 1000)

    def _reset_refresh_backoff(self):
        'Clear temporary backoff without changing persisted preferences.'
        self._transient_failures = 0


    def refresh(self, *, explicit=False):
        """Start a refresh only when the current session permits it."""
        if self._closing or self.demo or self.paused or self.fetcher is not None:
            return
        # Coalesce refresh requests while the modal wizard owns the session.
        if getattr(self, '_setup_active', False) is True:
            self._setup_refresh = True
            return
        if (self._credentials_edit_pending
                or self._credentials_edit_active):
            return
        # Only an explicit user action may attempt recovery from
        # remote authentication protection. Never clear it here.
        if self._auth_protection_hold is not None and explicit is not True:
            return
        # Validate the current account before creating a network worker.
        if not self.check_session_before_refresh():
            return
        ref = self.settings['dashboard_ref']
        self.fetching = True
        self.update_status()
        phone = self.settings['phone']
        generation = self._next_fetch_generation()
        self.fetcher = FetchThread(ref, self.show_browser, phone, self, generation=generation)
        self.fetcher.result.connect(self._receive_fetch_result, Qt.ConnectionType.QueuedConnection)
        self.fetcher.error.connect(self._receive_fetch_error, Qt.ConnectionType.QueuedConnection)
        self.fetcher.finished.connect(self.fetch_finished, Qt.ConnectionType.QueuedConnection)
        diagnostic(LogEvent.REFRESH_START)
        self.fetcher.start()

    @Slot(dict)
    def _receive_fetch_result(self, values):
        'Forward results only from the current valid request.'
        worker = self.sender()
        if not self._is_current_fetch(worker, getattr(worker, 'generation', None)):
            return
        if self.demo or self.blocked or self.paused or not self.configured:
            return
        # Consume the generation; thread ownership remains until fetch_finished.
        self._invalidate_fetch_generation()
        # Revalidate the account after the asynchronous network request.
        if not self.check_session_before_refresh():
            return
        self.got_result(values)

    @Slot(str)
    def _receive_fetch_error(self, message):
        'Forward errors only from the current valid request.'
        worker = self.sender()
        if not self._is_current_fetch(worker, getattr(worker, 'generation', None)):
            return
        if self.demo or self.blocked or self.paused or not self.configured:
            return
        # Consume the generation; thread ownership remains until fetch_finished.
        self._invalidate_fetch_generation()
        # Revalidate the account after the asynchronous network request.
        if not self.check_session_before_refresh():
            return
        if message in (
            ErrorKind.CAPTCHA_REQUIRED.value,
            ErrorKind.REQUEST_BLOCKED.value,
            ErrorKind.LOGIN_REJECTED.value,
        ):
            self._auth_protection_hold = message
            self._refresh_pending = False
            self.timer.stop()
        self.set_error(message)
        if self._auth_protection_hold is not None:
            return
        if isinstance(worker.transient_failure, TransientFailureKind):
            self._transient_failures = min(self._transient_failures + 1, 3)
            self._restart_refresh_timer()

    def got_result(self, values):
        # Validate the full record and account selection before use.
        # A cache write failure can occur after updating in-memory values.
        if self.demo or self.blocked or self.paused or not self.configured:
            return
        validated = validate_account_data(values)
        if not validated:
            self.set_error(ErrorKind.INVALID_DATA.value)
            return
        ref = self.settings['dashboard_ref']
        phone = self.settings['phone']
        if ref not in ('auto', validated['dashboard_ref']) or validated.get('phone', str()) != phone:
            self.set_error(ErrorKind.INVALID_DATA.value)
            return
        self.fetching = False
        self.last_error = False
        self.error_label = str()
        self.updated.setToolTip(safe_tooltip(str()))
        self.values = validated
        try:
            write_json(CACHE, validated)
        except (OSError, ValueError, TypeError):
            self.update_values()
            self.set_error(ErrorKind.OTHER.value)
            diagnostic(LogEvent.CACHE_WRITE_FAILED)
            return
        diagnostic(LogEvent.REFRESH_SUCCESS)
        protection_released = self._auth_protection_hold is not None
        self._auth_protection_hold = None
        if self._transient_failures or protection_released:
            self._reset_refresh_backoff()
            self._restart_refresh_timer()
        self.update_values()

    def set_error(self, message):
        """Display a classified fetch failure unless loading is paused."""
        if self.demo or self.blocked or self.paused or not self.configured:
            return
        self.fetching = False
        self.last_error = True
        self.error_label, category = classify_error(message)
        if self._auth_protection_hold is not None:
            self.footer_info.setText(tr('Autoaktualizace pozastaveny.'))
            self.footer_info.setToolTip(safe_tooltip(tr(error_advice(self._auth_protection_hold))))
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
        self.updated.setToolTip(safe_tooltip(tr('Poslední načtení selhalo: ') + tr(self.error_label) + '. ' + tr(advice)))
        diagnostic(LogEvent.ERROR, category=category)

    @Slot()
    def fetch_finished(self):
        'Release the owned worker after its thread has fully terminated.'
        worker = self.sender()
        if worker is None or worker is not self.fetcher:
            return
        # The finished signal can precede final native thread cleanup.
        worker.wait()
        self._invalidate_fetch_generation()
        self.fetcher = None
        worker.deleteLater()
        self.fetching = False
        # Consume the pending edit only after releasing worker ownership.
        # A credential edit takes priority over a deferred refresh.
        credentials_pending = self._credentials_edit_pending
        self._credentials_edit_pending = False
        pending = self._refresh_pending
        self._refresh_pending = False
        if self._closing:
            # Native thread cleanup is complete; no replacement may start.
            diagnostic(LogEvent.WORKER_SHUTDOWN)
            QApplication.instance().quit()
            return
        self.update_status()
        diagnostic(LogEvent.WORKER_FINISHED)
        # Defer setup until the worker has finished; credential edits take priority.
        if getattr(self, '_setup_pending', False) is True:
            self._setup_pending = False
            if not credentials_pending and not self.blocked:
                self._setup_refresh = pending
                self.first_run_guide(initial=False)
                return
        if credentials_pending:
            if self.blocked or self.demo:
                return
            # A successful credential change owns its replacement refresh.
            # Otherwise preserve the previously deferred refresh policy.
            if self.edit_credentials():
                return
        if (pending and not self._closing and not self.demo
                and not self.blocked and self.configured and not self.paused
                and self._auth_protection_hold is None):
            self.refresh()

    def toggle_pause(self):
        """Toggle loading and its refresh schedule."""
        if self._closing:
            return
        self.paused = not self.paused
        if self.paused:
            # Invalidate callbacks before persistence or worker cancellation.
            self._invalidate_fetch_generation()
            self._refresh_pending = False
        self.settings['paused'] = self.paused
        self.persist_preferences()
        if self._closing:
            return
        if self.paused:
            self.timer.stop()
            diagnostic(LogEvent.REFRESH_PAUSED)
            if self.fetcher and self.fetcher.isRunning():
                self.fetcher.requestInterruption()
            self.fetching = False
            self.update_status()
        else:
            if self.configured and not self.blocked and not self.demo:
                self._restart_refresh_timer()
            diagnostic(LogEvent.REFRESH_RESUMED)
            self.update_status()
            if self._closing or self.demo or self.blocked or not self.configured or self.paused:
                return
            if self._auth_protection_hold is not None:
                return
            if self.fetcher is not None:
                # Resume after the previous worker releases its browser profile.
                self._refresh_pending = True
            else:
                self.refresh()

    def toggle_diagnostics(self):
        """Toggle persistent diagnostic logging."""
        self.settings['diagnostics_enabled'] = not bool(self.settings.get('diagnostics_enabled', False))
        self.persist_preferences()
        diagnostic(LogEvent.DIAGNOSTICS_ENABLED if self.settings['diagnostics_enabled'] else LogEvent.DIAGNOSTICS_DISABLED)
        if self.settings['diagnostics_enabled']:
            show_information(self, tr('Diagnostika'),
                tr('Diagnostika se zapisuje do souboru diagnostic.log ve složce nastavení.\nDiagnostickou konzoli lze otevřít přepnutím režimu v menu Diagnostika.\nObě varianty nesmí běžet současně.'))

    def switch_variant(self, target_debug: bool):
        """Hand off to the other packaged variant, without two live widgets.

        The destination process waits for this PID to exit before acquiring the
        shared single-instance lock; the original GUI closes only after spawn.
        """
        if self.demo:
            return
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
        diagnostic(LogEvent.SWITCH_VARIANT, variant='diagnostic' if target_debug else 'normal')
        self.close()

    def switch_to_debug(self):
        """Request a switch to the diagnostic executable."""
        self.switch_variant(True)

    def switch_to_normal(self):
        """Request a switch to the normal executable."""
        self.switch_variant(False)

    def open_log(self):
        """Open the current diagnostic log."""
        self._open_named_log("diagnostic.log")

    def open_crash_log(self):
        """Open the current crash log."""
        self._open_named_log("crash.log")

    def _open_named_log(self, name):
        """Open an existing regular log without creating files."""
        if type(name) is not str or name not in ("diagnostic.log", "crash.log"):
            return
        title = tr("Diagnostika")
        try:
            path, root_info, info = inspect_log(ROOT, name)
        except FileNotFoundError:
            show_information(self, title, tr("Protokol zat\u00edm neexistuje."))
            return
        except OSError:
            show_warning(self, title, tr("Protokol nelze bezpe\u010dn\u011b otev\u0159\u00edt."))
            return
        box = QMessageBox(self)
        # Dialog messages are plain text only.
        box.setTextFormat(Qt.TextFormat.PlainText)
        apply_window_icon(box)
        box.setIcon(QMessageBox.Warning)
        box.setWindowTitle(title)
        box.setText(tr("Star\u0161\u00ed protokoly mohou obsahovat citliv\u00e9 \u00fadaje. P\u0159ed sd\u00edlen\u00edm zkontrolujte jejich obsah. Otev\u0159\u00edt protokol?"))
        box.setStandardButtons(QMessageBox.Yes | QMessageBox.No)
        localize_buttons(box)
        box.setDefaultButton(QMessageBox.No)
        box.setEscapeButton(QMessageBox.No)
        if box.exec() != QMessageBox.Yes:
            return
        try:
            current_path, current_root, current = inspect_log(ROOT, name)
            if (current_path != path or current_root != root_info
                    or current != info):
                raise OSError("Log changed before opening")
            if sys.platform == "win32":
                os.startfile(path)
            else:
                subprocess.Popen(["xdg-open", str(path)])
        except OSError:
            show_warning(self, title, tr("Protokol nelze bezpe\u010dn\u011b otev\u0159\u00edt."))

    def clear_log_files(self):
        """Clear only managed log files after explicit confirmation."""
        title = tr("Diagnostika")
        box = QMessageBox(self)
        # Dialog messages are plain text only.
        box.setTextFormat(Qt.TextFormat.PlainText)
        apply_window_icon(box)
        box.setIcon(QMessageBox.Question)
        box.setWindowTitle(title)
        box.setText(tr("Vymazat diagnostick\u00fd a havarijn\u00ed protokol v\u010detn\u011b archiv\u016f? Tuto akci nelze vr\u00e1tit."))
        box.setStandardButtons(QMessageBox.Yes | QMessageBox.No)
        localize_buttons(box)
        box.setDefaultButton(QMessageBox.No)
        box.setEscapeButton(QMessageBox.No)
        if box.exec() != QMessageBox.Yes:
            return
        if clear_logs(ROOT):
            show_information(self, title, tr("Protokoly byly vymaz\u00e1ny. P\u0159i dal\u0161\u00edm z\u00e1pisu mohou vzniknout nov\u00e9."))
        else:
            show_warning(self, title, tr("Protokoly se nepoda\u0159ilo zcela vymazat. N\u011bkter\u00e9 soubory ji\u017e mohly b\u00fdt odstran\u011bny."))

    def open_menu(self):
        """Build and show the widget menu opened by the gear button."""
        if getattr(self, '_setup_active', False) is True:
            return
        # Keep menus independent of the widget theme and use the platform style.
        menu = QMenu(self)
        menu.addAction(tr('Aktualizovat'), lambda: self.refresh(explicit=True))
        intervals = menu.addMenu(tr('Interval aktualizace'))
        for minutes in REFRESH_INTERVALS:
            action = intervals.addAction((str(minutes) + tr(' minut')))
            action.setCheckable(True)
            action.setChecked(minutes == self.interval)
            action.triggered.connect(lambda checked=False, m=minutes: self.set_interval(m))
        menu.addAction(tr('Pokračovat v načítání') if self.paused else tr('Zastavit načítání'), self.toggle_pause)
        menu.addSeparator()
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
        menu.addSeparator()
        # Account operations are unavailable in demo mode.
        if not self.demo:
            account_menu = menu.addMenu(tr('Účet a služba'))
            account_menu.addAction(tr('Nastavit e-mail / heslo…'), self.edit_credentials)
            account_menu.addAction(tr('Filtr telefonního čísla…'), self.edit_phone)
            account_menu.addAction(tr('Znovu vyhledat Datamanii'), self.enable_autodetect)
            account_menu.addSeparator()
            account_menu.addAction(tr('Odhlásit se…'), self.logout)

        # Group application-level preferences and maintenance.
        settings_menu = menu.addMenu(tr('Nastavení aplikace'))
        if not self.demo and startup_supported():
            startup = settings_menu.addAction(tr('Spouštět automaticky po přihlášení'))
            startup.setCheckable(True)
            try:
                startup.setChecked(startup_enabled())
            except (OSError, RuntimeError):
                startup.setEnabled(False)
                startup.setToolTip(
                    safe_tooltip(tr('Stav automatického spouštění nelze ověřit.'))
                )
            startup.triggered.connect(self.toggle_startup)
        if not self.demo:
            settings_menu.addAction(
                tr('Dokončit nastavení…' if setup_pending(self.settings) else 'Průvodce nastavením…'),
                lambda checked=False: self.first_run_guide(initial=False)
            )
        settings_menu.addAction(tr('Otevřít složku nastavení'), lambda: self.open_settings())

        # Keep diagnostic actions together.
        diagnostics = menu.addMenu(tr('Diagnostika'))
        log_action = diagnostics.addAction(tr('Zapisovat diagnostické výpisy'))
        log_action.setCheckable(True)
        log_action.setChecked(bool(self.settings.get('diagnostics_enabled', False)))
        log_action.triggered.connect(self.toggle_diagnostics)
        diagnostics.addAction(tr('Otevřít diagnostický protokol…'), self.open_log)
        diagnostics.addAction(tr("Otev\u0159\u00edt havarijn\u00ed protokol\u2026"), self.open_crash_log)
        diagnostics.addAction(tr("Vymazat protokoly\u2026"), self.clear_log_files)
        if not self.demo and sys.platform == 'win32':
            if Path(sys.executable).stem.lower() == 'datamaniewidgetdebug':
                diagnostics.addAction(tr('Přepnout do běžného režimu'), self.switch_to_normal)
            else:
                diagnostics.addAction(tr('Spustit diagnostickou konzoli'), self.switch_to_debug)
        if not self.demo:
            diagnostics.addSeparator()
            diagnostics.addAction(tr('Spustit test s viditelným prohlížečem'), self.refresh_visible)
        menu.addSeparator()
        menu.addAction(tr('Nápověda'), self.open_help)
        menu.addAction(tr('O aplikaci'), self.show_about)
        menu.addAction(tr('Ukončit'), self.close)
        menu.exec(self.mapToGlobal(QPoint(self.width() - 45, self.height() - 48)))

    def open_help(self):
        """Open the bundled offline guide in the system browser."""
        if self._closing:
            return

        from PySide6.QtCore import QUrl
        from PySide6.QtGui import QDesktopServices

        # Select only bundled language assets. Both packaging systems
        # preserve the help directory relative to this module.
        filename = 'en.html' if self.language == 'en' else 'cs.html'
        path = Path(__file__).resolve().parent / 'help' / filename
        try:
            opened = path.is_file() and QDesktopServices.openUrl(
                QUrl.fromLocalFile(str(path))
            )
        except (OSError, RuntimeError):
            opened = False

        if not opened:
            show_warning(
                self, tr('Nápověda'),
                tr('Nápovědu nelze otevřít.')
            )

    def show_about(self):
        """Display localized version and independent-project information."""
        box = QMessageBox(self)
        # Dialog messages are plain text only.
        box.setTextFormat(Qt.TextFormat.PlainText)
        apply_window_icon(box)
        box.setIcon(QMessageBox.Information)
        box.setWindowTitle(tr('O aplikaci'))
        box.setText(
                         APP_NAME + ' 1.3.0\n\n' +
                         tr('Autor') + ': Tomáš Vafek (serafin88)\n' +
                         tr('Licence') + ': MIT\n' +
                         tr('Projekt') + ': https://github.com/serafin88/datamanie-widget\n\n' +
                         tr('Qt, PySide6 a Shiboken6: LGPLv3. Licenční texty a informace o zdrojích jsou v instalační složce.') + '\n\n' +
                         tr('Neoficiální aplikace pro předplacenou Datamanii 100 GB.\nAplikace není vyvíjena ani podporována společností O₂.'))
        box.setStandardButtons(QMessageBox.Ok)
        localize_buttons(box)
        license_button = box.addButton(tr('Licence a zdrojové kódy'), QMessageBox.ActionRole)
        box.exec()
        if box.clickedButton() is license_button:
            self.open_license_directory()

    def open_license_directory(self):
        """Open distributed notices and source documentation, never account data."""
        path = Path(sys.executable if getattr(sys, "frozen", False) else __file__).resolve().parent
        # Native packages keep distributed notices in the system documentation directory.
        if sys.platform == "linux" and path == Path("/usr/lib/datamanie-widget"):
            path = Path("/usr/share/doc/datamanie-widget")
        try:
            if sys.platform == "win32":
                os.startfile(path)
            else:
                subprocess.Popen(["xdg-open", str(path)])
        except OSError:
            show_warning(self, tr('Licence'), tr('Složku s licencemi nelze otevřít.'))

    def change_language(self, code):
        """Rebuild presentation only; preserve session, worker and selected scale."""
        if self._closing:
            return
        if code not in ('cs', 'en') or code == self.language:
            return
        self.language = code
        set_language(code)
        self._translate_tray()
        self.settings['language'] = code
        self.persist_preferences()
        self.set_scale(self.scale, force=True)

    def toggle_startup(self, enabled):
        """Change platform autostart and report failures."""
        if self.demo:
            return
        try:
            set_startup(enabled)
        except (OSError, RuntimeError):
            show_warning(self, tr('Automatické spouštění'), tr('Nastavení automatického spouštění se nezdařilo.'))

    def set_interval(self, minutes):
        """Change and persist the automatic refresh interval."""
        if self._closing:
            return
        # Reject unsupported values even outside the menu callback.
        if type(minutes) is not int or minutes not in REFRESH_INTERVALS:
            return
        self.interval = minutes
        self.settings['refresh_minutes'] = minutes
        self.persist_preferences()
        if self._closing:
            return
        if self.configured and not self.blocked and not self.paused and not self.demo:
            self._restart_refresh_timer()
        self.update_values()

    # Session-reset operations are restricted to the real-account mode.
    def persist_preferences(self):
        'Persist ordinary preferences without overriding account identity or a reset barrier.'
        # Blocked sessions retain their barrier and permit only in-memory presentation changes.
        if self.blocked and not self.demo:
            return False
        saved, status = read_json_object(CONFIG)
        if not self.demo:
            allowed, reason = validate_session_write(self.settings, saved, status, credential_state(), account_artifacts_present())
            if not allowed:
                self.activate_session_block(reason, status)
                return False
        elif status not in ('ok', 'missing'):
            label, hint = session_block_message('config_invalid')
            show_warning(self, label, hint)
            return False
        try:
            write_json(CONFIG, self.settings)
            return True
        except (OSError, ValueError, TypeError):
            # A preference write failure alone does not invalidate the account.
            diagnostic(LogEvent.PREFERENCES_WRITE_FAILED)
            label, hint = session_block_message('config_write_failed')
            show_warning(self, label, hint)
            return False

    def begin_session_reset(self):
        'Block account access and persist the reset barrier before destructive cleanup.'
        if self.demo:
            return
        # Account reset requires exclusive ownership of session resources.
        if self._closing or self.fetcher is not None:
            raise RuntimeError('Session reset requires an idle widget')
        self._invalidate_fetch_generation()
        self._refresh_pending = False
        self.timer.stop()
        self._reset_refresh_backoff()
        self.blocked = True
        self.configured = False
        self.fetching = False
        self.values = {}
        self.settings.update(session_reset_pending=True, session_block_reason='reset_pending')
        self.update_values()
        try:
            write_json(CONFIG, self.settings)
        except (OSError, ValueError, TypeError):
            self.settings['session_block_reason'] = 'config_write_failed'
            self.update_values()
            raise
        CACHE.unlink(missing_ok=True)
        try:
            shutil.rmtree(ROOT / 'browser-profile')
        except FileNotFoundError:
            pass

    def finish_session_reset(self, expected_credentials):
        'Verify cleanup and commit the new session state before unblocking access.'
        if self.demo:
            return
        # Account reset requires exclusive ownership of session resources.
        if self._closing or self.fetcher is not None:
            raise RuntimeError('Session reset requires an idle widget')
        if not self.blocked or self.settings.get('session_reset_pending') is not True:
            raise RuntimeError('Session reset not started')
        if expected_credentials not in ('missing', 'present') or credential_state() != expected_credentials or account_artifacts_present():
            raise RuntimeError('Session cleanup incomplete')
        # Keep the active barrier intact until the replacement settings are committed.
        candidate = dict(self.settings, session_reset_pending=False, session_block_reason=str(), dashboard_ref='auto', phone=str())
        if expected_credentials == 'present':
            candidate['paused'] = False
        try:
            write_json(CONFIG, candidate)
        except (OSError, ValueError, TypeError):
            self.settings['session_block_reason'] = 'config_write_failed'
            self.update_values()
            raise
        self.settings = candidate
        self.paused = candidate['paused']
        self.configured = expected_credentials == 'present'
        self.blocked = False
        self.last_error = False
        self.error_label = str()
        self.update_values()

    def logout(self):
        """Remove account credentials and session data while retaining preferences."""
        if self._closing or self.demo:
            return
        if self.fetcher is not None:
            show_information(self, tr('Odhlášení'), tr('Počkejte na dokončení načítání.'))
            return
        if show_question(self, tr('Odhlášení'), tr('Odstranit přihlášení, relaci a uložená data?')) != QMessageBox.Yes:
            return
        if self._closing:
            return
        if self.fetcher is not None:
            return
        try:
            self.begin_session_reset()
            clear_credentials()
            self.finish_session_reset('missing')
        except Exception:
            diagnostic(LogEvent.LOGOUT_RESET_FAILED)
            show_warning(self, tr('Odhlášení'), tr('Odstranění se nezdařilo. Načítání je blokováno. Zkuste odhlášení znovu.'))

    def commit_account_selection(self, dashboard_ref, phone):
        'Commit a validated subscription selection after removing the previous cache.'
        if self._closing or self.demo or self.blocked:
            return False
        if self.fetcher is not None:
            return False
        # Prepare the new selection without mutating the active account state.
        # Validate the current account before deleting cache or changing selectors.
        saved, status = read_json_object(CONFIG)
        allowed, reason = validate_session_write(self.settings, saved, status, credential_state(), account_artifacts_present())
        if not allowed:
            self.activate_session_block(reason, status)
            return False
        candidate = dict(self.settings, dashboard_ref=dashboard_ref, phone=phone)
        validated = validate_settings(candidate, 'ok')
        if validated['session_reset_pending'] or validated['dashboard_ref'] != dashboard_ref or validated['phone'] != phone:
            return False
        try:
            # Remove stale account data before persisting a different selection.
            CACHE.unlink(missing_ok=True)
            write_json(CONFIG, candidate)
        except (OSError, ValueError, TypeError):
            diagnostic(LogEvent.SELECTION_COMMIT_FAILED)
            return False
        self.settings = candidate
        self.values = {}
        self.last_error = False
        self.error_label = str()
        self.updated.setToolTip(safe_tooltip(str()))
        self.update_values()
        if self._transient_failures:
            self._reset_refresh_backoff()
            self._restart_refresh_timer()
        return True

    def enable_autodetect(self):
        'Enable subscription discovery through a guarded selection transaction.'
        if self._closing or self.demo or self.blocked:
            return
        if self.fetcher is not None:
            return
        if not self.commit_account_selection('auto', self.settings['phone']):
            # Session blocking already reports its specific failure reason.
            if not self.blocked:
                label, hint = session_block_message('config_write_failed')
                show_warning(self, label, hint)
            return
        self.refresh()

    def edit_phone(self):
        """Edit the independent phone filter and rediscover the subscription."""
        if self._closing or self.demo or self.blocked:
            return
        if self.fetcher is not None:
            show_information(self, tr('Telefonní číslo'), tr('Probíhá načítání. Zkuste nastavení znovu po dokončení.'))
            return
        dialog = QDialog(self)
        apply_window_icon(dialog)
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
        if self._closing:
            return
        if self.fetcher is not None:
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
        if self.blocked:
            return
        if not self.commit_account_selection('auto', new_phone):
            # Session blocking already reports its specific failure reason.
            if not self.blocked:
                label, hint = session_block_message('config_write_failed')
                show_warning(self, label, hint)
            return
        diagnostic(LogEvent.PHONE_FILTER_CHANGED)
        self.refresh()

    def first_run_guide(self, *, initial=False):
        """Edit preferences only while the widget owns an idle session."""
        if (self.demo or self._closing or self.blocked or self._setup_active
                or self._credentials_edit_active or self._credentials_edit_pending):
            return
        if self.fetcher is not None:
            self._setup_pending = True
            return
        had_position = self.settings.get('x') is not None
        self._setup_active = True
        login = False
        try:
            result, login, _ = edit_setup(self, self.settings, 'menu')
            if result is not None and not self._closing:
                self.settings = result
                self.language = result['language']
                self.theme = result['theme']
                old_interval = self.interval
                self.interval = result['refresh_minutes']
                set_language(self.language)
                self._translate_tray()
                self.set_scale(result['widget_scale'], force=True)
                if result['x'] is not None:
                    self.move(result['x'], result['y'])
                elif had_position:
                    self.move(self.screen().availableGeometry().topLeft())
                self.keep_on_screen()
                self._restore_tray_visibility()
                if self.interval != old_interval:
                    self._restart_refresh_timer()
        finally:
            self._setup_active = False
        if login:
            self.offer_login()
        if self._setup_refresh:
            self._setup_refresh = False
            if self.configured and not self.blocked and self.fetcher is None:
                self.refresh()

    def offer_login(self):
        """Offer a separate, optional credential step after preference setup."""
        if self.demo or self._closing or self.blocked or self.configured:
            return
        box = QMessageBox(self)
        box.setTextFormat(Qt.TextFormat.PlainText)
        apply_window_icon(box)
        box.setWindowTitle(APP_NAME)
        box.setText(tr('Nastavit přihlašovací údaje nyní?'))
        box.setStandardButtons(QMessageBox.Yes | QMessageBox.No)
        box.button(QMessageBox.Yes).setText(tr('Nastavit přihlášení'))
        box.button(QMessageBox.No).setText(tr('Později'))
        box.setDefaultButton(QMessageBox.No)
        if box.exec() == QMessageBox.Yes:
            self.edit_credentials()

    def edit_credentials(self):
        """Edit credentials using the guarded session-reset workflow."""
        if self._closing or self.demo:
            return
        if getattr(self, '_setup_active', False) is True:
            return
        if self._credentials_edit_active or self._credentials_edit_pending:
            return
        # Request cooperative interruption without releasing ownership.
        # Only fetch_finished may release the worker and resume the edit.
        if self.fetcher is not None:
            self._credentials_edit_pending = True
            if self.fetcher.isRunning():
                self.fetcher.requestInterruption()
            return
        # Keep refresh authorization closed throughout the modal dialog,
        # including nested warning dialogs and their event loops.
        self._credentials_edit_active = True
        try:
            changed = self._edit_credentials_dialog()
        finally:
            self._credentials_edit_active = False
        # Release the modal guard before authorizing the replacement refresh.
        # Cancellation must not trigger a credential-change refresh.
        if changed and not self._closing:
            self._restart_refresh_timer()
            diagnostic(LogEvent.CREDENTIALS_CHANGED)
            self.refresh(explicit=True)
        return bool(changed)

    def _edit_credentials_dialog(self):
        """Run the existing credential reset with exclusive refresh access."""
        # Capture the generation to reject a stale dialog after a
        # session barrier or shutdown invalidates the current state.
        generation = self._fetch_generation
        previous = get_credentials()
        dialog = QDialog(self)
        apply_window_icon(dialog)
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
        # Validate before accepting so invalid input does not close
        # the dialog or discard the values already entered.
        def validate_and_accept():
            if self._closing or generation != self._fetch_generation:
                dialog.reject()
                return
            if not email_input.text().strip() or not password_input.text():
                show_warning(dialog, tr('Přihlášení'), tr('Vyplňte e-mail i heslo.'))
                return
            dialog.accept()

        buttons.accepted.connect(validate_and_accept)
        buttons.rejected.connect(dialog.reject)
        if dialog.exec() != QDialog.Accepted:
            return False
        # Recheck authorization after returning from the modal event loop.
        if self._closing or generation != self._fetch_generation:
            return False
        if self.fetcher is not None:
            show_information(self, tr('Nastavení'), tr('Probíhá načítání. Zkuste znovu po dokončení.'))
            return
        # Retain defensive validation for acceptance paths that might
        # not pass through the Save button callback.
        email = email_input.text().strip()
        secret = password_input.text()
        if not email or not secret:
            show_warning(self, tr('Přihlášení'), tr('Vyplňte e-mail i heslo.'))
            return
        try:
            self.begin_session_reset()
            save_credentials(email, secret)
            self.finish_session_reset('present')
        except Exception:
            diagnostic(LogEvent.CREDENTIALS_RESET_FAILED)
            show_critical(self, tr('Přihlášení'), tr('Změna se nezdařila. Načítání je blokováno. Zkuste nastavení nebo odhlášení znovu.'))
            return
        return True

    def refresh_visible(self):
        """Request a refresh with a visible browser for troubleshooting."""
        if self._closing or self.demo:
            return
        if self.fetcher is not None:
            return
        previous_show_browser = self.show_browser
        self.show_browser = True
        try:
            self.refresh(explicit=True)
        finally:
            self.show_browser = previous_show_browser

    def open_settings(self):
        """Open the platform configuration directory."""
        ROOT.mkdir(parents=True, exist_ok=True)
        if not CONFIG.exists():
            self.persist_preferences()
        import subprocess
        if sys.platform == 'win32':
            import os
            os.startfile(ROOT)
        else:
            subprocess.Popen(['xdg-open', str(ROOT)])

    def closeEvent(self, event):
        'Stop refresh activity and defer application exit until the owned worker is released.'
        if not self._closing:
            self._closing = True
            # Remove the tray entry while the existing shutdown path runs.
            tray = getattr(self, '_tray', None)
            if tray is not None:
                tray.hide()
            self._invalidate_fetch_generation()
            self._refresh_pending = False
            # Shutdown must not reopen a pending credential dialog.
            self._credentials_edit_pending = False
            self.timer.stop()
            self.age_timer.stop()
            self._dpi_timer.stop()
            self._dpi_rebuild_timer.stop()
            if self.fetcher is not None and self.fetcher.isRunning():
                self.fetcher.requestInterruption()
        # Keep the widget alive until the queued completion releases its worker.
        if self.fetcher is not None:
            self.hide()
            event.ignore()
            return
        # Qt.Tool windows require explicit application shutdown.
        event.accept()
        QApplication.instance().quit()


def startup_command(legacy=False) -> str:
    """Return the exact quoted normal-executable Run command, including --autostart unless legacy."""
    if getattr(sys, 'frozen', False):
        target = Path(sys.executable).resolve()
        if target.stem.lower() == 'datamaniewidgetdebug':
            target = target.parent / 'DatamanieWidget.exe'
    else:
        target = Path(__file__).resolve().parent / 'dist' / 'DatamanieWidget' / 'DatamanieWidget.exe'
    if not target.is_file() or target.stem.lower() != 'datamaniewidget':
        raise RuntimeError('Normal widget executable unavailable')
    return '"' + str(target) + '"' + ('' if legacy else ' --autostart')


def startup_supported():
    """Report whether a startup backend is available."""
    if sys.platform == 'win32':
        return True

    if sys.platform == 'linux':
        # Flatpak startup requires a separate portal backend.
        return not Path('/.flatpak-info').exists()

    return False


def startup_enabled():
    """Query the startup backend for the active platform."""
    if sys.platform == 'win32':
        return windows_startup_enabled()

    if sys.platform == 'linux' and startup_supported():
        from startup_linux import linux_startup_enabled
        return linux_startup_enabled()

    raise RuntimeError("Automatic startup is unavailable")


def set_startup(enabled):
    """Change startup registration using the active platform backend."""
    if sys.platform == 'win32':
        return set_windows_startup(enabled)

    if sys.platform == 'linux' and startup_supported():
        from startup_linux import set_linux_startup
        return set_linux_startup(enabled)

    raise RuntimeError("Automatic startup is unavailable")


def windows_startup_enabled():
    """Read the existing per-user Run entry rather than a cached preference."""
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r'Software\Microsoft\Windows\CurrentVersion\Run') as key:
            value, _ = winreg.QueryValueEx(key, 'DatamanieWidget')
            return value in (startup_command(), startup_command(legacy=True))
    except (FileNotFoundError, RuntimeError):
        return False


def set_windows_startup(enabled: bool, *, previous=None, legacy=False) -> None:
    """Update the current Windows user's Run entry."""
    if sys.platform != 'win32':
        raise RuntimeError('Automatický start je v této verzi připraven pro Windows.')
    import winreg
    key_path = r'Software\Microsoft\Windows\CurrentVersion\Run'
    original = windows_registration()
    if previous is not None and original != previous:
        raise setup_commit.Conflict()
    if not enabled and not original:
        return
    command = startup_command(legacy=legacy) if enabled else None
    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_SET_VALUE) as key:
        if windows_registration() != original:
            raise setup_commit.Conflict()
        if enabled:
            winreg.SetValueEx(key, 'DatamanieWidget', 0, winreg.REG_SZ, command)
            print('Autostart enabled for the current Windows user.')
        else:
            try:
                winreg.DeleteValue(key, 'DatamanieWidget')
            except FileNotFoundError:
                pass
            print('Autostart disabled.')

def acquire_single_instance(demo=False):
    """Return a release callback, or None if the instance scope is busy.

    Windows uses separate session-local mutex names for demo and live mode.
    Linux live instances hold runtime and legacy profile locks.
    Linux demo instances hold a separate runtime lock and a temporary profile lock.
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

        # Keep demo and real-account instances independent without weakening
        # the single-instance protection within either mode.
        handle = create_mutex(None, False, 'Local\\DatamanieWidget_SingleInstance_v1' + ("_Demo" if demo else ""))
        if not handle:
            raise OSError(ctypes.get_last_error(), 'Nelze vytvořit zámek aplikace')
        if ctypes.get_last_error() == 183:  # ERROR_ALREADY_EXISTS
            close_handle(handle)
            return None
        return lambda: close_handle(handle)

    if sys.platform == 'linux':
        from instance_linux import acquire_linux_instance

        return acquire_linux_instance(ROOT, demo=demo)

    raise RuntimeError("Unsupported instance lock platform")


def _report_uncaught(exc_type, exc, tb):
    """Record a sanitized uncaught error without traceback contents."""
    # Never log exception text, paths, source lines or traceback contents.
    write_event(ROOT, LogEvent.CRASH, console=os.environ.get("DATAMANIE_CONSOLE") == "1", category=safe_error_detail(exc))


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


def _report_linux_uninstall_credential_failure(stage):
    """Emit a fixed credential cleanup diagnostic without sensitive data."""
    messages = {
        "deletion": "Credential deletion failed.",
        "verification": "Credential absence could not be confirmed.",
    }
    message = messages.get(stage)
    if message is None:
        return
    try:
        print(
            "Datamanie Widget uninstall: " + message,
            file=sys.stderr,
            flush=True,
        )
    except Exception:
        # Reporting must not change the cleanup failure result.
        pass


def uninstall_cleanup(keep_preferences=False):
    'Remove account data while retaining the reset barrier until cleanup succeeds.'
    if sys.platform not in ('win32', 'linux'):
        return 1
    if sys.platform == 'linux':
        if not startup_supported():
            return 1
        if os.getuid() == 0 or os.geteuid() != os.getuid():
            return 1
    try:
        release = acquire_single_instance()
    except (OSError, RuntimeError):
        return 1
    if release is None:
        return 2
    try:
        saved = validate_settings(*read_json_object(CONFIG), initial_language())
        # Preserve only explicitly allowed general preferences, never
        # account-specific configuration or session state.
        preferences = {k: saved[k] for k in ('language', 'theme', 'widget_scale', 'refresh_minutes', 'hide_widget')}
        if saved['x'] is not None and saved['y'] is not None:
            preferences.update(x=saved['x'], y=saved['y'])
        registration = setup_registration()
        # Preserve a previously captured recommendation on cleanup retry.
        if registration is not None:
            retained = saved.get('retained_autostart', bool(registration))
            if registration:
                retained = True
            preferences['retained_autostart'] = retained
            saved['retained_autostart'] = retained
        # Persist the barrier before modifying credentials or account artifacts.
        saved.update(session_reset_pending=True, session_block_reason='reset_pending')
        write_json(CONFIG, saved)
        if registration is None:
            return 1
        if registration:
            change_registration(registration, False)
        if setup_registration() != ():
            return 1
        try:
            clear_credentials()
        except Exception:
            if sys.platform == 'linux':
                _report_linux_uninstall_credential_failure("deletion")
            return 1
        # A successful deletion call alone is insufficient. Require
        # confirmed absence of both stored credential entries.
        if credential_state() != 'missing':
            if sys.platform == 'linux':
                _report_linux_uninstall_credential_failure("verification")
            return 1
        # Keep settings.json intact while removing every other directory entry.
        for entry in ROOT.iterdir():
            if sys.platform == 'linux' and entry == ROOT / 'instance.lock':
                continue
            if entry == CONFIG:
                continue
            if entry.is_symlink() or entry.is_junction() or not entry.is_dir():
                entry.unlink() if not entry.is_junction() else entry.rmdir()
            else:
                shutil.rmtree(entry)
        # Verify the remaining profile inventory before clearing the
        # reset barrier. A deletion routine returning successfully
        # does not by itself establish that all artifacts are gone.
        allowed = {CONFIG}
        if sys.platform == 'linux':
            allowed.add(ROOT / 'instance.lock')
        if account_artifacts_present() or any(entry not in allowed for entry in ROOT.iterdir()):
            return 1
        if sys.platform == 'linux':
            # Retain legacy exclusion until sensitive cleanup is complete.
            # The external runtime lock remains held until final release.
            # Historical versions using only the legacy lock are no
            # longer excluded after unlinking it. Current live versions
            # remain excluded by the external runtime lock.
            (ROOT / 'instance.lock').unlink()
        # Only a fully cleaned account may lose its persistent reset barrier.
        if keep_preferences:
            write_json(CONFIG, preferences)
        else:
            CONFIG.unlink()
            ROOT.rmdir()
        return 0
    except Exception:
        return 1
    finally:
        release()

def main():
    """Handle command-line options and start the single-instance GUI."""
    global ROOT, CONFIG, CACHE
    sys.excepthook = _report_uncaught
    # Require exact option names. In particular, --uninstall must
    # never abbreviate the internal --uninstall-cleanup action.
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument('--demo', action='store_true', help='Show sample data, no network')
    parser.add_argument('--visible-browser', action='store_true', help='Show browser for debugging login')
    parser.add_argument('--install-startup', action='store_true', help='Start automatically at login')
    parser.add_argument('--remove-startup', action='store_true', help='Disable automatic startup at login')
    parser.add_argument('--handoff-from', type=int, metavar='PID', help=argparse.SUPPRESS)
    parser.add_argument('--uninstall-cleanup', action='store_true', help=argparse.SUPPRESS)
    parser.add_argument('--keep-preferences', action='store_true', help=argparse.SUPPRESS)
    if sys.platform == 'linux':
        parser.add_argument('--uninstall', action='store_true', help='Uninstall the native Linux package')
    parser.add_argument('--autostart', action='store_true', help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.autostart and (
        args.demo or args.visible_browser or args.install_startup
        or args.remove_startup or args.uninstall_cleanup
        or args.keep_preferences or args.handoff_from is not None
        or getattr(args, 'uninstall', False)
    ):
        parser.error('--autostart cannot be combined with other actions')
    # Reject incompatible actions before any account, registry or handoff side effect.
    if args.demo and (args.visible_browser or args.install_startup or args.remove_startup or args.uninstall_cleanup or args.keep_preferences or args.handoff_from is not None):
        parser.error("--demo cannot be combined with account, startup or handoff actions")
    # Native package removal is a standalone user action.
    if getattr(args, 'uninstall', False):
        if (args.demo or args.visible_browser or args.install_startup or args.remove_startup
                or args.uninstall_cleanup or args.keep_preferences or args.handoff_from is not None):
            parser.error('--uninstall cannot be combined with other actions')
        if os.getuid() == 0 or os.geteuid() != os.getuid():
            return 1
        from uninstall_linux import run_uninstall
        # Resolve the dialog language before cleanup can remove or
        # replace the saved configuration.
        language = validate_settings(*read_json_object(CONFIG), initial_language())['language']
        return run_uninstall(uninstall_cleanup, language)
    if args.uninstall_cleanup:
        return uninstall_cleanup(args.keep_preferences)
    if args.handoff_from is not None:
        if not await_previous_instance(args.handoff_from):
            return 1
    if Path(sys.executable).stem.lower() == 'datamaniewidgetdebug':
        os.environ.setdefault('DATAMANIE_CONSOLE', '1')
        os.environ.setdefault('DATAMANIE_DEBUG', '1')
    # Startup registration uses the same platform backend as the GUI.
    if args.install_startup:
        set_startup(True)
        return 0
    if args.remove_startup:
        set_startup(False)
        return 0
    # Demo preferences, cache and diagnostics must never use the real account directory.
    # Scope the temporary paths to the complete GUI lifetime and restore them on exit.
    if args.demo:
        import tempfile
        with tempfile.TemporaryDirectory(prefix="datamanie-demo-") as directory:
            previous_paths = ROOT, CONFIG, CACHE
            ROOT = Path(directory)
            CONFIG = ROOT / "settings.json"
            CACHE = ROOT / "last_data.json"
            try:
                return run_gui(args)
            except Exception:
                _report_uncaught(*sys.exc_info())
                return 1
            finally:
                ROOT, CONFIG, CACHE = previous_paths
    return run_gui(args)


def _report_linux_instance_failure():
    """Report a startup lock failure without accessing the account profile."""
    # The profile may have failed ownership or permission validation.
    # Do not read its settings or write diagnostic files into it.
    message = (
        "Datamanie Widget nelze spustit. "
        "Zkontrolujte oprávnění profilového adresáře "
        "a dostupnost adresáře XDG_RUNTIME_DIR."
        "\n\n"
        "Datamanie Widget could not start. "
        "Check profile directory permissions "
        "and XDG_RUNTIME_DIR availability."
    )

    # Emit only a fixed diagnostic, never exception contents.
    try:
        print(
            "Datamanie Widget: instance lock initialization failed.",
            file=sys.stderr,
            flush=True,
        )
    except Exception:
        pass

    # Do not initialize a graphical application under an unsafe UID.
    if os.getuid() == 0 or os.geteuid() != os.getuid():
        return

    # A missing graphical session must retain the console diagnostic.
    if not (
        os.environ.get("DISPLAY")
        or os.environ.get("WAYLAND_DISPLAY")
    ):
        return

    try:
        qt = QApplication.instance()
        if qt is None:
            qt = QApplication([])

        apply_window_icon(qt)
        QMessageBox.warning(None, APP_NAME, message)
    except Exception:
        # Never route a reporting failure into profile-based logging.
        pass


def _notify_existing_instance(demo=False):
    """Report a duplicate manual launch without starting another widget."""
    if sys.platform == 'linux':
        if os.getuid() == 0 or os.geteuid() != os.getuid():
            return
        if not (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")):
            return

    try:
        # The runtime lock can be busy before profile validation. Never
        # consult the account directory, even for the language preference.
        set_language('cs' if QLocale.system().name().split('_')[0] == 'cs' else 'en')
        qt = QApplication.instance()
        if qt is None:
            qt = QApplication([])
        show_information(
            None,
            APP_NAME,
            tr("Aplikace je již spuštěna.\nNajdete ji v oznamovací oblasti hlavního panelu."),
        )
    except Exception:
        # Notification failure must not start another instance or
        # trigger account-profile logging.
        pass


def run_gui(args):
    """Run the GUI using the selected configuration and instance scope."""
    try:
        release_instance = acquire_single_instance(args.demo)
    except (OSError, RuntimeError, KeyError):
        if sys.platform != 'linux':
            raise
        _report_linux_instance_failure()
        return 1

    if release_instance is None:
        if args.handoff_from is not None:
            print('Diagnostics: mutex is still held by another widget.', flush=True)
            return 2
        # Already running: leave the existing widget untouched.
        if not args.autostart:
            _notify_existing_instance(args.demo)
        return 0
    tracker = None
    try:
        app = QApplication(sys.argv)
        app.setApplicationName(APP_NAME)
        apply_window_icon(app)
        # Qt.Tool windows plus closing settings dialogs can otherwise quit the process.
        app.setQuitOnLastWindowClosed(False)
        stop, login, cancelled = startup_setup(args)
        if stop:
            return 0
        # Only a successfully locked live GUI may migrate a per-user entry.
        if not cancelled and sys.platform == 'linux' and not args.demo and startup_supported():
            try:
                from startup_linux import migrate_linux_startup
                migrate_linux_startup()
            except (OSError, RuntimeError, ValueError):
                try:
                    print("Datamanie Widget: autostart migration skipped.", file=sys.stderr)
                except (OSError, ValueError):
                    pass
        widget = Widget(args.demo, args.visible_browser)
        # Native foreground tracking is optional and Windows-only.
        # Keep ownership within the GUI event-loop lifetime.
        if (
            sys.platform == 'win32'
            and QApplication.platformName() == 'windows'
            and widget._tray is not None
        ):
            from tray_windows import create_tracker
            tracker = create_tracker(int(widget.winId()))
            widget._windows_tray_tracker = tracker

        widget._restore_tray_visibility()
        if not args.demo and widget.blocked:
            QTimer.singleShot(0, widget.show_session_block_warning)
        if login:
            QTimer.singleShot(0, widget.offer_login)
        return app.exec()
    finally:
        try:
            # Remove the hook on its owner thread before releasing
            # the single-instance scope, including exceptional exits.
            if tracker is not None:
                tracker.close()
        finally:
            release_instance()

if __name__ == '__main__':
    raise SystemExit(main())
