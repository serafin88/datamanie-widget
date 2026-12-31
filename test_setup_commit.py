"""Offline publication, conflict and rollback regression tests."""
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from setup_commit import Conflict, PartialChange, commit, snapshot
from setup_flow import preference_draft
from data_validation import validate_session_settings, read_json_object


class CommitTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / 'settings.json'
        self.path.write_bytes(b'{"phone":"","dashboard_ref":"auto","paused":true}')
        self.os_state = ()
        self.before = self.inspect()
        self.active = validate_session_settings(self.before.saved, 'ok', 'present', False)
        self.draft = preference_draft({'theme': 'dark'}, actual_autostart=True)

    def inspect(self):
        return snapshot(self.path, 'present', False, 'a'*32, self.os_state)

    def change(self, previous, enabled, *, restore=None):
        self.assertEqual(previous, self.os_state)
        self.os_state = ('managed',) if enabled else ()
        return self.os_state

    def save(self):
        return commit(self.path, self.before, self.active, self.draft, self.inspect, self.change)

    def test_publish(self):
        result = self.save()
        self.assertEqual(read_json_object(self.path), (result, 'ok'))
        self.assertEqual(result['theme'], 'dark')
        self.assertEqual(result['setup_install_id'], 'a'*32)
        self.assertTrue(result['paused'])
        self.assertEqual(result['dashboard_ref'], 'auto')
        self.assertEqual(self.os_state, ('managed',))

    def test_external_change(self):
        self.path.write_bytes(self.before.raw + b' ')
        with self.assertRaises(Conflict):
            self.save()
        self.assertEqual(self.os_state, ())

    def test_changed_registration(self):
        self.os_state = ('other',)
        with self.assertRaises(Conflict):
            self.save()
        self.assertEqual(self.os_state, ('other',))

    def test_memory_barrier(self):
        self.active['session_reset_pending'] = True
        with self.assertRaises(Conflict):
            self.save()
        self.assertEqual(self.os_state, ())

    def test_reject_invalid_draft(self):
        self.draft = replace(self.draft, refresh_minutes=True)
        with self.assertRaises(ValueError):
            self.save()

    def test_rollback(self):
        with patch.object(Path, 'replace', side_effect=OSError):
            with self.assertRaises(OSError):
                self.save()
        self.assertEqual(self.os_state, ())
        self.assertEqual(self.path.read_bytes(), self.before.raw)
        self.assertEqual(list(self.path.parent.iterdir()), [self.path])

    def test_failed_rollback(self):
        def fail(*args, **kwargs):
            if kwargs:
                raise OSError()
            return CommitTests.change(self, *args)
        self.change = fail
        with patch.object(Path, 'replace', side_effect=OSError):
            with self.assertRaises(PartialChange):
                self.save()
        self.assertEqual(self.os_state, ('managed',))

    def test_unknown_startup(self):
        self.os_state = None
        self.before = self.inspect()
        with self.assertRaises(ValueError):
            self.save()
        self.draft = replace(self.draft, autostart=None)
        self.save()
        self.assertIsNone(self.os_state)

    def test_registration_changed_during_publish(self):
        def replace_entry(*args):
            self.os_state = ('foreign',)
            raise OSError()
        with patch.object(Path, 'replace', replace_entry):
            with self.assertRaises(PartialChange):
                self.save()
        self.assertEqual(self.os_state, ('foreign',))

    def test_installation_changed(self):
        self.before = replace(self.before, installation='b'*32)
        with self.assertRaises(Conflict):
            self.save()
        self.assertEqual(self.os_state, ())

    def test_credential_state_changed(self):
        self.before = replace(self.before, credentials='missing')
        with self.assertRaises(Conflict):
            self.save()
        self.assertEqual(self.os_state, ())


class WindowsRegistrationTests(unittest.TestCase):
    def test_foreign_and_unexpected_types_preserved(self):
        import app
        import sys
        from unittest.mock import MagicMock
        registry = MagicMock()
        registry.REG_SZ = 1
        with patch.dict(sys.modules, winreg=registry), patch.object(
                app, 'startup_command', return_value='owned'):
            for entry in [('foreign', 1), ('owned', 2)]:
                registry.QueryValueEx.return_value = entry
                with self.assertRaises(RuntimeError):
                    app.set_windows_startup(False)
                with self.assertRaises(RuntimeError):
                    app.set_windows_startup(True)
        registry.DeleteValue.assert_not_called()
        registry.SetValueEx.assert_not_called()

    def test_legacy_registration_rollback(self):
        import app
        import sys
        from unittest.mock import MagicMock
        registry = MagicMock()
        registry.REG_SZ = 1
        values = {'DatamanieWidget': ('old', 1)}

        def query(key, name):
            if name not in values:
                raise FileNotFoundError()
            return values[name]

        registry.QueryValueEx.side_effect = query
        registry.DeleteValue.side_effect = lambda key, name: values.pop(name)
        registry.SetValueEx.side_effect = lambda k, n, _, t, v: values.update({n: (v, t)})
        with patch.dict(sys.modules, winreg=registry), patch.object(
                app.sys, 'platform', 'win32'), patch.object(
                app, 'startup_command', side_effect=lambda legacy=False: 'old' if legacy else 'new'):
            original = app.setup_registration()
            self.assertEqual(original, ('old', 1))
            self.assertEqual(app.change_registration(original, False), ())
            self.assertEqual(app.change_registration((), True, restore=original), original)
