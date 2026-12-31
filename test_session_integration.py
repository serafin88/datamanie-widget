'Regression tests for credential handling and session integration.'
import sys
import unittest
from unittest.mock import Mock, call, patch

from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace

import app
from o2_auth import credential_state


class CredentialStateTests(unittest.TestCase):
    'Inspect simulated credentials without accessing the system credential store.'

    def setUp(self):
        self.keyring = Mock()
        context = patch.dict(sys.modules, {'keyring': self.keyring})
        context.start()
        self.addCleanup(context.stop)

    def check_state(self, email, secret, expected):
        self.keyring.get_password.side_effect = [email, secret]
        self.assertEqual(credential_state(), expected)

    def test_missing_credentials(self):
        self.check_state(None, None, 'missing')

    def test_present_credentials(self):
        self.check_state('test@example.invalid', 'dummy-secret', 'present')

    def test_missing_email(self):
        self.check_state(None, 'dummy-secret', 'partial')

    def test_missing_password(self):
        self.check_state('test@example.invalid', None, 'partial')

    def test_empty_email(self):
        self.check_state('', 'dummy-secret', 'partial')

    def test_whitespace_email(self):
        self.check_state('   ', 'dummy-secret', 'partial')

    def test_empty_password(self):
        self.check_state('test@example.invalid', '', 'partial')

    def test_invalid_email_type(self):
        for value in (123, True, [], {}):
            with self.subTest(value=value):
                self.check_state(value, 'dummy-secret', 'partial')

    def test_invalid_password_type(self):
        for value in (123, True, [], {}):
            with self.subTest(value=value):
                self.check_state('test@example.invalid', value, 'partial')

    def test_keyring_import_failure(self):
        with patch.dict(sys.modules, {'keyring': None}):
            self.assertEqual(credential_state(), 'unavailable')
        self.keyring.get_password.assert_not_called()

    def test_email_read_failure(self):
        self.keyring.get_password.side_effect = RuntimeError('Simulated backend failure')
        self.assertEqual(credential_state(), 'unavailable')
        self.assertEqual(self.keyring.get_password.call_count, 1)

    def test_password_read_failure(self):
        self.keyring.get_password.side_effect = ['test@example.invalid', RuntimeError('Simulated backend failure')]
        self.assertEqual(credential_state(), 'unavailable')
        self.assertEqual(self.keyring.get_password.call_count, 2)

    def test_credential_store_identifiers(self):
        self.check_state('test@example.invalid', 'dummy-secret', 'present')
        self.assertEqual(self.keyring.get_password.call_args_list, [call('DatamanieWidget_O2', 'login'), call('DatamanieWidget_O2', 'password')])

    def test_read_only_access(self):
        for email, secret in [(None, None), ('test@example.invalid', 'dummy-secret'), ('test@example.invalid', None)]:
            with self.subTest(email_present=email is not None, secret_present=secret is not None):
                self.keyring.reset_mock()
                self.keyring.get_password.side_effect = [email, secret]
                credential_state()
                self.keyring.set_password.assert_not_called()
                self.keyring.delete_password.assert_not_called()
                self.assertEqual(self.keyring.mock_calls, [call.get_password('DatamanieWidget_O2', 'login'), call.get_password('DatamanieWidget_O2', 'password')])


class SessionLoadingTests(unittest.TestCase):
    'Exercise real configuration files inside an isolated temporary directory.'

    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.config = self.root / 'settings.json'
        self.cache = self.root / 'last_data.json'
        self.profile = self.root / 'browser-profile'
        context = patch.multiple(app, ROOT=self.root, CONFIG=self.config, CACHE=self.cache)
        context.start()
        self.addCleanup(context.stop)
        context = patch.object(app, 'credential_state', return_value='missing')
        self.credentials = context.start()
        self.addCleanup(context.stop)
        context = patch.object(app, 'initial_language', return_value='cs')
        context.start()
        self.addCleanup(context.stop)
        self.valid = {'dashboard_ref': 'auto', 'phone': ''}

    def check_block(self, result, reason):
        self.assertIs(result['session_reset_pending'], True)
        self.assertEqual(result['session_block_reason'], reason)

    def test_no_account_artifacts(self):
        self.assertFalse(app.account_artifacts_present())

    def test_cache_artifact(self):
        self.cache.write_bytes(b'{}')
        self.assertTrue(app.account_artifacts_present())

    def test_browser_profile_artifact(self):
        self.profile.mkdir()
        self.assertTrue(app.account_artifacts_present())

    def test_inaccessible_artifact(self):
        with patch.object(Path, 'lstat', side_effect=PermissionError):
            self.assertTrue(app.account_artifacts_present())

    def test_first_run(self):
        result = app.load_session_settings()
        self.assertIs(result['session_reset_pending'], False)
        self.assertFalse(self.config.exists())
        self.assertFalse(self.cache.exists())
        self.assertFalse(self.profile.exists())

    def test_valid_existing_config(self):
        self.credentials.return_value = 'present'
        app.write_json(self.config, dict(self.valid, theme='dark'))
        original = self.config.read_bytes()
        result = app.load_session_settings()
        self.assertIs(result['session_reset_pending'], False)
        self.assertEqual(result['theme'], 'dark')
        self.assertEqual(self.config.read_bytes(), original)

    def test_missing_config_with_account(self):
        self.credentials.return_value = 'present'
        self.check_block(app.load_session_settings(), 'config_missing')
        saved, status = app.read_json_object(self.config)
        self.assertEqual(status, 'ok')
        self.check_block(saved, 'config_missing')

    def test_invalid_config_preserved(self):
        original = b'{invalid'
        self.config.write_bytes(original)
        self.credentials.return_value = 'present'
        self.check_block(app.load_session_settings(), 'config_invalid')
        self.assertEqual(self.config.read_bytes(), original)

    def test_block_reason_persisted(self):
        app.write_json(self.config, dict(self.valid, theme='dark'))
        self.credentials.return_value = 'partial'
        self.check_block(app.load_session_settings(), 'credentials_partial')
        saved, status = app.read_json_object(self.config)
        self.assertEqual(status, 'ok')
        self.check_block(saved, 'credentials_partial')
        self.assertEqual(saved['theme'], 'dark')

    def test_barrier_survives_reload(self):
        self.credentials.return_value = 'partial'
        app.write_json(self.config, self.valid)
        self.check_block(app.load_session_settings(), 'credentials_partial')
        original = self.config.read_bytes()
        self.credentials.return_value = 'present'
        with patch.object(app, 'write_json', side_effect=AssertionError('Unexpected barrier rewrite')):
            self.check_block(app.load_session_settings(), 'credentials_partial')
        self.assertEqual(self.config.read_bytes(), original)

    def test_barrier_write_failure(self):
        app.write_json(self.config, self.valid)
        original = self.config.read_bytes()
        self.credentials.return_value = 'partial'
        with patch.object(app, 'write_json', side_effect=PermissionError):
            self.check_block(app.load_session_settings(), 'config_write_failed')
        self.assertEqual(self.config.read_bytes(), original)
        self.check_block(app.load_session_settings(), 'credentials_partial')

    def test_demo_does_not_read_credentials(self):
        self.credentials.side_effect = AssertionError('Credential access in demo')
        app.load_session_settings(demo=True)
        self.credentials.assert_not_called()

    def test_demo_does_not_inspect_artifacts(self):
        with patch.object(app, 'account_artifacts_present', side_effect=AssertionError('Artifact access in demo')) as inspect:
            app.load_session_settings(demo=True)
            inspect.assert_not_called()

    def test_demo_does_not_persist_barrier(self):
        app.write_json(self.config, dict(self.valid, dashboard_ref='invalid'))
        original = self.config.read_bytes()
        with patch.object(app, 'write_json', side_effect=AssertionError('Unexpected demo write')) as write:
            self.check_block(app.load_session_settings(demo=True), 'selector_invalid')
            write.assert_not_called()
        self.assertEqual(self.config.read_bytes(), original)

    def test_nonfinite_json_rejected(self):
        for value in (float('nan'), float('inf'), -float('inf')):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    app.write_json(self.config, {'value': value})
                self.assertFalse(self.config.exists())

    def test_failed_json_write_preserves_original(self):
        app.write_json(self.config, self.valid)
        original = self.config.read_bytes()
        with self.assertRaises(ValueError):
            app.write_json(self.config, {'value': float('inf')})
        self.assertEqual(self.config.read_bytes(), original)


