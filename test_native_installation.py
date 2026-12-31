"""Regression coverage for the native Linux installation layout."""

import ast
import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

import app
import startup_linux as backend


INSTALL_ROOT = Path("/usr/lib/datamanie-widget")
LAUNCHER = Path("/usr/bin/datamanie-widget")
DOCUMENTATION = Path("/usr/share/doc/datamanie-widget")


_ORIGINAL_RESOLVE = Path.resolve


def resolve_native_fixture(path, *args, **kwargs):
    # Preserve synthetic Linux installation paths on non-Linux hosts.
    if path in (
        INSTALL_ROOT / "startup_linux.py",
        INSTALL_ROOT / "app.py",
    ):
        return path
    # Delegate every unrelated path to the real host resolver.
    return _ORIGINAL_RESOLVE(path, *args, **kwargs)


class NativeInstallationTestCase(unittest.TestCase):

    def setUp(self):
        resolver = patch.object(Path, "resolve", resolve_native_fixture)
        resolver.start()
        self.addCleanup(resolver.stop)


class InstalledStartupTests(NativeInstallationTestCase):

    def setUp(self):
        super().setUp()
        self.module_path = patch.object(
            backend, "__file__",
            str(INSTALL_ROOT / "startup_linux.py")
        )
        self.module_path.start()
        self.addCleanup(self.module_path.stop)

    def test_installed_launcher(self):
        with patch.object(Path, "is_file", return_value=True) as exists:
            with patch.object(backend.os, "access", return_value=True) as access:
                self.assertEqual(
                    backend._launch_arguments(),
                    (str(LAUNCHER),)
                )
        exists.assert_called_once_with()
        access.assert_called_once_with(LAUNCHER, os.X_OK)

    def test_missing_launcher_fails_closed(self):
        with patch.object(Path, "is_file", return_value=False):
            with patch.object(backend.os, "access") as access:
                with self.assertRaisesRegex(
                    RuntimeError,
                    "Native application launcher unavailable"
                ):
                    backend._launch_arguments()
        access.assert_not_called()

    def test_nonexecutable_launcher_fails_closed(self):
        with patch.object(Path, "is_file", return_value=True):
            with patch.object(backend.os, "access", return_value=False):
                with self.assertRaisesRegex(
                    RuntimeError,
                    "Native application launcher unavailable"
                ):
                    backend._launch_arguments()

    def test_installed_desktop_entry(self):
        with patch.object(Path, "is_file", return_value=True):
            with patch.object(backend.os, "access", return_value=True):
                content = backend._entry_content().decode("utf-8")

        expected = "Exec=" + backend._exec_argument(str(LAUNCHER)) + " " + backend._exec_argument("--autostart")

        self.assertIn(expected, content.splitlines())
        self.assertNotIn("app.py", content)
        self.assertNotIn(sys.executable, content)

    def test_installed_mode_does_not_require_frozen(self):
        with patch.object(sys, "frozen", False, create=True):
            with patch.object(Path, "is_file", return_value=True):
                with patch.object(backend.os, "access", return_value=True):
                    self.assertEqual(
                        backend._launch_arguments(),
                        (str(LAUNCHER),)
                    )


def license_method():
    source = Path(app.__file__).read_text(encoding="utf-8-sig")
    tree = ast.parse(source)

    owners = [
        node.name
        for node in tree.body
        if isinstance(node, ast.ClassDef)
        and any(
            isinstance(child, ast.FunctionDef)
            and child.name == "open_license_directory"
            for child in node.body
        )
    ]

    if len(owners) != 1:
        raise AssertionError(owners)

    return getattr(
        getattr(app, owners[0]),
        "open_license_directory"
    )


class InstalledLicenseTests(NativeInstallationTestCase):

    def test_installed_linux_documentation(self):
        method = license_method()

        with patch.object(app, "__file__", str(INSTALL_ROOT / "app.py")):
            with patch.object(sys, "platform", "linux"):
                with patch.object(sys, "frozen", False, create=True):
                    with patch.object(app.subprocess, "Popen") as launch:
                        method(object())

        launch.assert_called_once_with(
            ["xdg-open", str(DOCUMENTATION)]
        )

    def test_source_linux_documentation(self):
        method = license_method()
        source_root = Path(app.__file__).resolve().parent

        with patch.object(sys, "platform", "linux"):
            with patch.object(sys, "frozen", False, create=True):
                with patch.object(app.subprocess, "Popen") as launch:
                    method(object())

        launch.assert_called_once_with(
            ["xdg-open", str(source_root)]
        )

    def test_windows_frozen_documentation(self):
        method = license_method()
        executable = "/synthetic/windows/DatamanieWidget.exe"

        with patch.object(sys, "platform", "win32"):
            with patch.object(sys, "frozen", True, create=True):
                with patch.object(sys, "executable", executable):
                    with patch.object(app.os, "startfile", create=True) as launch:
                        with patch.object(app.subprocess, "Popen") as popen:
                            method(object())

        launch.assert_called_once_with(
            Path(executable).resolve().parent
        )
        popen.assert_not_called()

    def test_installed_documentation_open_failure(self):
        method = license_method()
        owner = object()

        with patch.object(app, "__file__", str(INSTALL_ROOT / "app.py")):
            with patch.object(sys, "platform", "linux"):
                with patch.object(sys, "frozen", False, create=True):
                    with patch.object(
                        app.subprocess, "Popen",
                        side_effect=OSError("Synthetic failure")
                    ):
                        with patch.object(app, "show_warning") as warning:
                            method(owner)

        warning.assert_called_once()
        self.assertIs(warning.call_args.args[0], owner)


if __name__ == "__main__":
    unittest.main()
