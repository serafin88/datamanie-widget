"""Offline regression tests for startup platform dispatch.

The production dispatch functions are exercised directly.
Native startup backends and platform detection are substituted.
No real startup registration or registry access is permitted.
"""

import unittest
from contextlib import ExitStack, contextmanager
from pathlib import Path
from unittest.mock import patch

import app
import startup_linux


class StartupDispatchTests(unittest.TestCase):
    """Verify backend selection, availability and error propagation."""

    def setUp(self):
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)

        self.windows_query = self.stack.enter_context(
            patch.object(app, "windows_startup_enabled")
        )

        self.windows_set = self.stack.enter_context(
            patch.object(app, "set_windows_startup")
        )

        self.linux_query = self.stack.enter_context(
            patch.object(startup_linux, "linux_startup_enabled")
        )

        self.linux_set = self.stack.enter_context(
            patch.object(startup_linux, "set_linux_startup")
        )

        self.backends = (
            self.windows_query,
            self.windows_set,
            self.linux_query,
            self.linux_set,
        )

    @contextmanager
    def platform(self, name, flatpak=False):
        original_exists = Path.exists

        def controlled_exists(path):
            if path.as_posix() == "/.flatpak-info":
                return flatpak
            return original_exists(path)

        with patch.object(app.sys, "platform", name):
            with patch.object(Path, "exists", controlled_exists):
                yield

    def assert_only_backend(self, selected=None, *args):
        for backend in self.backends:
            if backend is selected:
                backend.assert_called_once_with(*args)
            else:
                backend.assert_not_called()

    def check_supported(self, platform, expected, flatpak=False):
        with self.platform(platform, flatpak):
            self.assertIs(app.startup_supported(), expected)

        self.assert_only_backend()

    def check_query(self, platform, enabled):
        selected = (
            self.windows_query if platform == "win32"
            else self.linux_query
        )

        selected.return_value = enabled

        with self.platform(platform):
            self.assertIs(app.startup_enabled(), enabled)

        self.assert_only_backend(selected)

    def check_set(self, platform, enabled):
        selected = (
            self.windows_set if platform == "win32"
            else self.linux_set
        )

        with self.platform(platform):
            app.set_startup(enabled)

        self.assert_only_backend(selected, enabled)

    def check_error(self, platform, operation, error_type):
        if platform == "win32":
            selected = (
                self.windows_query if operation == "query"
                else self.windows_set
            )
        else:
            selected = (
                self.linux_query if operation == "query"
                else self.linux_set
            )

        error = error_type("Synthetic startup backend failure")
        selected.side_effect = error

        with self.platform(platform):
            with self.assertRaises(error_type) as caught:
                if operation == "query":
                    app.startup_enabled()
                else:
                    app.set_startup(True)

        self.assertIs(caught.exception, error)

        if operation == "query":
            self.assert_only_backend(selected)
        else:
            self.assert_only_backend(selected, True)

    def check_unavailable(self, platform, flatpak=False):
        with self.platform(platform, flatpak):
            self.assertIs(app.startup_supported(), False)

            with self.assertRaises(RuntimeError):
                app.startup_enabled()

            for enabled in (True, False):
                with self.assertRaises(RuntimeError):
                    app.set_startup(enabled)

        self.assert_only_backend()

    def test_windows_supported(self):
        self.check_supported("win32", True)

    def test_linux_supported(self):
        self.check_supported("linux", True)

    def test_windows_query_enabled(self):
        self.check_query("win32", True)

    def test_windows_query_disabled(self):
        self.check_query("win32", False)

    def test_linux_query_enabled(self):
        self.check_query("linux", True)

    def test_linux_query_disabled(self):
        self.check_query("linux", False)

    def test_windows_enable(self):
        self.check_set("win32", True)

    def test_windows_disable(self):
        self.check_set("win32", False)

    def test_linux_enable(self):
        self.check_set("linux", True)

    def test_linux_disable(self):
        self.check_set("linux", False)

    def test_windows_query_oserror(self):
        self.check_error("win32", "query", OSError)

    def test_windows_query_runtimeerror(self):
        self.check_error("win32", "query", RuntimeError)

    def test_linux_query_oserror(self):
        self.check_error("linux", "query", OSError)

    def test_linux_query_runtimeerror(self):
        self.check_error("linux", "query", RuntimeError)

    def test_windows_set_oserror(self):
        self.check_error("win32", "set", OSError)

    def test_windows_set_runtimeerror(self):
        self.check_error("win32", "set", RuntimeError)

    def test_linux_set_oserror(self):
        self.check_error("linux", "set", OSError)

    def test_linux_set_runtimeerror(self):
        self.check_error("linux", "set", RuntimeError)

    def test_flatpak_unavailable(self):
        self.check_unavailable("linux", True)

    def test_unsupported_platform_unavailable(self):
        self.check_unavailable("darwin")


if __name__ == "__main__":
    unittest.main()
