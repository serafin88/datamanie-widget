"""Offline regression tests for platform-neutral startup CLI dispatch.

The real command-line entry point and platform dispatch are exercised.
Platform detection and startup backends are substituted so these tests
never modify the Windows registry or Linux autostart configuration.
"""

import io
import sys
import unittest
from contextlib import ExitStack, redirect_stdout, redirect_stderr
from pathlib import Path
from unittest.mock import patch

import app
import startup_linux


class StartupCliTests(unittest.TestCase):
    """Verify startup CLI behavior independently of the host platform."""

    def setUp(self):
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)

        self.original_hook = sys.excepthook
        self.addCleanup(self.restore_hook)

        self.windows = self.stack.enter_context(
            patch.object(app, "set_windows_startup")
        )

        self.linux = self.stack.enter_context(
            patch.object(startup_linux, "set_linux_startup")
        )

        self.windows_query = self.stack.enter_context(
            patch.object(
                app, "windows_startup_enabled",
                side_effect=AssertionError("Unexpected Windows query"),
            )
        )

        self.linux_query = self.stack.enter_context(
            patch.object(
                startup_linux, "linux_startup_enabled",
                side_effect=AssertionError("Unexpected Linux query"),
            )
        )

        self.forbidden = []

        for name in (
            "run_gui",
            "uninstall_cleanup",
            "await_previous_instance",
            "get_credentials",
            "FetchThread",
        ):
            guard = self.stack.enter_context(
                patch.object(
                    app, name,
                    side_effect=AssertionError(
                        "Unexpected operation: " + name
                    ),
                )
            )
            self.forbidden.append(guard)

    def restore_hook(self):
        sys.excepthook = self.original_hook

    def tearDown(self):
        self.windows_query.assert_not_called()
        self.linux_query.assert_not_called()

        for guard in self.forbidden:
            guard.assert_not_called()

    def invoke(self, platform, arguments, flatpak=False):
        original_exists = Path.exists

        def controlled_exists(path):
            if str(path).replace(chr(92), "/") == "/.flatpak-info":
                return flatpak
            return original_exists(path)

        with patch.object(app.sys, "platform", platform):
            with patch.object(
                sys, "argv",
                ["DatamanieWidget", *arguments],
            ):
                with patch.object(
                    Path, "exists", controlled_exists
                ):
                    return app.main()

    def assert_no_changes(self):
        self.windows.assert_not_called()
        self.linux.assert_not_called()

    def assert_dispatch(self, platform, argument, enabled):
        result = self.invoke(platform, [argument])
        self.assertEqual(result, 0)

        if platform == "win32":
            self.windows.assert_called_once_with(enabled)
            self.linux.assert_not_called()
        else:
            self.linux.assert_called_once_with(enabled)
            self.windows.assert_not_called()

    def assert_rejected(self, platform, argument, flatpak=False):
        with self.assertRaises(RuntimeError):
            self.invoke(platform, [argument], flatpak)

        self.assert_no_changes()

    def assert_backend_error(self, platform, argument, error):
        backend = (
            self.windows if platform == "win32"
            else self.linux
        )

        other = (
            self.linux if platform == "win32"
            else self.windows
        )

        exception = error("Synthetic startup failure")
        backend.side_effect = exception

        with self.assertRaises(error) as caught:
            self.invoke(platform, [argument])

        self.assertIs(caught.exception, exception)
        backend.assert_called_once_with(
            argument == "--install-startup"
        )
        other.assert_not_called()

    def assert_demo_rejected(self, platform, argument, flatpak=False):
        output = io.StringIO()

        with redirect_stderr(output):
            with self.assertRaises(SystemExit) as caught:
                self.invoke(
                    platform,
                    ["--demo", argument],
                    flatpak,
                )

        self.assertEqual(caught.exception.code, 2)
        self.assertIn(
            "--demo cannot be combined",
            output.getvalue(),
        )
        self.assert_no_changes()

    def test_windows_install(self):
        self.assert_dispatch(
            "win32", "--install-startup", True
        )

    def test_windows_remove(self):
        self.assert_dispatch(
            "win32", "--remove-startup", False
        )

    def test_linux_install(self):
        self.assert_dispatch(
            "linux", "--install-startup", True
        )

    def test_linux_remove(self):
        self.assert_dispatch(
            "linux", "--remove-startup", False
        )

    def test_flatpak_install_rejected(self):
        self.assert_rejected(
            "linux", "--install-startup", True
        )

    def test_flatpak_remove_rejected(self):
        self.assert_rejected(
            "linux", "--remove-startup", True
        )

    def test_unsupported_install_rejected(self):
        self.assert_rejected(
            "darwin", "--install-startup"
        )

    def test_unsupported_remove_rejected(self):
        self.assert_rejected(
            "darwin", "--remove-startup"
        )

    def test_windows_install_oserror(self):
        self.assert_backend_error(
            "win32", "--install-startup", OSError
        )

    def test_windows_remove_oserror(self):
        self.assert_backend_error(
            "win32", "--remove-startup", OSError
        )

    def test_windows_install_runtimeerror(self):
        self.assert_backend_error(
            "win32", "--install-startup", RuntimeError
        )

    def test_windows_remove_runtimeerror(self):
        self.assert_backend_error(
            "win32", "--remove-startup", RuntimeError
        )

    def test_linux_install_oserror(self):
        self.assert_backend_error(
            "linux", "--install-startup", OSError
        )

    def test_linux_remove_oserror(self):
        self.assert_backend_error(
            "linux", "--remove-startup", OSError
        )

    def test_linux_install_runtimeerror(self):
        self.assert_backend_error(
            "linux", "--install-startup", RuntimeError
        )

    def test_linux_remove_runtimeerror(self):
        self.assert_backend_error(
            "linux", "--remove-startup", RuntimeError
        )

    def test_windows_demo_install_rejected(self):
        self.assert_demo_rejected(
            "win32", "--install-startup"
        )

    def test_windows_demo_remove_rejected(self):
        self.assert_demo_rejected(
            "win32", "--remove-startup"
        )

    def test_linux_demo_install_rejected(self):
        self.assert_demo_rejected(
            "linux", "--install-startup"
        )

    def test_linux_demo_remove_rejected(self):
        self.assert_demo_rejected(
            "linux", "--remove-startup"
        )

    def test_flatpak_demo_install_rejected(self):
        self.assert_demo_rejected(
            "linux", "--install-startup", True
        )

    def test_flatpak_demo_remove_rejected(self):
        self.assert_demo_rejected(
            "linux", "--remove-startup", True
        )

    def test_windows_combined_startup_order(self):
        result = self.invoke(
            "win32",
            ["--remove-startup", "--install-startup"],
        )

        self.assertEqual(result, 0)
        self.windows.assert_called_once_with(True)
        self.linux.assert_not_called()

    def test_linux_combined_startup_order(self):
        result = self.invoke(
            "linux",
            ["--remove-startup", "--install-startup"],
        )

        self.assertEqual(result, 0)
        self.linux.assert_called_once_with(True)
        self.windows.assert_not_called()

    def test_platform_neutral_help(self):
        output = io.StringIO()

        with redirect_stdout(output):
            with self.assertRaises(SystemExit) as caught:
                self.invoke("linux", ["--help"])

        self.assertEqual(caught.exception.code, 0)

        text = " ".join(output.getvalue().split())

        self.assertIn("--install-startup", text)
        self.assertIn("--remove-startup", text)
        self.assertIn("Start automatically at login", text)
        self.assertIn(
            "Disable automatic startup at login",
            text,
        )
        self.assertNotIn(
            "Start automatically when signing in to Windows",
            text,
        )
        self.assertNotIn("Disable Windows auto-start", text)
        self.assert_no_changes()


if __name__ == "__main__":
    unittest.main()