class SessionBarrierTests(unittest.TestCase):
    'Verify persistent session barriers without accessing production account data.'

    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.config = self.root / 'settings.json'
        context = patch.multiple(app, ROOT=self.root, CONFIG=self.config, CACHE=self.root / 'last_data.json')
        context.start()
        self.addCleanup(context.stop)
        context = patch.object(app, 'diagnostic')
        context.start()
        self.addCleanup(context.stop)
        self.active = {'dashboard_ref': 'O2PRP.TARIFF.123', 'phone': '420123456789', 'theme': 'light', 'refresh_minutes': 10}
        self.external = {'dashboard_ref': 'O2PRP.TARIFF.456', 'phone': '420987654321', 'theme': 'dark', 'refresh_minutes': 30, 'unknown_setting': 'preserve'}
        self.widget = SimpleNamespace(demo=False, blocked=False, configured=True, fetching=True, values=dict(remaining_gb=50), last_error=True, error_label='old', settings=dict(self.active), timer=Mock(), fetcher=None, update_values=Mock(), show_session_block_warning=Mock())
        # Mirror production runtime defaults.
        self.widget._auth_protection_hold = None
        self.widget._tray_hidden = False
        self.widget._tray_minimized = False
        self.widget._closing = False
        self.widget._fetch_generation = 0
        self.widget._refresh_pending = False
        self.widget._credentials_edit_pending = False
        self.widget._credentials_edit_active = False
        self.widget._invalidate_fetch_generation = lambda: app.Widget._invalidate_fetch_generation(self.widget)
        self.widget._transient_failures = 0
        self.widget._reset_refresh_backoff = lambda: app.Widget._reset_refresh_backoff(self.widget)

    def activate(self, status='ok', reason='selection_changed'):
        app.Widget.activate_session_block(self.widget, reason, status)

    def check_block(self, reason='selection_changed'):
        w = self.widget
        self.assertTrue(w.blocked)
        self.assertFalse(w.configured)
        self.assertFalse(w.fetching)
        self.assertEqual(w.values, {})
        self.assertFalse(w.last_error)
        self.assertEqual(w.error_label, str())
        self.assertIs(w.settings['session_reset_pending'], True)
        self.assertEqual(w.settings['session_block_reason'], reason)
        for key, value in self.active.items():
            self.assertEqual(w.settings[key], value)
        w.timer.stop.assert_called_once()
        w.update_values.assert_called_once()
        w.show_session_block_warning.assert_called_once()

    def check_saved(self, original, reason='selection_changed'):
        saved, status = app.read_json_object(self.config)
        self.assertEqual(status, 'ok')
        self.assertEqual(saved, dict(original, session_reset_pending=True, session_block_reason=reason))

    def test_external_configuration_preserved(self):
        app.write_json(self.config, self.external)
        self.activate()
        self.check_block()
        self.check_saved(self.external)

    def test_missing_configuration(self):
        self.activate('missing')
        self.check_block()
        self.check_saved(self.active)

    def test_invalid_configuration_preserved(self):
        original = b'{invalid'
        self.config.write_bytes(original)
        self.activate('invalid')
        self.check_block()
        self.assertEqual(self.config.read_bytes(), original)

    def test_newly_invalid_configuration_preserved(self):
        original = b'{invalid'
        self.config.write_bytes(original)
        self.activate('ok')
        self.check_block()
        self.assertEqual(self.config.read_bytes(), original)

    def test_existing_barrier_reason_preserved(self):
        saved = dict(self.external, session_reset_pending=True, session_block_reason='credentials_partial')
        app.write_json(self.config, saved)
        self.activate()
        self.check_block('credentials_partial')
        self.check_saved(saved, 'credentials_partial')

    def test_unknown_previous_reason_replaced(self):
        saved = dict(self.external, session_reset_pending=True, session_block_reason='unknown')
        app.write_json(self.config, saved)
        self.activate()
        self.check_block()
        self.check_saved(saved)

    def test_write_failure_preserves_configuration(self):
        app.write_json(self.config, self.external)
        original = self.config.read_bytes()
        with patch.object(app, 'write_json', side_effect=PermissionError):
            self.activate()
        self.check_block('config_write_failed')
        self.assertEqual(self.config.read_bytes(), original)

    def test_demo_isolation(self):
        self.widget.demo = True
        with patch.object(app, 'read_json_object') as read, patch.object(app, 'write_json') as write:
            self.activate()
            read.assert_not_called()
            write.assert_not_called()
        self.assertFalse(self.widget.blocked)
        self.assertEqual(self.widget.settings, self.active)
        self.widget.timer.stop.assert_not_called()
        self.widget.update_values.assert_not_called()
        self.widget.show_session_block_warning.assert_not_called()

    def test_repeated_activation(self):
        app.write_json(self.config, self.external)
        self.activate()
        original = self.config.read_bytes()
        self.activate(reason='credentials_partial')
        self.check_block()
        self.assertEqual(self.config.read_bytes(), original)

    def test_worker_interruption_order(self):
        app.write_json(self.config, self.external)
        worker = Mock()
        worker.isRunning.return_value = True
        self.widget.fetcher = worker
        def verify_interruption():
            self.assertTrue(self.widget.blocked)
            self.assertFalse(self.widget.configured)
            self.assertFalse(self.widget.fetching)
            self.assertEqual(self.widget.values, {})
            self.assertIs(self.widget.settings['session_reset_pending'], True)
            self.widget.timer.stop.assert_called_once()
        worker.requestInterruption.side_effect = verify_interruption
        self.activate()
        worker.requestInterruption.assert_called_once()
        self.check_block()

    def test_finished_worker_not_interrupted(self):
        app.write_json(self.config, self.external)
        self.widget.fetcher = Mock()
        self.widget.fetcher.isRunning.return_value = False
        self.activate()
        self.widget.fetcher.requestInterruption.assert_not_called()
        self.check_block()

    def test_barrier_persisted_before_ui_update(self):
        app.write_json(self.config, self.external)
        def verify_update():
            self.check_saved(self.external)
            self.widget.show_session_block_warning.assert_not_called()
        self.widget.update_values.side_effect = verify_update
        self.activate()
        self.check_block()


