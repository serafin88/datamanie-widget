"""Regression tests for sanitized Linux startup failure reporting."""

import io
import os
import sys
import unittest
from contextlib import ExitStack, redirect_stderr, redirect_stdout
from types import SimpleNamespace
from unittest.mock import Mock, patch

import app


@unittest.skipUnless(
    sys.platform == "linux",
    "Native Linux startup failure handling",
)
class StartupFailureTests(unittest.TestCase):

    def setUp(self):
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)

        self.args = SimpleNamespace(
            autostart=False,
            demo=False,
            visible_browser=False,
            handoff_from=None,
        )

        self.migrate = self.stack.enter_context(
            patch("startup_linux.migrate_linux_startup")
        )

        self.stderr = io.StringIO()
        self.stdout = io.StringIO()

        self.stack.enter_context(
            redirect_stderr(self.stderr)
        )
        self.stack.enter_context(
            redirect_stdout(self.stdout)
        )

        self.stack.enter_context(patch.dict(
            os.environ,
            {
                "DISPLAY": ":synthetic",
                "WAYLAND_DISPLAY": "",
                "DATAMANIE_CONSOLE": "0",
            },
        ))

        self.stack.enter_context(patch.object(
            app.os, "getuid", return_value=1000
        ))
        self.stack.enter_context(patch.object(
            app.os, "geteuid", return_value=1000
        ))

        self.qt = self.stack.enter_context(
            patch.object(app, "QApplication")
        )
        self.qt.instance.return_value = None

        self.warning = self.stack.enter_context(
            patch.object(app.QMessageBox, "warning")
        )

        self.acquire = self.stack.enter_context(
            patch.object(app, "acquire_single_instance")
        )

        self.widget = self.stack.enter_context(
            patch.object(app, "Widget")
        )

        # A rejected profile must not be used for configuration,
        # credential access, crash logging or preference writes.
        self.forbidden = {}

        for name in (
            "write_event",
            "read_json_object",
            "write_json",
            "get_credentials",
            "_report_uncaught",
        ):
            self.forbidden[name] = self.stack.enter_context(
                patch.object(
                    app,
                    name,
                    side_effect=AssertionError(
                        "Unexpected profile or logging access"
                    ),
                )
            )

    def assert_no_profile_access(self):
        for name, mocked in self.forbidden.items():
            self.assertEqual(
                mocked.call_count, 0, name
            )

    def assert_safe_output(self):
        self.assertEqual(
            self.stderr.getvalue(),
            "Datamanie Widget: instance lock initialization failed.\n",
        )
        self.assertEqual(self.stdout.getvalue(), "")
        self.assert_no_profile_access()

    def assert_warning(self):
        self.warning.assert_called_once()

        parent, title, message = self.warning.call_args.args

        self.assertIsNone(parent)
        self.assertEqual(title, app.APP_NAME)
        self.assertIn("nelze spustit", message)
        self.assertIn("could not start", message)
        self.assertIn("XDG_RUNTIME_DIR", message)
        self.assertEqual(message.count("\n\n"), 1)
        self.assertNotIn("\\n", message)
        self.assertNotIn("SYNTHETIC_SECRET", message)

    # Only fixed diagnostic text may leave the failure handler.
    def assert_failure(self, error):
        self.acquire.side_effect = error

        self.assertEqual(app.run_gui(self.args), 1)
        self.acquire.assert_called_once_with(False)
        self.widget.assert_not_called()
        self.assert_safe_output()
        self.assert_warning()

    def test_01_permission_error(self):
        self.assert_failure(
            PermissionError("SYNTHETIC_SECRET")
        )

    def test_02_os_error(self):
        self.assert_failure(
            OSError("SYNTHETIC_SECRET")
        )

    def test_03_runtime_error(self):
        self.assert_failure(
            RuntimeError("SYNTHETIC_SECRET")
        )

    def test_04_account_lookup_error(self):
        self.assert_failure(
            KeyError("SYNTHETIC_SECRET")
        )

    # Reporting must remain available without a graphical session.
    def test_05_headless_failure(self):
        self.acquire.side_effect = RuntimeError(
            "SYNTHETIC_SECRET"
        )

        with patch.dict(
            os.environ,
            {"DISPLAY": "", "WAYLAND_DISPLAY": ""},
        ):
            self.assertEqual(app.run_gui(self.args), 1)

        self.qt.assert_not_called()
        self.qt.instance.assert_not_called()
        self.warning.assert_not_called()
        self.widget.assert_not_called()
        self.assert_safe_output()

    def test_06_wayland_session(self):
        self.acquire.side_effect = RuntimeError(
            "SYNTHETIC_SECRET"
        )

        with patch.dict(
            os.environ,
            {
                "DISPLAY": "",
                "WAYLAND_DISPLAY": "synthetic",
            },
        ):
            self.assertEqual(app.run_gui(self.args), 1)

        self.qt.assert_called_once_with([])
        self.assert_warning()
        self.assert_safe_output()

    # Never create a privileged graphical application.
    def test_07_root_rejected(self):
        self.acquire.side_effect = RuntimeError(
            "SYNTHETIC_SECRET"
        )

        with patch.object(app.os, "getuid", return_value=0):
            with patch.object(
                app.os, "geteuid", return_value=0
            ):
                self.assertEqual(app.run_gui(self.args), 1)

        self.qt.assert_not_called()
        self.qt.instance.assert_not_called()
        self.warning.assert_not_called()
        self.assert_safe_output()

    def test_08_effective_uid_mismatch(self):
        self.acquire.side_effect = RuntimeError(
            "SYNTHETIC_SECRET"
        )

        with patch.object(
            app.os, "geteuid", return_value=0
        ):
            self.assertEqual(app.run_gui(self.args), 1)

        self.qt.assert_not_called()
        self.qt.instance.assert_not_called()
        self.warning.assert_not_called()
        self.assert_safe_output()

    # Reuse an existing QApplication instead of creating another.
    def test_09_existing_application(self):
        self.qt.instance.return_value = Mock()
        self.acquire.side_effect = RuntimeError(
            "SYNTHETIC_SECRET"
        )

        self.assertEqual(app.run_gui(self.args), 1)

        self.qt.assert_not_called()
        self.qt.instance.assert_called_once_with()
        self.assert_warning()
        self.assert_safe_output()

    # Secondary reporting failures must not trigger profile logging.
    def test_10_application_creation_failure(self):
        self.acquire.side_effect = RuntimeError(
            "SYNTHETIC_SECRET"
        )
        self.qt.side_effect = RuntimeError(
            "SYNTHETIC_SECRET"
        )

        self.assertEqual(app.run_gui(self.args), 1)

        self.warning.assert_not_called()
        self.assert_safe_output()

    def test_11_warning_failure(self):
        self.acquire.side_effect = RuntimeError(
            "SYNTHETIC_SECRET"
        )
        self.warning.side_effect = RuntimeError(
            "SYNTHETIC_SECRET"
        )

        self.assertEqual(app.run_gui(self.args), 1)

        self.warning.assert_called_once()
        self.assert_safe_output()

    def test_12_stderr_failure(self):
        self.acquire.side_effect = RuntimeError(
            "SYNTHETIC_SECRET"
        )

        with patch.object(
            sys.stderr,
            "write",
            side_effect=OSError("SYNTHETIC_SECRET"),
        ):
            self.assertEqual(app.run_gui(self.args), 1)

        self.assertEqual(self.stderr.getvalue(), "")
        self.assertEqual(self.stdout.getvalue(), "")
        self.assert_warning()
        self.assert_no_profile_access()

    # A busy instance is not an initialization failure.
    def test_13_existing_instance(self):
        self.args.autostart = True
        self.acquire.return_value = None

        self.assertEqual(app.run_gui(self.args), 0)

        self.qt.assert_not_called()
        self.warning.assert_not_called()
        self.widget.assert_not_called()
        self.assertEqual(self.stderr.getvalue(), "")
        self.assertEqual(self.stdout.getvalue(), "")
        self.assert_no_profile_access()

    def test_duplicate_localized_without_profile(self):
        import translations
        self.addCleanup(app.set_language, translations._language)
        self.acquire.return_value = None
        for locale, demo, message in (
            ('cs_CZ', False, 'Aplikace je již spuštěna.\nNajdete ji v oznamovací oblasti hlavního panelu.'),
            ('en_GB', True, 'The application is already running.\nYou can find it in the notification area.'),
        ):
            self.args.demo = demo
            with self.subTest(locale=locale), patch.object(app, 'QLocale') as loc, \
                    patch.object(app, 'show_information') as show:
                loc.system.return_value.name.return_value = locale
                self.assertEqual(app.run_gui(self.args), 0)
                show.assert_called_once_with(None, app.APP_NAME, message)
        self.assertEqual(self.qt.call_count, 2)
        self.widget.assert_not_called()
        self.migrate.assert_not_called()
        self.assert_no_profile_access()

    def test_duplicate_dialog_failure(self):
        import translations
        self.addCleanup(app.set_language, translations._language)
        self.acquire.return_value = None
        self.qt.instance.return_value = Mock()
        with patch.object(app, 'show_information', side_effect=RuntimeError('secret')) as show:
            self.assertEqual(app.run_gui(self.args), 0)
            show.assert_called_once()
        self.qt.assert_not_called()
        self.widget.assert_not_called()
        self.assertEqual(self.stderr.getvalue(), '')
        self.assert_no_profile_access()

    def test_duplicate_autostart_silent(self):
        self.args.autostart = True
        self.acquire.return_value = None
        with patch.object(app, '_notify_existing_instance') as notify:
            self.assertEqual(app.run_gui(self.args), 0)
            notify.assert_not_called()
        self.migrate.assert_not_called()
        self.assert_no_profile_access()

    def test_duplicate_headless_or_privileged(self):
        with patch.dict(os.environ, {'DISPLAY': '', 'WAYLAND_DISPLAY': ''}):
            app._notify_existing_instance()
        with patch.object(app.os, 'getuid', return_value=0):
            app._notify_existing_instance()
        with patch.object(app.os, 'geteuid', return_value=2000):
            app._notify_existing_instance()
        self.qt.instance.assert_not_called()
        self.assert_no_profile_access()

    def test_migration_and_diagnostic_failure_do_not_abort_startup(self):
        self.stack.enter_context(patch.object(app, "startup_setup", return_value=(False, False, False)))
        release = Mock()
        self.acquire.return_value = release
        self.migrate.side_effect = OSError('secret')
        self.widget.return_value.blocked = False
        self.widget.return_value.configured = True
        self.qt.return_value.exec.return_value = 0
        with patch.object(app, 'startup_supported', return_value=True), \
                patch.object(sys.stderr, 'write', side_effect=OSError):
            self.assertEqual(app.run_gui(self.args), 0)
        self.migrate.assert_called_once_with()
        release.assert_called_once_with()
        self.assert_no_profile_access()

    def test_manual_duplicate_notification(self):
        self.acquire.return_value = None
        with patch.object(app, "_notify_existing_instance") as notify:
            self.assertEqual(app.run_gui(self.args), 0)
            notify.assert_called_once_with(False)
        self.migrate.assert_not_called()
        self.widget.assert_not_called()

    def test_14_busy_handoff(self):
        self.args.handoff_from = 12345
        self.acquire.return_value = None

        self.assertEqual(app.run_gui(self.args), 2)

        self.qt.assert_not_called()
        self.warning.assert_not_called()
        self.widget.assert_not_called()
        self.assertEqual(self.stderr.getvalue(), "")
        self.assertIn(
            "mutex is still held",
            self.stdout.getvalue(),
        )
        self.assert_no_profile_access()

    # Preserve exception propagation outside the Linux branch.
    def test_15_windows_behavior_unchanged(self):
        error = RuntimeError("SYNTHETIC_SECRET")
        self.acquire.side_effect = error

        with patch.object(app.sys, "platform", "win32"):
            with self.assertRaises(RuntimeError) as caught:
                app.run_gui(self.args)

        self.assertIs(caught.exception, error)
        self.qt.assert_not_called()
        self.warning.assert_not_called()
        self.assertEqual(self.stderr.getvalue(), "")
        self.assert_no_profile_access()

    def test_16_unrelated_exception_propagates(self):
        error = ValueError("SYNTHETIC_SECRET")
        self.acquire.side_effect = error

        with self.assertRaises(ValueError) as caught:
            app.run_gui(self.args)

        self.assertIs(caught.exception, error)
        self.qt.assert_not_called()
        self.warning.assert_not_called()
        self.assertEqual(self.stderr.getvalue(), "")
        self.assert_no_profile_access()

    # Successful initialization retains the normal GUI lifecycle.
    def test_17_successful_startup(self):
        self.stack.enter_context(patch.object(app, "startup_setup", return_value=(False, False, False)))
        self.stack.enter_context(patch.object(app, "startup_supported", return_value=True))
        release = Mock()
        self.acquire.return_value = release

        widget = self.widget.return_value
        widget.blocked = False
        widget.configured = True

        self.qt.return_value.exec.return_value = 0

        self.assertEqual(app.run_gui(self.args), 0)

        self.widget.assert_called_once_with(False, False)
        self.migrate.assert_called_once_with()
        widget._restore_tray_visibility.assert_called_once_with()
        self.qt.return_value.exec.assert_called_once_with()
        release.assert_called_once_with()
        self.warning.assert_not_called()
        self.assertEqual(self.stderr.getvalue(), "")
        self.assert_no_profile_access()

    def test_18_gui_failure_releases_instance(self):
        self.stack.enter_context(patch.object(app, "startup_setup", return_value=(False, False, False)))
        release = Mock()
        self.acquire.return_value = release

        error = RuntimeError("SYNTHETIC_SECRET")
        self.widget.side_effect = error

        with self.assertRaises(RuntimeError) as caught:
            app.run_gui(self.args)

        self.assertIs(caught.exception, error)
        release.assert_called_once_with()
        self.warning.assert_not_called()
        self.assertEqual(self.stderr.getvalue(), "")
        self.assert_no_profile_access()

    def test_19_demo_failure(self):
        self.args.demo = True
        self.acquire.side_effect = RuntimeError(
            "SYNTHETIC_SECRET"
        )

        self.assertEqual(app.run_gui(self.args), 1)

        self.acquire.assert_called_once_with(True)
        self.widget.assert_not_called()
        self.assert_warning()
        self.assert_safe_output()

    def test_20_console_preference_does_not_hide_failure(self):
        self.acquire.side_effect = RuntimeError(
            "SYNTHETIC_SECRET"
        )

        with patch.dict(
            os.environ, {"DATAMANIE_CONSOLE": "1"}
        ):
            self.assertEqual(app.run_gui(self.args), 1)

        self.assert_warning()
        self.assert_safe_output()


if __name__ == "__main__":
    unittest.main()
