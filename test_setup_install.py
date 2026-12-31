import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

import setup_install


class WindowsInstallationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.exe = self.root / 'DatamanieWidget.exe'
        self.exe.touch()
        self.registry = MagicMock()
        self.registry.REG_SZ = 1
        self.registry.QueryValueEx.side_effect = [(str(self.root), 1), ('a' * 32, 1)]

    def test_installed(self):
        self.assertEqual(setup_install.windows_installation_id(self.exe, self.registry), 'a' * 32)

    def test_other_copy(self):
        other = self.root / 'other'
        other.mkdir()
        exe = other / self.exe.name
        exe.touch()
        self.assertIsNone(setup_install.windows_installation_id(exe, self.registry))
        self.assertEqual(self.registry.QueryValueEx.call_count, 1)

    def test_invalid_id(self):
        self.registry.QueryValueEx.side_effect = [(str(self.root), 1), ('INVALID', 1)]
        self.assertIsNone(setup_install.windows_installation_id(self.exe, self.registry))

    def test_wrong_type(self):
        self.registry.QueryValueEx.side_effect = [(str(self.root), 1), ('a' * 32, 2)]
        self.assertIsNone(setup_install.windows_installation_id(self.exe, self.registry))

    def test_missing(self):
        self.registry.OpenKey.side_effect = FileNotFoundError
        self.assertIsNone(setup_install.windows_installation_id(self.exe, self.registry))

    def test_source(self):
        with patch.object(setup_install.sys, 'platform', 'win32'), patch.object(setup_install.sys, 'frozen', False, create=True):
            self.assertIsNone(setup_install.installation_id())


class LinuxInstallationTests(unittest.TestCase):
    def test_source(self):
        self.assertIsNone(setup_install.linux_installation_id(__file__))

    def test_missing(self):
        with tempfile.TemporaryDirectory() as root:
            self.assertIsNone(setup_install.linux_installation_id(
                '/usr/lib/datamanie-widget/setup_install.py', Path(root) / 'missing'))

    @unittest.skipUnless(setup_install.sys.platform == 'linux', 'Linux file semantics')
    def test_root_owned_id(self):
        import os
        if os.getuid() != 0:
            self.skipTest('Root-owned fixture required')
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / 'install-id'
            path.write_text('a' * 32 + '\n', encoding='ascii')
            module = '/usr/lib/datamanie-widget/setup_install.py'
            self.assertEqual(setup_install.linux_installation_id(module, path), 'a' * 32)
            path.chmod(0o666)
            self.assertIsNone(setup_install.linux_installation_id(module, path))
            path.unlink()
            path.symlink_to('/dev/null')
            self.assertIsNone(setup_install.linux_installation_id(module, path))