class PreferencePersistenceTests(unittest.TestCase):
    'Exercise preference writes together with the production session barrier.'

    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.config = self.root / 'settings.json'
        self.cache = self.root / 'last_data.json'
        context = patch.multiple(app, ROOT=self.root, CONFIG=self.config, CACHE=self.cache)
        context.start()
        self.addCleanup(context.stop)
        self.credentials = self.start_patch('credential_state', return_value='present')
        self.warning = self.start_patch('show_warning')
        self.start_patch('diagnostic')
        self.saved = {'dashboard_ref': 'auto', 'phone': '', 'theme': 'light', 'refresh_minutes': 10}
        self.active = dict(self.saved, theme='dark')
        app.write_json(self.config, self.saved)
        self.widget = SimpleNamespace(demo=False, blocked=False, configured=True, fetching=False, values=dict(remaining_gb=50), last_error=False, error_label=str(), settings=dict(self.active), timer=Mock(), fetcher=None, update_values=Mock(), show_session_block_warning=Mock())
        # Mirror production runtime defaults.
        self.widget._auth_protection_hold = None
        self.widget._tray_hidden = False
        self.widget._tray_minimized = False
        self.widget._closing = False
        self.widget._fetch_generation = 0
        self.widget._refresh_pending = False
        self.widget._invalidate_fetch_generation = lambda: app.Widget._invalidate_fetch_generation(self.widget)
        self.widget.activate_session_block = lambda reason, status: app.Widget.activate_session_block(self.widget, reason, status)
        self.widget._transient_failures = 0
        self.widget._reset_refresh_backoff = lambda: app.Widget._reset_refresh_backoff(self.widget)

    def start_patch(self, name, **kwargs):
        context = patch.object(app, name, **kwargs)
        result = context.start()
        self.addCleanup(context.stop)
        return result

    def persist(self):
        return app.Widget.persist_preferences(self.widget)

    def check_saved(self, expected):
        saved, status = app.read_json_object(self.config)
        self.assertEqual(status, 'ok')
        self.assertEqual(saved, expected)

    def check_block(self, reason):
        self.assertFalse(self.persist())
        self.assertTrue(self.widget.blocked)
        self.assertFalse(self.widget.configured)
        self.assertEqual(self.widget.values, {})
        self.assertIs(self.widget.settings['session_reset_pending'], True)
        self.assertEqual(self.widget.settings['session_block_reason'], reason)
        self.widget.timer.stop.assert_called_once()
        self.widget.update_values.assert_called_once()
        self.widget.show_session_block_warning.assert_called_once()
        self.warning.assert_not_called()

    def test_configured_account_write(self):
        self.assertTrue(self.persist())
        self.check_saved(self.active)
        self.assertFalse(self.widget.blocked)
        self.warning.assert_not_called()

    def test_unconfigured_account_write(self):
        self.credentials.return_value = 'missing'
        self.widget.configured = False
        self.widget.values = {}
        self.assertTrue(self.persist())
        self.check_saved(self.active)
        self.assertFalse(self.widget.blocked)

    def test_first_run_write(self):
        self.credentials.return_value = 'missing'
        self.widget.configured = False
        self.widget.values = {}
        self.config.unlink()
        self.assertTrue(self.persist())
        self.check_saved(self.active)

    def test_active_barrier_prevents_write(self):
        self.widget.blocked = True
        original = self.config.read_bytes()
        with patch.object(app, 'read_json_object') as read, patch.object(app, 'write_json') as write:
            self.assertFalse(self.persist())
            read.assert_not_called()
            write.assert_not_called()
        self.credentials.assert_not_called()
        self.assertEqual(self.config.read_bytes(), original)
        self.widget.show_session_block_warning.assert_not_called()

    def test_disk_barrier_prevents_write(self):
        saved = dict(self.saved, session_reset_pending=True, session_block_reason='reset_pending')
        app.write_json(self.config, saved)
        self.check_block('reset_pending')
        self.check_saved(saved)

    def test_external_reference_preserved(self):
        saved = dict(self.saved, dashboard_ref='O2PRP.TARIFF.456')
        app.write_json(self.config, saved)
        self.check_block('selection_changed')
        self.check_saved(dict(saved, session_reset_pending=True, session_block_reason='selection_changed'))
        self.assertEqual(self.widget.settings['dashboard_ref'], 'auto')

    def test_external_phone_preserved(self):
        saved = dict(self.saved, phone='420987654321')
        app.write_json(self.config, saved)
        self.check_block('selection_changed')
        self.check_saved(dict(saved, session_reset_pending=True, session_block_reason='selection_changed'))
        self.assertEqual(self.widget.settings['phone'], str())

    def test_invalid_configuration_preserved(self):
        original = b'{invalid'
        self.config.write_bytes(original)
        self.check_block('config_invalid')
        self.assertEqual(self.config.read_bytes(), original)

    def test_partial_credentials_block_write(self):
        self.credentials.return_value = 'partial'
        self.check_block('credentials_partial')
        self.check_saved(dict(self.saved, session_reset_pending=True, session_block_reason='credentials_partial'))

    def test_unavailable_credentials_block_write(self):
        self.credentials.return_value = 'unavailable'
        self.check_block('credentials_unavailable')
        self.check_saved(dict(self.saved, session_reset_pending=True, session_block_reason='credentials_unavailable'))

    def test_orphaned_session_blocks_write(self):
        self.credentials.return_value = 'missing'
        self.cache.write_bytes(b'{}')
        self.check_block('orphaned_session')
        self.check_saved(dict(self.saved, session_reset_pending=True, session_block_reason='orphaned_session'))
        self.assertTrue(self.cache.exists())

    def test_ordinary_write_failure_does_not_block(self):
        original = self.config.read_bytes()
        with patch.object(app, 'write_json', side_effect=PermissionError):
            self.assertFalse(self.persist())
        self.assertFalse(self.widget.blocked)
        self.assertTrue(self.widget.configured)
        self.assertEqual(self.widget.values, dict(remaining_gb=50))
        self.assertEqual(self.config.read_bytes(), original)
        self.warning.assert_called_once()
        self.widget.timer.stop.assert_not_called()
        self.widget.show_session_block_warning.assert_not_called()

    def test_demo_write_isolated(self):
        self.widget.demo = True
        with patch.object(app, 'account_artifacts_present', side_effect=AssertionError) as artifacts:
            self.assertTrue(self.persist())
            artifacts.assert_not_called()
        self.credentials.assert_not_called()
        self.check_saved(self.active)
        self.warning.assert_not_called()

    def test_demo_invalid_configuration_preserved(self):
        self.widget.demo = True
        original = b'{invalid'
        self.config.write_bytes(original)
        with patch.object(app, 'write_json') as write:
            self.assertFalse(self.persist())
            write.assert_not_called()
        self.credentials.assert_not_called()
        self.assertFalse(self.widget.blocked)
        self.assertEqual(self.config.read_bytes(), original)
        self.warning.assert_called_once()


