"""Regression tests for native uninstall CLI dispatch and language."""

import contextlib
import io
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import app
import uninstall_linux


@unittest.skipUnless(sys.platform == "linux", "Native Linux CLI")
class UninstallCLITests(unittest.TestCase):

    # Redirect configuration access to a temporary directory.
    # Restore the process-wide exception hook changed by main.
    # Replace GUI, cleanup, startup and handoff operations.
    # Unexpected credential access or terminal execution fails
    # the test instead of performing an external operation.
    def setUp(self):
        if os.getuid() == 0 or os.getuid() != os.geteuid():
            self.skipTest("Unprivileged Linux session required")

        self.stack = contextlib.ExitStack()
        self.addCleanup(self.stack.close)

        self.root = Path(self.stack.enter_context(
            tempfile.TemporaryDirectory(
                prefix="datamanie-uninstall-cli-"
            )
        ))
        self.config = self.root / "settings.json"

        for name, value in (
            ("ROOT", self.root),
            ("CONFIG", self.config),
            ("CACHE", self.root / "last_data.json"),
        ):
            self.stack.enter_context(
                patch.object(app, name, value)
            )

        self.stack.enter_context(
            patch.object(sys, "excepthook", sys.excepthook)
        )

        self.frontend = self.stack.enter_context(
            patch.object(
                uninstall_linux,
                "run_uninstall",
                return_value=0,
            )
        )

        self.cleanup = self.stack.enter_context(
            patch.object(
                app, "uninstall_cleanup", return_value=0
            )
        )

        self.gui = self.stack.enter_context(
            patch.object(app, "run_gui", return_value=0)
        )

        self.startup = self.stack.enter_context(
            patch.object(app, "set_startup")
        )

        self.handoff = self.stack.enter_context(
            patch.object(
                app, "await_previous_instance",
                return_value=True,
            )
        )

        self.credentials = self.stack.enter_context(
            patch.object(
                app, "clear_credentials",
                side_effect=AssertionError(
                    "Unexpected credential operation"
                ),
            )
        )

        self.terminal = self.stack.enter_context(
            patch.object(
                uninstall_linux.subprocess, "Popen",
                side_effect=AssertionError(
                    "Unexpected terminal execution"
                ),
            )
        )

    # Exercise the real argument parser with temporary argv values.
    def execute(self, *args):
        with patch.object(
            sys, "argv", ["datamanie-widget", *args]
        ):
            return app.main()

    # Rejected arguments must not reach application action handlers.
    def assert_no_actions(self):
        for action in (
            self.frontend, self.cleanup, self.gui,
            self.startup, self.handoff,
            self.credentials, self.terminal,
        ):
            action.assert_not_called()

    # Language resolution must be read-only and use the existing
    # settings validator before dispatching to the frontend.
    def check_language(self, expected):
        before = (
            self.config.read_bytes()
            if self.config.exists() else None
        )

        self.assertEqual(self.execute("--uninstall"), 0)

        self.frontend.assert_called_once_with(
            self.cleanup, expected
        )

        for action in (
            self.cleanup, self.gui, self.startup,
            self.handoff, self.credentials, self.terminal,
        ):
            action.assert_not_called()

        after = (
            self.config.read_bytes()
            if self.config.exists() else None
        )

        self.assertEqual(before, after)

    def test_czech(self):
        self.config.write_text(
            '{"language":"cs"}', encoding="utf-8"
        )
        self.check_language("cs")

    def test_english(self):
        self.config.write_text(
            '{"language":"en"}', encoding="utf-8"
        )
        self.check_language("en")

    # Missing settings must use the native Czech fallback.
    def test_missing_settings(self):
        self.check_language("cs")

    def test_missing_language(self):
        self.config.write_text("{}", encoding="utf-8")
        self.check_language("cs")

    def test_unknown_language(self):
        self.config.write_text(
            '{"language":"de"}', encoding="utf-8"
        )
        self.check_language("cs")

    def test_invalid_language_type(self):
        self.config.write_text(
            '{"language":123}', encoding="utf-8"
        )
        self.check_language("cs")

    # Malformed settings must not prevent fallback language selection.
    def test_invalid_json(self):
        self.config.write_text(
            '{"language":', encoding="utf-8"
        )
        self.check_language("cs")

    # Reject ambiguous duplicate settings keys through validation
    # and use the native fallback language.
    def test_duplicate_language(self):
        self.config.write_text(
            '{"language":"cs","language":"en"}',
            encoding="utf-8",
        )
        self.check_language("cs")

    def test_invalid_settings_object(self):
        self.config.write_text("[]", encoding="utf-8")
        self.check_language("cs")

    def test_invalid_utf8(self):
        self.config.write_bytes(bytes([255, 254]))
        self.check_language("cs")

    # An existing reset barrier must not discard a valid language
    # preference or prevent read-only uninstall dialog dispatch.
    def test_english_with_reset_barrier(self):
        self.config.write_text(
            '{"language":"en","session_reset_pending":true}',
            encoding="utf-8",
        )
        self.check_language("en")

    # Argument rejection must use exit code 2, leave configuration
    # absent and avoid all application action handlers.
    def check_rejected(self, *args):
        with contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit) as caught:
                self.execute(*args)

        self.assertEqual(caught.exception.code, 2)
        self.assert_no_actions()
        self.assertFalse(self.config.exists())

    def test_conflict_demo(self):
        self.check_rejected("--uninstall", "--demo")

    def test_conflict_visible_browser(self):
        self.check_rejected(
            "--uninstall", "--visible-browser"
        )

    def test_conflict_install_startup(self):
        self.check_rejected(
            "--uninstall", "--install-startup"
        )

    def test_conflict_remove_startup(self):
        self.check_rejected(
            "--uninstall", "--remove-startup"
        )

    def test_conflict_cleanup(self):
        self.check_rejected(
            "--uninstall", "--uninstall-cleanup"
        )

    def test_conflict_keep_preferences(self):
        self.check_rejected(
            "--uninstall", "--keep-preferences"
        )

    def test_conflict_handoff(self):
        self.check_rejected(
            "--uninstall", "--handoff-from", "123"
        )

    def test_root_rejected(self):
        with patch.object(
            app.os, "getuid", return_value=0
        ):
            self.assertEqual(
                self.execute("--uninstall"), 1
            )
        self.assert_no_actions()

    def test_effective_uid_mismatch(self):
        with patch.object(
            app.os, "geteuid",
            return_value=os.getuid() + 1,
        ):
            self.assertEqual(
                self.execute("--uninstall"), 1
            )
        self.assert_no_actions()

    # Simulate non-Linux platform dispatch.
    # This is not a packaged Windows runtime test.
    def test_windows_rejects_uninstall(self):
        with patch.object(app.sys, "platform", "win32"):
            self.check_rejected("--uninstall")

    def test_darwin_rejects_uninstall(self):
        with patch.object(app.sys, "platform", "darwin"):
            self.check_rejected("--uninstall")

    # Expose native uninstall in Linux help while keeping the
    # internal installer cleanup option hidden.
    def check_help(self, platform, available):
        output = io.StringIO()

        with patch.object(app.sys, "platform", platform):
            with contextlib.redirect_stdout(output):
                with self.assertRaises(SystemExit) as caught:
                    self.execute("--help")

        self.assertEqual(caught.exception.code, 0)
        self.assertEqual(
            "--uninstall" in output.getvalue(),
            available,
        )
        self.assertNotIn(
            "--uninstall-cleanup", output.getvalue()
        )
        self.assert_no_actions()

    def test_linux_help(self):
        self.check_help("linux", True)

    def test_windows_help(self):
        self.check_help("win32", False)

    # Preserve the exact internal installer command independently
    # of interactive native package removal.
    def test_existing_cleanup(self):
        self.assertEqual(
            self.execute("--uninstall-cleanup"), 0
        )
        self.cleanup.assert_called_once_with(False)
        self.frontend.assert_not_called()

    def test_existing_keep_preferences(self):
        self.assertEqual(
            self.execute(
                "--uninstall-cleanup",
                "--keep-preferences",
            ),
            0,
        )
        self.cleanup.assert_called_once_with(True)
        self.frontend.assert_not_called()

    def test_existing_windows_cleanup(self):
        with patch.object(app.sys, "platform", "win32"):
            self.assertEqual(
                self.execute(
                    "--uninstall-cleanup",
                    "--keep-preferences",
                ),
                0,
            )
        self.cleanup.assert_called_once_with(True)
        self.frontend.assert_not_called()

    def test_frontend_exit_code(self):
        self.frontend.return_value = 2
        self.assertEqual(self.execute("--uninstall"), 2)
        self.cleanup.assert_not_called()
        self.gui.assert_not_called()

    def test_normal_gui(self):
        self.assertEqual(self.execute(), 0)
        self.gui.assert_called_once()
        self.frontend.assert_not_called()
        self.cleanup.assert_not_called()

    def test_existing_startup_install(self):
        self.assertEqual(
            self.execute("--install-startup"), 0
        )
        self.startup.assert_called_once_with(True)
        self.frontend.assert_not_called()

    def test_existing_startup_remove(self):
        self.assertEqual(
            self.execute("--remove-startup"), 0
        )
        self.startup.assert_called_once_with(False)
        self.frontend.assert_not_called()

    def check_abbreviations(self, platform):
        cases = (
            ("--dem",),
            ("--visible",),
            ("--install-start",),
            ("--remove-start",),
            ("--handoff", "123"),
            ("--uninstall-clean",),
            ("--keep-pref",),
            ("--uninst",),
        )

        with patch.object(app.sys, "platform", platform):
            for arguments in cases:
                with self.subTest(arguments=arguments):
                    self.check_rejected(*arguments)

    def test_linux_abbreviations(self):
        self.check_abbreviations("linux")

    def test_windows_abbreviations(self):
        self.check_abbreviations("win32")

    def test_darwin_abbreviations(self):
        self.check_abbreviations("darwin")


if __name__ == "__main__":
    unittest.main()
