"""Isolated tests for the production notification-area integration."""

import ast
import sys
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, call


APP_NAME = "Datamanie Widget"


def load_tray_methods(namespace):
    """Load actual production methods without starting Qt or the widget."""
    path = Path(__file__).with_name("app.py")
    tree = ast.parse(path.read_text(encoding="utf-8-sig"))
    names = {
        "_init_tray",
        "_tray_activated",
        "_show_from_tray",
        "_hide_to_tray",
        "_minimize_to_tray",
        "_set_tray_hidden",
        "_restore_tray_visibility",
        "_update_tray",
        "_translate_tray",
        "closeEvent",
    }

    methods = [
        node for node in ast.walk(tree)
        if isinstance(node, ast.FunctionDef)
        and node.name in names
    ]

    if len(methods) != len(names):
        raise RuntimeError("Unexpected production method inventory")

    module = ast.Module(body=methods, type_ignores=[])
    exec(compile(module, str(path), "exec"), namespace)

    return {name: namespace[name] for name in names}


class TrayTests(unittest.TestCase):
    def setUp(self):
        self.tray = Mock()
        self.tray.isVisible.return_value = True
        self.tray.toolTip.return_value = ""

        self.tray_type = Mock(return_value=self.tray)
        self.tray_type.isSystemTrayAvailable.return_value = True
        self.tray_type.ActivationReason.Trigger = 1

        self.application = Mock()
        self.application.activeModalWidget.return_value = None

        self.icon = Mock()
        self.icon.isNull.return_value = False
        self.icon_type = Mock(return_value=self.icon)
        self.hide_action = Mock()
        self.exit_action = Mock()
        self.menu = Mock()
        self.menu.addAction.side_effect = [
            self.hide_action, self.exit_action
        ]
        self.menu_type = Mock(return_value=self.menu)

        self.methods = load_tray_methods({
            "__file__": str(Path(__file__).with_name("app.py")),
            "Path": Path,
            "sys": SimpleNamespace(platform="win32"),
            "APP_NAME": APP_NAME,
            "QSystemTrayIcon": self.tray_type,
            "QApplication": self.application,
            "QIcon": self.icon_type,
            "QMenu": self.menu_type,
            "tr": lambda text: text,
            "number": lambda value: str(value),
            "classify_error": lambda kind: ("Verification required", ""),
        })

        self.widget = SimpleNamespace(
            _tray=self.tray,
            _tray_hidden=False,
            _tray_minimized=False,
            _auth_protection_hold=None,
            settings={"hide_widget": False},
            persist_preferences=Mock(),
            isVisible=Mock(return_value=True),
            isActiveWindow=Mock(return_value=False),
            show=Mock(),
            _closing=False,
            _tray_hide_action=self.hide_action,
            _tray_exit_action=self.exit_action,
            showNormal=Mock(),
            raise_=Mock(),
            activateWindow=Mock(),
            hide=Mock(),
            close=Mock(),
            values={"remaining_gb": 50},
            demo=False,
            configured=True,
            blocked=False,
            last_error=None,
            is_data_stale=Mock(return_value=False),
            _invalidate_fetch_generation=Mock(),
            _refresh_pending=True,
            _credentials_edit_pending=False,
            _credentials_edit_active=False,
            timer=Mock(),
            age_timer=Mock(),
            _dpi_timer=Mock(),
            _dpi_rebuild_timer=Mock(),
            fetcher=None,
        )

        # Bind production methods to an isolated widget state.
        for name, method in self.methods.items():
            setattr(
                self.widget,
                name,
                method.__get__(self.widget, type(self.widget)),
            )

    def test_initialization_without_system_tray(self):
        self.tray_type.isSystemTrayAvailable.return_value = False
        self.widget._init_tray()
        self.assertIsNone(self.widget._tray)
        self.assertFalse(self.widget._tray_hidden)
        self.icon_type.assert_not_called()
        self.tray_type.assert_not_called()

    def test_initialization_with_invalid_icon(self):
        self.icon.isNull.return_value = True
        self.widget._init_tray()
        self.assertIsNone(self.widget._tray)
        self.tray_type.assert_not_called()

    def test_successful_initialization(self):
        self.widget._init_tray()
        self.assertIs(self.widget._tray, self.tray)
        self.assertFalse(self.widget._tray_hidden)
        self.assertEqual(
            Path(self.icon_type.call_args.args[0]).name,
            "DatamanieWidget.ico",
        )
        self.assertEqual(self.menu.addAction.call_args_list, [
            call("Skr\u00fdt widget"),
            call("Ukon\u010dit", self.widget.close),
        ])
        self.hide_action.setCheckable.assert_called_once_with(True)
        self.hide_action.setChecked.assert_called_once_with(False)
        self.hide_action.triggered.connect.assert_called_once_with(
            self.widget._set_tray_hidden
        )
        self.menu.addSeparator.assert_called_once_with()
        self.tray.setContextMenu.assert_called_once_with(self.menu)
        self.tray.activated.connect.assert_called_once_with(
            self.widget._tray_activated
        )
        self.tray.setToolTip.assert_called_once_with(APP_NAME)
        self.tray.show.assert_called_once_with()

    def test_windows_tracker_active_minimizes_widget(self):
        tracker = Mock()
        tracker.is_active.return_value = True
        self.widget._windows_tray_tracker = tracker
        self.widget.isActiveWindow.return_value = False

        self.widget._tray_activated(1)

        self.assertTrue(self.widget._tray_minimized)
        self.widget.hide.assert_called_once_with()
        tracker.reset.assert_called_once_with()
        self.widget.persist_preferences.assert_not_called()

    def test_windows_tracker_inactive_raises_widget(self):
        tracker = Mock()
        tracker.is_active.return_value = False
        self.widget._windows_tray_tracker = tracker
        self.widget.isActiveWindow.return_value = True

        self.widget._tray_activated(1)

        self.widget.hide.assert_not_called()
        self.widget.showNormal.assert_called_once_with()
        self.widget.activateWindow.assert_called_once_with()

    def test_windows_tracker_failure_uses_qt_fallback(self):
        tracker = Mock()
        tracker.is_active.return_value = None
        self.widget._windows_tray_tracker = tracker
        self.widget.isActiveWindow.return_value = True

        self.widget._tray_activated(1)

        self.assertTrue(self.widget._tray_minimized)
        self.widget.persist_preferences.assert_not_called()

    def test_primary_click_restores_widget(self):
        self.widget._tray_minimized = True
        self.widget.isVisible.return_value = False
        self.widget._tray_activated(1)
        self.assertFalse(self.widget._tray_minimized)
        self.assertFalse(self.widget._tray_hidden)
        self.widget.showNormal.assert_called_once_with()
        self.widget.raise_.assert_called_once_with()
        self.widget.activateWindow.assert_called_once_with()
        self.widget.persist_preferences.assert_not_called()

    def test_other_activation_reasons_do_not_restore(self):
        for reason in (0, 2, 3, 4):
            self.widget._tray_activated(reason)
        self.widget.showNormal.assert_not_called()

    def test_repeated_click_toggles_temporary_visibility(self):
        self.widget.isActiveWindow.return_value = True
        self.widget._tray_activated(1)
        self.assertTrue(self.widget._tray_minimized)
        self.assertFalse(self.widget._tray_hidden)
        self.widget.hide.assert_called_once_with()

        self.widget.isVisible.return_value = False
        self.widget._tray_activated(1)
        self.assertFalse(self.widget._tray_minimized)
        self.widget.showNormal.assert_called_once_with()
        self.assertFalse(self.widget.settings["hide_widget"])
        self.widget.persist_preferences.assert_not_called()

    def test_restore_ignored_during_shutdown(self):
        self.widget._closing = True
        self.widget._tray_hidden = True
        self.widget._show_from_tray()
        self.assertTrue(self.widget._tray_hidden)
        self.widget.showNormal.assert_not_called()

    def test_hide_preserves_background_activity(self):
        self.widget.fetcher = Mock()
        self.widget._hide_to_tray()
        self.assertTrue(self.widget._tray_hidden)
        self.widget.hide.assert_called_once_with()
        self.widget.timer.stop.assert_not_called()
        self.widget.age_timer.stop.assert_not_called()
        self.widget.fetcher.requestInterruption.assert_not_called()
        self.widget._invalidate_fetch_generation.assert_not_called()
        self.assertTrue(self.widget._refresh_pending)

    def test_hide_ignored_during_shutdown(self):
        self.widget._closing = True
        self.widget._hide_to_tray()
        self.assertFalse(self.widget._tray_hidden)
        self.widget.hide.assert_not_called()

    def test_hide_ignored_while_modal_dialog_is_open(self):
        self.application.activeModalWidget.return_value = Mock()
        self.widget._hide_to_tray()
        self.assertFalse(self.widget._tray_hidden)
        self.widget.hide.assert_not_called()

    def test_hide_ignored_without_tray(self):
        self.widget._tray = None
        self.widget._hide_to_tray()
        self.assertFalse(self.widget._tray_hidden)
        self.widget.hide.assert_not_called()

    def test_hide_ignored_with_invisible_tray(self):
        self.tray.isVisible.return_value = False
        self.widget._hide_to_tray()
        self.assertFalse(self.widget._tray_hidden)
        self.widget.hide.assert_not_called()

    def test_hide_ignored_when_system_tray_unavailable(self):
        self.tray_type.isSystemTrayAvailable.return_value = False
        self.widget._hide_to_tray()
        self.assertFalse(self.widget._tray_hidden)
        self.widget.hide.assert_not_called()

    def test_hidden_widget_recovers_after_tray_loss(self):
        self.widget._tray_hidden = True
        self.tray_type.isSystemTrayAvailable.return_value = False
        self.widget._update_tray()
        self.assertFalse(self.widget._tray_hidden)
        self.widget.showNormal.assert_called_once_with()

    def test_tooltip_contains_remaining_data(self):
        self.widget._update_tray()
        self.tray.setToolTip.assert_called_once_with(
            APP_NAME + "\nZb\u00fdvaj\u00edc\u00ed data: 50.0 GB"
        )

    def test_zero_remaining_data_is_displayed(self):
        self.widget.values["remaining_gb"] = 0
        self.widget._update_tray()
        self.tray.setToolTip.assert_called_once_with(
            APP_NAME + "\nZb\u00fdvaj\u00edc\u00ed data: 0.0 GB"
        )

    def test_unknown_remaining_data_is_not_displayed(self):
        self.widget.values["remaining_gb"] = None
        self.widget._update_tray()
        self.tray.setToolTip.assert_called_once_with(APP_NAME)

    def test_missing_values_are_not_displayed(self):
        self.widget.values = None
        self.widget._update_tray()
        self.tray.setToolTip.assert_called_once_with(APP_NAME)

    def test_blocked_session_does_not_expose_cached_values(self):
        self.widget.blocked = True
        self.widget._update_tray()
        self.tray.setToolTip.assert_called_once_with(APP_NAME)

    def test_unconfigured_session_does_not_expose_cached_values(self):
        self.widget.configured = False
        self.widget._update_tray()
        self.tray.setToolTip.assert_called_once_with(APP_NAME)

    def test_stale_data_warning(self):
        self.widget.is_data_stale.return_value = True
        self.widget._update_tray()
        self.tray.setToolTip.assert_called_once_with(
            APP_NAME + "\nZb\u00fdvaj\u00edc\u00ed data: 50.0 GB"
            "\nNeaktu\u00e1ln\u00ed data"
        )

    def test_error_marks_remaining_data_as_stale(self):
        self.widget.last_error = "synthetic-error"
        self.widget._update_tray()
        self.assertTrue(
            self.tray.setToolTip.call_args.args[0].endswith(
                "\nNeaktu\u00e1ln\u00ed data"
            )
        )

    def test_demo_values_do_not_show_stale_warning(self):
        self.widget.demo = True
        self.widget.configured = False
        self.widget.is_data_stale.return_value = True
        self.widget._update_tray()
        self.tray.setToolTip.assert_called_once_with(
            APP_NAME + "\nZb\u00fdvaj\u00edc\u00ed data: 50.0 GB"
        )

    def test_unchanged_tooltip_is_not_rewritten(self):
        self.tray.toolTip.return_value = (
            APP_NAME + "\nZb\u00fdvaj\u00edc\u00ed data: 50.0 GB"
        )
        self.widget._update_tray()
        self.tray.setToolTip.assert_not_called()

    def test_tooltip_not_updated_during_shutdown(self):
        self.widget._closing = True
        self.widget._update_tray()
        self.tray.setToolTip.assert_not_called()

    def test_update_without_tray_is_safe(self):
        self.widget._tray = None
        self.widget._update_tray()
        self.tray.setToolTip.assert_not_called()

    def test_translation_reuses_existing_tray(self):
        # Replace only the translation dependency of the loaded methods.
        self.methods["_translate_tray"].__globals__["tr"] = (
            lambda text: "EN:" + text
        )
        self.widget._translate_tray()
        self.widget._tray_hide_action.setText.assert_called_once_with(
            "EN:Skr\u00fdt widget"
        )
        self.widget._tray_exit_action.setText.assert_called_once_with(
            "EN:Ukon\u010dit"
        )
        self.assertTrue(
            self.tray.setToolTip.call_args.args[0].startswith(
                APP_NAME + "\nEN:"
            )
        )
        self.tray_type.assert_not_called()

    def test_translation_without_tray_is_safe(self):
        self.widget._tray = None
        self.widget._translate_tray()
        self.widget._tray_hide_action.setText.assert_not_called()

    def test_idle_shutdown_removes_tray_and_quits(self):
        event = Mock()
        self.widget.closeEvent(event)
        self.assertTrue(self.widget._closing)
        self.assertFalse(self.widget._refresh_pending)
        self.tray.hide.assert_called_once_with()
        self.widget._invalidate_fetch_generation.assert_called_once_with()

        for timer in (
            self.widget.timer,
            self.widget.age_timer,
            self.widget._dpi_timer,
            self.widget._dpi_rebuild_timer,
        ):
            timer.stop.assert_called_once_with()

        event.accept.assert_called_once_with()
        event.ignore.assert_not_called()
        self.application.instance.return_value.quit.assert_called_once_with()

    def test_active_worker_shutdown_defers_application_exit(self):
        worker = Mock()
        worker.isRunning.return_value = True
        self.widget.fetcher = worker
        event = Mock()

        self.widget.closeEvent(event)
        self.tray.hide.assert_called_once_with()
        worker.requestInterruption.assert_called_once_with()
        self.widget.hide.assert_called_once_with()
        event.ignore.assert_called_once_with()
        event.accept.assert_not_called()
        self.application.instance.return_value.quit.assert_not_called()

        # The existing lifecycle may finish shutdown after worker release.
        self.widget.fetcher = None
        final_event = Mock()
        self.widget.closeEvent(final_event)
        final_event.accept.assert_called_once_with()
        self.application.instance.return_value.quit.assert_called_once_with()
        self.tray.hide.assert_called_once_with()
        worker.requestInterruption.assert_called_once_with()

    def test_shutdown_without_tray_is_safe(self):
        self.widget._tray = None
        event = Mock()
        self.widget.closeEvent(event)
        event.accept.assert_called_once_with()
        self.application.instance.return_value.quit.assert_called_once_with()



    def test_primary_click_preserves_persistent_hide(self):
        self.widget._tray_hidden = True
        self.widget.settings["hide_widget"] = True
        self.widget._tray_activated(1)
        self.assertTrue(self.widget._tray_hidden)
        self.assertTrue(self.widget.settings["hide_widget"])
        self.widget.showNormal.assert_not_called()
        self.widget.persist_preferences.assert_not_called()

    def test_inactive_visible_widget_is_raised(self):
        self.widget._tray_activated(1)
        self.widget.showNormal.assert_called_once_with()
        self.widget.raise_.assert_called_once_with()
        self.widget.activateWindow.assert_called_once_with()
        self.widget.hide.assert_not_called()

    def test_primary_click_ignored_during_modal_dialog(self):
        self.application.activeModalWidget.return_value = Mock()
        self.widget._tray_activated(1)
        self.widget.showNormal.assert_not_called()
        self.widget.hide.assert_not_called()

    def test_explicit_hide_persists_preference(self):
        self.widget._set_tray_hidden(True)
        self.assertTrue(self.widget._tray_hidden)
        self.assertFalse(self.widget._tray_minimized)
        self.assertTrue(self.widget.settings["hide_widget"])
        self.hide_action.setChecked.assert_called_once_with(True)
        self.widget.persist_preferences.assert_called_once_with()

    def test_explicit_show_clears_preference(self):
        self.widget._tray_hidden = True
        self.widget.settings["hide_widget"] = True
        self.widget._set_tray_hidden(False)
        self.assertFalse(self.widget._tray_hidden)
        self.assertFalse(self.widget.settings["hide_widget"])
        self.hide_action.setChecked.assert_called_once_with(False)
        self.widget.persist_preferences.assert_called_once_with()

    def test_failed_hide_does_not_persist_preference(self):
        self.tray_type.isSystemTrayAvailable.return_value = False
        self.widget._set_tray_hidden(True)
        self.assertFalse(self.widget._tray_hidden)
        self.assertFalse(self.widget.settings["hide_widget"])
        self.hide_action.setChecked.assert_called_once_with(False)
        self.widget.persist_preferences.assert_not_called()

    def test_saved_hide_restored_without_persistence(self):
        self.widget.settings["hide_widget"] = True
        self.widget._restore_tray_visibility()
        self.assertTrue(self.widget._tray_hidden)
        self.widget.hide.assert_called_once_with()
        self.widget.show.assert_not_called()
        self.widget.persist_preferences.assert_not_called()

    def test_saved_hide_does_not_hide_unconfigured_widget(self):
        self.widget.settings["hide_widget"] = True
        self.widget.configured = False
        self.widget._restore_tray_visibility()
        self.assertFalse(self.widget._tray_hidden)
        self.widget.show.assert_called_once_with()
        self.widget.persist_preferences.assert_not_called()

    def test_saved_hide_does_not_hide_blocked_widget(self):
        self.widget.settings["hide_widget"] = True
        self.widget.blocked = True
        self.widget._restore_tray_visibility()
        self.assertFalse(self.widget._tray_hidden)
        self.widget.show.assert_called_once_with()
        self.widget.persist_preferences.assert_not_called()

    def test_saved_hide_without_tray_preserves_recovery(self):
        self.widget.settings["hide_widget"] = True
        self.widget._tray = None
        self.widget._restore_tray_visibility()
        self.assertFalse(self.widget._tray_hidden)
        self.widget.show.assert_called_once_with()
        self.assertTrue(self.widget.settings["hide_widget"])
        self.widget.persist_preferences.assert_not_called()

    def test_temporary_minimization_recovers_after_tray_loss(self):
        self.widget._tray_minimized = True
        self.tray_type.isSystemTrayAvailable.return_value = False
        self.widget._update_tray()
        self.assertFalse(self.widget._tray_minimized)
        self.widget.showNormal.assert_called_once_with()
        self.widget.persist_preferences.assert_not_called()

    def test_temporary_minimization_preserves_background_activity(self):
        self.widget.fetcher = Mock()
        self.assertTrue(self.widget._minimize_to_tray())
        self.assertTrue(self.widget._tray_minimized)
        self.assertFalse(self.widget._tray_hidden)
        self.hide_action.setChecked.assert_not_called()
        self.widget.timer.stop.assert_not_called()
        self.widget.age_timer.stop.assert_not_called()
        self.widget.fetcher.requestInterruption.assert_not_called()
        self.widget._invalidate_fetch_generation.assert_not_called()
        self.widget.persist_preferences.assert_not_called()
        self.assertTrue(self.widget._refresh_pending)

    def test_temporary_minimization_requires_available_tray(self):
        self.tray_type.isSystemTrayAvailable.return_value = False
        self.assertFalse(self.widget._minimize_to_tray())
        self.assertFalse(self.widget._tray_minimized)
        self.widget.hide.assert_not_called()

    def test_protection_hold_marks_tray_data_as_stale(self):
        self.widget._auth_protection_hold = "captcha_required"
        self.widget._update_tray()
        tooltip = self.tray.setToolTip.call_args.args[0]
        self.assertIn("50.0 GB", tooltip)
        self.assertIn("Neaktu\u00e1ln\u00ed data", tooltip)
        self.assertIn("Verification required", tooltip)

    def test_blocked_session_hides_protection_and_account_values(self):
        self.widget._auth_protection_hold = "captcha_required"
        self.widget.blocked = True
        self.widget._update_tray()
        self.tray.setToolTip.assert_called_once_with(APP_NAME)



    def enable_x11(self):
        """Select the native path without accessing a real X server."""
        namespace = self.methods["_tray_activated"].__globals__
        namespace["sys"] = SimpleNamespace(platform="linux")
        self.application.platformName.return_value = "xcb"
        self.widget.winId = Mock(return_value=123)
        self.widget.isMinimized = Mock(return_value=False)

    def test_x11_active_state_overrides_qt_inactive_state(self):
        from unittest.mock import patch
        self.enable_x11()
        with patch("tray_linux.is_active", return_value=True) as active:
            self.widget._tray_activated(1)
        active.assert_called_once_with("xcb", 123)
        self.widget.hide.assert_called_once_with()
        self.widget.showNormal.assert_not_called()

    def test_x11_inactive_state_overrides_qt_active_state(self):
        from unittest.mock import patch
        self.enable_x11()
        self.widget.isActiveWindow.return_value = True
        with patch("tray_linux.is_active", return_value=False):
            with patch("tray_linux.activate", return_value=True) as activate:
                self.widget._tray_activated(1)
        activate.assert_called_once_with("xcb", 123)
        self.widget.hide.assert_not_called()
        self.widget.showNormal.assert_not_called()
        self.widget.raise_.assert_not_called()
        self.widget.activateWindow.assert_not_called()

    def test_x11_hidden_restore_maps_before_activation(self):
        from unittest.mock import patch
        self.enable_x11()
        self.widget.isVisible.return_value = False

        def activate(platform, window_id):
            self.widget.showNormal.assert_called_once_with()
            self.assertEqual((platform, window_id), ("xcb", 123))
            return True

        with patch("tray_linux.is_active") as active:
            with patch("tray_linux.activate", side_effect=activate):
                self.widget._tray_activated(1)
        active.assert_not_called()
        self.widget.raise_.assert_not_called()
        self.widget.activateWindow.assert_not_called()

    def test_x11_activity_failure_uses_qt_state(self):
        from unittest.mock import patch
        self.enable_x11()
        self.widget.isActiveWindow.return_value = True
        with patch("tray_linux.is_active", return_value=None):
            self.widget._tray_activated(1)
        self.widget.hide.assert_called_once_with()

    def test_x11_activation_failure_uses_qt_restore(self):
        from unittest.mock import patch
        self.enable_x11()
        with patch("tray_linux.is_active", return_value=False):
            with patch("tray_linux.activate", return_value=False):
                self.widget._tray_activated(1)
        self.widget.showNormal.assert_called_once_with()
        self.widget.raise_.assert_called_once_with()
        self.widget.activateWindow.assert_called_once_with()

    def test_wayland_retains_original_qt_path(self):
        from unittest.mock import patch
        self.enable_x11()
        self.application.platformName.return_value = "wayland"
        with patch("tray_linux.is_active") as active:
            with patch("tray_linux.activate") as activate:
                self.widget._tray_activated(1)
        active.assert_not_called()
        activate.assert_not_called()
        self.widget.winId.assert_not_called()
        self.widget.showNormal.assert_called_once_with()
        self.widget.raise_.assert_called_once_with()
        self.widget.activateWindow.assert_called_once_with()

    def test_automatic_restore_retains_original_qt_path(self):
        from unittest.mock import patch
        self.enable_x11()
        with patch("tray_linux.activate") as activate:
            self.widget._show_from_tray()
        activate.assert_not_called()
        self.widget.winId.assert_not_called()
        self.widget.showNormal.assert_called_once_with()
        self.widget.raise_.assert_called_once_with()
        self.widget.activateWindow.assert_called_once_with()

    def test_x11_modal_guard_precedes_native_interaction(self):
        from unittest.mock import patch
        self.enable_x11()
        self.application.activeModalWidget.return_value = Mock()
        with patch("tray_linux.is_active") as active:
            with patch("tray_linux.activate") as activate:
                self.widget._tray_activated(1)
        active.assert_not_called()
        activate.assert_not_called()
        self.widget.winId.assert_not_called()

    def test_x11_shutdown_guard_precedes_native_interaction(self):
        from unittest.mock import patch
        self.enable_x11()
        self.widget._closing = True
        with patch("tray_linux.is_active") as active:
            with patch("tray_linux.activate") as activate:
                self.widget._tray_activated(1)
        active.assert_not_called()
        activate.assert_not_called()
        self.widget.winId.assert_not_called()

    def test_x11_persistent_hide_precedes_native_interaction(self):
        from unittest.mock import patch
        self.enable_x11()
        self.widget._tray_hidden = True
        with patch("tray_linux.is_active") as active:
            with patch("tray_linux.activate") as activate:
                self.widget._tray_activated(1)
        active.assert_not_called()
        activate.assert_not_called()
        self.widget.winId.assert_not_called()

if __name__ == "__main__":
    unittest.main()