class SessionResetTests(unittest.TestCase):
    'Exercise the complete reset lifecycle with isolated account artifacts.'

    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.config = self.root / 'settings.json'
        self.cache = self.root / 'last_data.json'
        self.profile = self.root / 'browser-profile'
        context = patch.multiple(app, ROOT=self.root, CONFIG=self.config, CACHE=self.cache)
        context.start()
        self.addCleanup(context.stop)
        context = patch.object(app, 'credential_state', return_value='missing')
        self.credentials = context.start()
        self.addCleanup(context.stop)
        self.original = {'dashboard_ref': 'O2PRP.TARIFF.123', 'phone': '420123456789', 'theme': 'dark', 'language': 'en', 'paused': True, 'session_reset_pending': False, 'session_block_reason': ''}
        app.write_json(self.config, self.original)
        self.cache.write_bytes(b'{}')
        self.profile.mkdir()
        (self.profile / 'dummy.txt').write_bytes(b'dummy')
        self.widget = SimpleNamespace(demo=False, blocked=False, configured=True, fetching=True, values=dict(remaining_gb=50), last_error=True, error_label='old', settings=dict(self.original), paused=True, timer=Mock(), update_values=Mock())
        # Mirror production runtime defaults.
        self.widget._auth_protection_hold = None
        self.widget._tray_hidden = False
        self.widget._tray_minimized = False
        self.widget._closing = False
        self.widget._fetch_generation = 0
        self.widget._refresh_pending = False
        self.widget._credentials_edit_pending = False
        self.widget._credentials_edit_active = False
        self.widget._invalidate_fetch_generation = lambda: app.Widget._invalidate_fetch_generation(self.widget)
        self.widget.fetcher = None
        self.widget._transient_failures = 0
        self.widget._reset_refresh_backoff = lambda: app.Widget._reset_refresh_backoff(self.widget)

    def begin(self):
        app.Widget.begin_session_reset(self.widget)

    def finish(self, expected):
        app.Widget.finish_session_reset(self.widget, expected)

    def check_barrier(self):
        self.assertTrue(self.widget.blocked)
        self.assertFalse(self.widget.configured)
        self.assertEqual(self.widget.values, {})
        self.assertIs(self.widget.settings['session_reset_pending'], True)
        saved, status = app.read_json_object(self.config)
        self.assertEqual(status, 'ok')
        self.assertIs(saved['session_reset_pending'], True)

    def check_finished(self, configured):
        self.assertFalse(self.widget.blocked)
        self.assertEqual(self.widget.configured, configured)
        self.assertFalse(self.widget.last_error)
        self.assertEqual(self.widget.error_label, str())
        self.assertFalse(self.cache.exists())
        self.assertFalse(self.profile.exists())
        saved, status = app.read_json_object(self.config)
        self.assertEqual(status, 'ok')
        expected = dict(self.original, session_reset_pending=False, session_block_reason=str(), dashboard_ref='auto', phone=str())
        if configured:
            expected['paused'] = False
        self.assertEqual(saved, expected)
        self.assertEqual(self.widget.settings, expected)
        self.assertEqual(self.widget.paused, expected['paused'])

    def test_begin_reset(self):
        self.begin()
        self.check_barrier()
        self.assertFalse(self.widget.fetching)
        self.assertFalse(self.cache.exists())
        self.assertFalse(self.profile.exists())
        self.widget.timer.stop.assert_called_once()
        self.widget.update_values.assert_called_once()

    def test_complete_logout(self):
        self.begin()
        self.finish('missing')
        self.check_finished(False)

    def test_complete_credential_change(self):
        self.begin()
        self.credentials.return_value = 'present'
        self.finish('present')
        self.check_finished(True)

    def test_barrier_before_artifact_removal(self):
        original_unlink = Path.unlink
        def verify_unlink(path, *args, **kwargs):
            if path == self.cache:
                self.check_barrier()
                self.assertTrue(self.profile.exists())
            return original_unlink(path, *args, **kwargs)
        with patch.object(Path, 'unlink', verify_unlink):
            self.begin()
        self.check_barrier()
        self.assertFalse(self.cache.exists())
        self.assertFalse(self.profile.exists())

    def test_initial_write_failure(self):
        original = self.config.read_bytes()
        with patch.object(app, 'write_json', side_effect=PermissionError):
            with self.assertRaises(PermissionError):
                self.begin()
        self.assertTrue(self.widget.blocked)
        self.assertFalse(self.widget.configured)
        self.assertEqual(self.widget.settings['session_block_reason'], 'config_write_failed')
        self.assertEqual(self.config.read_bytes(), original)
        self.assertTrue(self.cache.exists())
        self.assertTrue(self.profile.exists())

    def test_cache_removal_failure(self):
        with patch.object(Path, 'unlink', side_effect=PermissionError):
            with self.assertRaises(PermissionError):
                self.begin()
        self.check_barrier()
        self.assertTrue(self.cache.exists())
        self.assertTrue(self.profile.exists())

    def test_profile_removal_failure(self):
        with patch.object(app.shutil, 'rmtree', side_effect=PermissionError):
            with self.assertRaises(PermissionError):
                self.begin()
        self.check_barrier()
        self.assertFalse(self.cache.exists())
        self.assertTrue(self.profile.exists())

    def test_final_write_failure(self):
        self.begin()
        original = self.config.read_bytes()
        with patch.object(app, 'write_json', side_effect=PermissionError):
            with self.assertRaises(PermissionError):
                self.finish('missing')
        self.check_barrier()
        self.assertEqual(self.config.read_bytes(), original)
        self.assertEqual(self.widget.settings['session_block_reason'], 'config_write_failed')

    def test_partial_credentials_prevent_completion(self):
        self.begin()
        self.credentials.return_value = 'partial'
        with self.assertRaises(RuntimeError):
            self.finish('present')
        self.check_barrier()

    def test_unavailable_credentials_prevent_completion(self):
        self.begin()
        self.credentials.return_value = 'unavailable'
        with self.assertRaises(RuntimeError):
            self.finish('missing')
        self.check_barrier()

    def test_unexpected_credentials_prevent_completion(self):
        self.begin()
        self.credentials.return_value = 'present'
        with self.assertRaises(RuntimeError):
            self.finish('missing')
        self.check_barrier()

    def test_remaining_artifacts_prevent_completion(self):
        self.begin()
        self.cache.write_bytes(b'{}')
        with self.assertRaises(RuntimeError):
            self.finish('missing')
        self.check_barrier()

    def test_completion_without_begin_rejected(self):
        original = self.config.read_bytes()
        with self.assertRaises(RuntimeError):
            self.finish('missing')
        self.assertEqual(self.config.read_bytes(), original)
        self.assertTrue(self.cache.exists())
        self.assertTrue(self.profile.exists())

    def test_demo_reset_isolation(self):
        self.widget.demo = True
        original = self.config.read_bytes()
        self.begin()
        self.finish('missing')
        self.credentials.assert_not_called()
        self.widget.timer.stop.assert_not_called()
        self.widget.update_values.assert_not_called()
        self.assertFalse(self.widget.blocked)
        self.assertEqual(self.config.read_bytes(), original)
        self.assertTrue(self.cache.exists())
        self.assertTrue(self.profile.exists())


class AccountSelectionTests(unittest.TestCase):
    'Verify transactional account selection and persistent session protection.'

    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.config = self.root / 'settings.json'
        self.cache = self.root / 'last_data.json'
        context = patch.multiple(app, ROOT=self.root, CONFIG=self.config, CACHE=self.cache)
        context.start()
        self.addCleanup(context.stop)
        context = patch.object(app, 'credential_state', return_value='present')
        self.credentials = context.start()
        self.addCleanup(context.stop)
        context = patch.object(app, 'diagnostic')
        context.start()
        self.addCleanup(context.stop)
        self.original = {'dashboard_ref': 'O2PRP.TARIFF.123', 'phone': '420123456789', 'theme': 'dark', 'session_reset_pending': False, 'session_block_reason': ''}
        app.write_json(self.config, self.original)
        self.cache.write_bytes(b'{}')
        self.widget = SimpleNamespace(demo=False, blocked=False, configured=True, fetching=False, values=dict(remaining_gb=50), last_error=True, error_label='old', settings=dict(self.original), timer=Mock(), fetcher=None, updated=Mock(), update_values=Mock(), show_session_block_warning=Mock())
        # Mirror production runtime defaults.
        self.widget._auth_protection_hold = None
        self.widget._tray_hidden = False
        self.widget._tray_minimized = False
        self.widget._closing = False
        self.widget._fetch_generation = 0
        self.widget._refresh_pending = False
        self.widget._invalidate_fetch_generation = lambda: app.Widget._invalidate_fetch_generation(self.widget)
        self.widget.activate_session_block = lambda reason, status: app.Widget.activate_session_block(self.widget, reason, status)
        self.widget._transient_failures = 0
        self.widget._reset_refresh_backoff = lambda: app.Widget._reset_refresh_backoff(self.widget)

    def commit(self, ref='auto', phone='420123456789'):
        return app.Widget.commit_account_selection(self.widget, ref, phone)

    def check_saved(self, expected):
        saved, status = app.read_json_object(self.config)
        self.assertEqual(status, 'ok')
        self.assertEqual(saved, expected)

    def check_success(self, ref, phone):
        self.assertTrue(self.commit(ref, phone))
        expected = dict(self.original, dashboard_ref=ref, phone=phone)
        self.check_saved(expected)
        self.assertEqual(self.widget.settings, expected)
        self.assertEqual(self.widget.values, {})
        self.assertFalse(self.widget.last_error)
        self.assertEqual(self.widget.error_label, str())
        self.assertFalse(self.cache.exists())
        self.widget.updated.setToolTip.assert_called_once_with(str())
        self.widget.update_values.assert_called_once()

    def check_unchanged(self, cache_exists=True):
        self.check_saved(self.original)
        self.assertEqual(self.widget.settings, self.original)
        self.assertEqual(self.widget.values, dict(remaining_gb=50))
        self.assertEqual(self.cache.exists(), cache_exists)
        self.assertFalse(self.widget.blocked)
        self.widget.update_values.assert_not_called()

    def check_block(self, reason, saved):
        self.assertFalse(self.commit())
        self.assertTrue(self.widget.blocked)
        self.assertFalse(self.widget.configured)
        self.assertEqual(self.widget.values, {})
        self.assertEqual(self.widget.settings['session_block_reason'], reason)
        self.assertEqual(self.widget.settings['dashboard_ref'], self.original['dashboard_ref'])
        self.check_saved(dict(saved, session_reset_pending=True, session_block_reason=reason))
        self.assertTrue(self.cache.exists())
        self.widget.show_session_block_warning.assert_called_once()

    def test_valid_reference_change(self):
        self.check_success('O2PRP.TARIFF.456', '420123456789')

    def test_valid_phone_change(self):
        self.check_success('auto', '420987654321')

    def test_enable_autodetection(self):
        self.check_success('auto', '420123456789')

    def test_invalid_reference_rejected(self):
        self.assertFalse(self.commit('invalid'))
        self.check_unchanged()

    def test_invalid_phone_rejected(self):
        self.assertFalse(self.commit('auto', '123'))
        self.check_unchanged()

    def test_demo_rejected(self):
        self.widget.demo = True
        self.assertFalse(self.commit())
        self.check_unchanged()
        self.credentials.assert_not_called()

    def test_blocked_session_rejected(self):
        self.widget.blocked = True
        original = self.config.read_bytes()
        self.assertFalse(self.commit())
        self.assertEqual(self.config.read_bytes(), original)
        self.assertTrue(self.cache.exists())
        self.credentials.assert_not_called()
        self.widget.update_values.assert_not_called()

    def test_running_worker_rejected(self):
        self.widget.fetcher = Mock()
        self.widget.fetcher.isRunning.return_value = True
        self.assertFalse(self.commit())
        self.check_unchanged()
        self.credentials.assert_not_called()

    def test_external_selection_change(self):
        saved = dict(self.original, dashboard_ref='O2PRP.TARIFF.789')
        app.write_json(self.config, saved)
        self.check_block('selection_changed', saved)

    def test_existing_disk_barrier(self):
        saved = dict(self.original, session_reset_pending=True, session_block_reason='reset_pending')
        app.write_json(self.config, saved)
        self.check_block('reset_pending', saved)

    def test_unavailable_credentials(self):
        self.credentials.return_value = 'unavailable'
        self.check_block('credentials_unavailable', self.original)

    def test_cache_removal_failure(self):
        with patch.object(Path, 'unlink', side_effect=PermissionError):
            self.assertFalse(self.commit())
        self.check_unchanged()

    def test_configuration_write_failure(self):
        with patch.object(app, 'write_json', side_effect=PermissionError):
            self.assertFalse(self.commit())
        self.check_unchanged(cache_exists=False)

    def test_cache_removed_before_selection_commit(self):
        original_write = app.write_json
        def verify_write(path, data):
            self.assertFalse(self.cache.exists())
            self.assertEqual(self.widget.settings, self.original)
            self.assertEqual(self.widget.values, dict(remaining_gb=50))
            return original_write(path, data)
        with patch.object(app, 'write_json', side_effect=verify_write):
            self.check_success('auto', '420987654321')


class WorkerResultTests(unittest.TestCase):
    'Validate incoming worker data before updating the widget or its cache.'

    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.cache = self.root / 'last_data.json'
        context = patch.multiple(app, ROOT=self.root, CONFIG=self.root / 'settings.json', CACHE=self.cache)
        context.start()
        self.addCleanup(context.stop)
        context = patch.object(app, 'diagnostic')
        context.start()
        self.addCleanup(context.stop)
        self.data = {'remaining_gb': 50, 'total_gb': 100, 'credit': 200, 'expiry': '31.12.2026', 'updated_at': '2026-12-01T12:00:00+00:00', 'dashboard_ref': 'O2PRP.TARIFF.123', 'phone': '420123456789'}
        self.previous = dict(self.data, remaining_gb=60)
        app.write_json(self.cache, self.previous)
        self.widget = SimpleNamespace(demo=False, blocked=False, paused=False, configured=True, fetching=True, last_error=True, error_label='old', values=dict(self.previous), settings=dict(dashboard_ref='auto', phone='420123456789'), updated=Mock(), update_values=Mock(), set_error=Mock())
        # Mirror production runtime defaults.
        self.widget._auth_protection_hold = None
        self.widget._tray_hidden = False
        self.widget._tray_minimized = False
        self.widget._transient_failures = 0
        self.widget._reset_refresh_backoff = lambda: app.Widget._reset_refresh_backoff(self.widget)

    def receive(self, data):
        app.Widget.got_result(self.widget, data)

    def check_rejected(self, data, error='invalid_data'):
        original = self.cache.read_bytes()
        self.receive(data)
        self.assertEqual(self.widget.values, self.previous)
        self.assertEqual(self.cache.read_bytes(), original)
        self.widget.set_error.assert_called_once_with(error)
        self.widget.update_values.assert_not_called()

    def check_ignored(self):
        original = self.cache.read_bytes()
        self.receive(self.data)
        self.assertEqual(self.widget.values, self.previous)
        self.assertEqual(self.cache.read_bytes(), original)
        self.widget.set_error.assert_not_called()
        self.widget.update_values.assert_not_called()

    def check_accepted(self, data=None, *, total=100, remaining=50,
                       reported=200):
        # Legacy unclassified credit must remain independently reported.
        self.receive(self.data if data is None else data)
        saved, status = app.read_json_object(self.cache)
        self.assertEqual(status, 'ok')
        self.assertEqual(saved, self.widget.values)
        for key in ('dashboard_ref', 'phone', 'updated_at', 'expiry'):
            self.assertEqual(saved[key], self.data[key])
        self.assertEqual(saved['remaining_gb'], remaining)
        self.assertEqual(saved['total_gb'], total)
        self.assertIsNone(saved['credit'])
        self.assertIsNone(saved['bonus_credit'])
        self.assertEqual(saved['credit_reported'], reported)
        self.assertFalse(self.widget.fetching)
        self.assertFalse(self.widget.last_error)
        self.assertEqual(self.widget.error_label, str())
        self.widget.set_error.assert_not_called()
        self.widget.update_values.assert_called_once()

    def test_valid_auto_result(self):
        self.check_accepted()

    def test_valid_explicit_result(self):
        self.widget.settings['dashboard_ref'] = self.data['dashboard_ref']
        self.check_accepted()

    def test_demo_result_ignored(self):
        self.widget.demo = True
        self.check_ignored()

    def test_blocked_result_ignored(self):
        self.widget.blocked = True
        self.check_ignored()

    def test_paused_result_ignored(self):
        self.widget.paused = True
        self.check_ignored()

    def test_unconfigured_result_ignored(self):
        self.widget.configured = False
        self.check_ignored()

    def test_invalid_root_rejected(self):
        self.check_rejected([])

    def test_invalid_total_rejected(self):
        # Invalid total must not discard valid remaining data.
        self.check_accepted(dict(self.data, total_gb=0), total=None)

    def test_invalid_remaining_rejected(self):
        # Contradictory allowance values invalidate both fields.
        self.check_accepted(
            dict(self.data, remaining_gb=101),
            total=None, remaining=None,
        )

    def test_nonfinite_credit_rejected(self):
        # Non-finite credit must not discard valid allowance data.
        self.check_accepted(
            dict(self.data, credit=float('inf')),
            reported=None,
        )

    def test_invalid_timestamp_rejected(self):
        self.check_rejected(dict(self.data, updated_at='invalid'))

    def test_reference_mismatch_rejected(self):
        self.widget.settings['dashboard_ref'] = 'O2PRP.TARIFF.456'
        self.check_rejected(self.data, 'invalid_data')

    def test_phone_mismatch_rejected(self):
        self.check_rejected(dict(self.data, phone='420987654321'), 'invalid_data')

    def test_cache_write_failure(self):
        original = self.cache.read_bytes()
        with patch.object(app, 'write_json', side_effect=PermissionError):
            self.receive(self.data)
        self.assertEqual(self.cache.read_bytes(), original)
        self.assertEqual(self.widget.values['remaining_gb'], 50)
        self.widget.update_values.assert_called_once()
        self.widget.set_error.assert_called_once_with('other')


class RefreshAuthorizationTests(unittest.TestCase):
    'Verify that refresh workers start only for an authorized account.'

    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.config = self.root / 'settings.json'
        self.cache = self.root / 'last_data.json'
        context = patch.multiple(app, ROOT=self.root, CONFIG=self.config, CACHE=self.cache)
        context.start()
        self.addCleanup(context.stop)
        self.credentials = self.start_patch('credential_state', return_value='present')
        self.factory = self.start_patch('FetchThread')
        self.start_patch('diagnostic')
        self.saved = {'dashboard_ref': 'auto', 'phone': '', 'session_reset_pending': False, 'session_block_reason': ''}
        app.write_json(self.config, self.saved)
        self.widget = SimpleNamespace(demo=False, blocked=False, paused=False, configured=True, fetching=False, values=dict(remaining_gb=50), last_error=False, error_label=str(), settings=dict(self.saved), timer=Mock(), fetcher=None, show_browser=False, update_status=Mock(), update_values=Mock(), show_session_block_warning=Mock(), got_result=Mock(), set_error=Mock(), fetch_finished=Mock())
        # Mirror production runtime defaults.
        self.widget._auth_protection_hold = None
        self.widget._tray_hidden = False
        self.widget._tray_minimized = False
        self.widget._closing = False
        self.widget._fetch_generation = 0
        self.widget._refresh_pending = False
        self.widget._credentials_edit_pending = False
        self.widget._credentials_edit_active = False
        self.widget._invalidate_fetch_generation = lambda: app.Widget._invalidate_fetch_generation(self.widget)
        self.widget._next_fetch_generation = lambda: app.Widget._next_fetch_generation(self.widget)
        self.widget._receive_fetch_result = Mock()
        self.widget._receive_fetch_error = Mock()
        self.widget.activate_session_block = lambda reason, status: app.Widget.activate_session_block(self.widget, reason, status)
        self.widget.check_session_before_refresh = lambda: app.Widget.check_session_before_refresh(self.widget)
        self.widget._transient_failures = 0
        self.widget._reset_refresh_backoff = lambda: app.Widget._reset_refresh_backoff(self.widget)

    def start_patch(self, name, **kwargs):
        context = patch.object(app, name, **kwargs)
        result = context.start()
        self.addCleanup(context.stop)
        return result

    def refresh(self):
        app.Widget.refresh(self.widget)

    def check_started(self, ref, phone):
        self.refresh()
        self.factory.assert_called_once_with(ref, False, phone, self.widget, generation=1)
        worker = self.factory.return_value
        self.assertIs(self.widget.fetcher, worker)
        self.assertTrue(self.widget.fetching)
        worker.result.connect.assert_called_once_with(self.widget._receive_fetch_result, app.Qt.ConnectionType.QueuedConnection)
        worker.error.connect.assert_called_once_with(self.widget._receive_fetch_error, app.Qt.ConnectionType.QueuedConnection)
        worker.finished.connect.assert_called_once_with(self.widget.fetch_finished, app.Qt.ConnectionType.QueuedConnection)
        worker.start.assert_called_once()

    def check_blocked(self, reason):
        self.refresh()
        self.factory.assert_not_called()
        self.assertTrue(self.widget.blocked)
        self.assertFalse(self.widget.configured)
        self.assertEqual(self.widget.values, {})
        self.assertEqual(self.widget.settings['session_block_reason'], reason)
        self.widget.show_session_block_warning.assert_called_once()

    def test_authorized_auto_refresh(self):
        self.check_started('auto', str())

    def test_authorized_explicit_refresh(self):
        saved = dict(self.saved, dashboard_ref='O2PRP.TARIFF.123', phone='420123456789')
        app.write_json(self.config, saved)
        self.widget.settings = dict(saved)
        self.check_started(saved['dashboard_ref'], saved['phone'])

    def test_demo_refresh_ignored(self):
        self.widget.demo = True
        self.refresh()
        self.factory.assert_not_called()
        self.credentials.assert_not_called()

    def test_paused_refresh_ignored(self):
        self.widget.paused = True
        self.refresh()
        self.factory.assert_not_called()
        self.credentials.assert_not_called()

    def test_running_worker_prevents_refresh(self):
        self.widget.fetcher = Mock()
        self.widget.fetcher.isRunning.return_value = True
        self.refresh()
        self.factory.assert_not_called()
        self.credentials.assert_not_called()

    def test_blocked_refresh_ignored(self):
        self.widget.blocked = True
        self.refresh()
        self.factory.assert_not_called()
        self.credentials.assert_not_called()

    def test_clean_unconfigured_refresh(self):
        self.credentials.return_value = 'missing'
        self.refresh()
        self.factory.assert_not_called()
        self.assertFalse(self.widget.configured)
        self.assertFalse(self.widget.blocked)
        self.assertEqual(self.widget.values, {})
        self.widget.timer.stop.assert_called_once()

    def test_external_selection_blocks_refresh(self):
        app.write_json(self.config, dict(self.saved, dashboard_ref='O2PRP.TARIFF.456'))
        self.check_blocked('selection_changed')

    def test_unavailable_credentials_block_refresh(self):
        self.credentials.return_value = 'unavailable'
        self.check_blocked('credentials_unavailable')


class UninstallCleanupTests(unittest.TestCase):
    'Verify uninstall cleanup without touching real credentials or user files.'

    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name) / 'account'
        self.root.mkdir()
        self.config = self.root / 'settings.json'
        self.cache = self.root / 'last_data.json'
        self.profile = self.root / 'browser-profile'
        context = patch.multiple(app, ROOT=self.root, CONFIG=self.config, CACHE=self.cache)
        context.start()
        self.addCleanup(context.stop)
        # Simulate the Windows uninstall contract on every host.
        platform_context = patch.object(
            app, 'sys', Mock(wraps=app.sys, platform='win32')
        )
        platform_context.start()
        self.addCleanup(platform_context.stop)
        self.release = Mock()
        self.lock = self.start_patch('acquire_single_instance', return_value=self.release)
        self.startup = self.start_patch('set_windows_startup')
        self.registration = self.start_patch('setup_registration', return_value=('owned',))
        def change(previous, enabled):
            self.startup(enabled)
            self.registration.return_value = ()
            return ()
        self.start_patch('change_registration', side_effect=change)
        self.clear = self.start_patch('clear_credentials')
        self.credentials = self.start_patch('credential_state', return_value='missing')
        self.start_patch('initial_language', return_value='cs')
        self.preferences = {'language': 'en', 'theme': 'dark', 'widget_scale': 125, 'refresh_minutes': 30}
        self.original = dict(self.preferences, dashboard_ref='O2PRP.TARIFF.123', phone='420123456789')
        app.write_json(self.config, self.original)
        self.cache.write_bytes(b'{}')
        self.profile.mkdir()
        (self.profile / 'dummy.txt').write_bytes(b'dummy')

    def start_patch(self, name, **kwargs):
        context = patch.object(app, name, **kwargs)
        result = context.start()
        self.addCleanup(context.stop)
        return result

    def cleanup(self, keep=False):
        return app.uninstall_cleanup(keep)

    def check_barrier(self):
        saved, status = app.read_json_object(self.config)
        self.assertEqual(status, 'ok')
        self.assertIs(saved['session_reset_pending'], True)
        self.assertEqual(saved['session_block_reason'], 'reset_pending')
        self.release.assert_called_once()

    def test_complete_cleanup(self):
        self.assertEqual(self.cleanup(), 0)
        self.assertFalse(self.root.exists())
        self.startup.assert_called_once_with(False)
        self.clear.assert_called_once()
        self.release.assert_called_once()

    def test_keep_preferences(self):
        self.assertEqual(self.cleanup(True), 0)
        saved, status = app.read_json_object(self.config)
        self.assertEqual(status, 'ok')
        self.assertEqual(
            saved, dict(self.preferences, hide_widget=False, retained_autostart=True)
        )
        self.assertEqual(list(self.root.iterdir()), [self.config])
        self.release.assert_called_once()

    def test_retained_position_and_retry(self):
        app.write_json(self.config, dict(self.original, x=-100, y=200))
        self.clear.side_effect = RuntimeError('synthetic')
        self.assertEqual(self.cleanup(True), 1)
        self.clear.side_effect = None
        self.assertEqual(self.cleanup(True), 0)
        saved, status = app.read_json_object(self.config)
        self.assertEqual(status, 'ok')
        self.assertEqual(saved, dict(self.preferences, hide_widget=False,
                                     x=-100, y=200, retained_autostart=True))
        self.startup.assert_called_once_with(False)

    def test_unknown_registration_blocks_cleanup(self):
        self.registration.return_value = None
        self.assertEqual(self.cleanup(True), 1)
        self.check_barrier()
        self.clear.assert_not_called()
        self.startup.assert_not_called()

    def test_disabled_registration_and_invalid_position(self):
        self.registration.return_value = ()
        app.write_json(self.config, dict(self.original, x=100, y=True))
        self.assertEqual(self.cleanup(True), 0)
        saved, status = app.read_json_object(self.config)
        self.assertEqual(saved, dict(self.preferences, hide_widget=False,
                                     retained_autostart=False))
        self.startup.assert_not_called()

    def test_invalid_configuration_cleanup(self):
        self.config.write_bytes(b'{invalid')
        self.assertEqual(self.cleanup(), 0)
        self.assertFalse(self.root.exists())
        self.release.assert_called_once()

    def test_initial_write_failure(self):
        original = self.config.read_bytes()
        with patch.object(app, 'write_json', side_effect=PermissionError):
            self.assertEqual(self.cleanup(), 1)
        self.assertEqual(self.config.read_bytes(), original)
        self.assertTrue(self.cache.exists())
        self.assertTrue(self.profile.exists())
        self.clear.assert_not_called()
        self.startup.assert_not_called()
        self.release.assert_called_once()

    def test_startup_removal_failure(self):
        self.startup.side_effect = PermissionError
        self.assertEqual(self.cleanup(), 1)
        self.check_barrier()
        self.clear.assert_not_called()
        self.assertTrue(self.cache.exists())

    def test_credential_removal_failure(self):
        self.clear.side_effect = RuntimeError
        self.assertEqual(self.cleanup(), 1)
        self.check_barrier()
        self.assertTrue(self.cache.exists())
        self.assertTrue(self.profile.exists())

    def test_credential_verification_failure(self):
        self.credentials.return_value = 'partial'
        self.assertEqual(self.cleanup(), 1)
        self.check_barrier()
        self.assertTrue(self.cache.exists())
        self.assertTrue(self.profile.exists())

    def test_profile_removal_failure(self):
        with patch.object(app.shutil, 'rmtree', side_effect=PermissionError):
            self.assertEqual(self.cleanup(), 1)
        self.check_barrier()
        self.assertTrue(self.profile.exists())

    def test_remaining_artifacts_prevent_completion(self):
        with patch.object(app, 'account_artifacts_present', return_value=True):
            self.assertEqual(self.cleanup(), 1)
        self.check_barrier()

    def test_final_preference_write_failure(self):
        original_write = app.write_json
        def verify_write(path, data):
            if data.get('session_reset_pending') is not True:
                raise PermissionError()
            return original_write(path, data)
        with patch.object(app, 'write_json', side_effect=verify_write):
            self.assertEqual(self.cleanup(True), 1)
        self.check_barrier()
        self.assertFalse(self.cache.exists())
        self.assertFalse(self.profile.exists())

    def test_busy_instance(self):
        self.lock.return_value = None
        original = self.config.read_bytes()
        self.assertEqual(self.cleanup(), 2)
        self.assertEqual(self.config.read_bytes(), original)
        self.clear.assert_not_called()
        self.release.assert_not_called()

    def test_unsupported_platform(self):
        with patch.object(app.sys, 'platform', 'darwin'):
            self.assertEqual(self.cleanup(), 1)
        self.lock.assert_not_called()
        self.clear.assert_not_called()
        self.assertTrue(self.cache.exists())


class SessionLifecycleTests(unittest.TestCase):
    'Verify cooperation between persistent barriers and account lifecycle operations.'

    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.config = self.root / 'settings.json'
        self.cache = self.root / 'last_data.json'
        context = patch.multiple(app, ROOT=self.root, CONFIG=self.config, CACHE=self.cache)
        context.start()
        self.addCleanup(context.stop)
        self.credentials = self.start_patch('credential_state', return_value='present')
        self.start_patch('initial_language', return_value='cs')
        self.start_patch('diagnostic')
        self.factory = self.start_patch('FetchThread')
        self.original = {'dashboard_ref': 'auto', 'phone': '', 'theme': 'dark', 'paused': False, 'session_reset_pending': False, 'session_block_reason': ''}
        app.write_json(self.config, self.original)
        self.widget = SimpleNamespace(demo=False, blocked=False, configured=True, fetching=False, paused=False, values=dict(remaining_gb=50), last_error=False, error_label=str(), settings=dict(self.original), timer=Mock(), fetcher=None, update_values=Mock(), update_status=Mock(), show_session_block_warning=Mock(), show_browser=False, updated=Mock(), set_error=Mock(), got_result=Mock(), fetch_finished=Mock())
        # Mirror production runtime defaults.
        self.widget._auth_protection_hold = None
        self.widget._tray_hidden = False
        self.widget._tray_minimized = False
        self.widget._closing = False
        self.widget._fetch_generation = 0
        self.widget._refresh_pending = False
        self.widget._credentials_edit_pending = False
        self.widget._credentials_edit_active = False
        self.widget._invalidate_fetch_generation = lambda: app.Widget._invalidate_fetch_generation(self.widget)
        self.widget._next_fetch_generation = lambda: app.Widget._next_fetch_generation(self.widget)
        self.widget._receive_fetch_result = Mock()
        self.widget._receive_fetch_error = Mock()
        self.widget.activate_session_block = lambda reason, status: app.Widget.activate_session_block(self.widget, reason, status)
        self.widget.check_session_before_refresh = lambda: app.Widget.check_session_before_refresh(self.widget)
        self.widget._transient_failures = 0
        self.widget._reset_refresh_backoff = lambda: app.Widget._reset_refresh_backoff(self.widget)

    def start_patch(self, name, **kwargs):
        context = patch.object(app, name, **kwargs)
        result = context.start()
        self.addCleanup(context.stop)
        return result

    def block(self):
        app.Widget.activate_session_block(self.widget, 'selection_changed', 'ok')

    def test_barrier_survives_reload(self):
        self.block()
        loaded = app.load_session_settings()
        self.assertIs(loaded['session_reset_pending'], True)
        self.assertEqual(loaded['session_block_reason'], 'selection_changed')

    def test_barrier_prevents_preferences_and_refresh(self):
        self.block()
        original = self.config.read_bytes()
        self.assertFalse(app.Widget.persist_preferences(self.widget))
        app.Widget.refresh(self.widget)
        self.factory.assert_not_called()
        self.assertEqual(self.config.read_bytes(), original)

    def test_barrier_rejects_late_result(self):
        self.block()
        app.Widget.got_result(self.widget, dict(remaining_gb=99))
        self.assertEqual(self.widget.values, {})
        self.assertFalse(self.cache.exists())
        self.widget.set_error.assert_not_called()

    def test_reset_clears_persistent_barrier(self):
        self.block()
        app.Widget.begin_session_reset(self.widget)
        self.credentials.return_value = 'missing'
        app.Widget.finish_session_reset(self.widget, 'missing')
        loaded = app.load_session_settings()
        self.assertFalse(self.widget.blocked)
        self.assertFalse(self.widget.configured)
        self.assertIs(loaded['session_reset_pending'], False)
        self.assertEqual(loaded['session_block_reason'], str())

    def test_reauthentication_restores_refresh(self):
        self.block()
        app.Widget.begin_session_reset(self.widget)
        app.Widget.finish_session_reset(self.widget, 'present')
        self.assertFalse(self.widget.blocked)
        app.Widget.refresh(self.widget)
        self.factory.assert_called_once_with('auto', False, str(), self.widget, generation=3)
        self.factory.return_value.start.assert_called_once()


if __name__ == '__main__':
    unittest.main(verbosity=2)
