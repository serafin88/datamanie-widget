'Regression tests for the dependency-free data validation module.'
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from data_validation import read_json_object, validate_settings, validate_session_settings, SESSION_BLOCK_REASONS, validate_account_data, validate_refresh_session, validate_session_write


class JsonReadingTests(unittest.TestCase):
    'Exercise real JSON reads without accessing application files.'

    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / 'settings.json'

    def check_payload(self, payload, expected, status):
        self.path.write_bytes(payload)
        self.assertEqual(read_json_object(self.path), (expected, status))

    def test_valid_object(self):
        self.check_payload(b'{"x":1}', {'x': 1}, 'ok')

    def test_empty_object(self):
        self.check_payload(b'{}', {}, 'ok')

    def test_unicode_object(self):
        self.check_payload(b'{"x":"\xc4\x8d"}', {'x': '\u010d'}, 'ok')

    def test_empty_file(self):
        self.check_payload(b'', {}, 'invalid')

    def test_malformed_json(self):
        self.check_payload(b'{', {}, 'invalid')

    def test_array_root(self):
        self.check_payload(b'[]', {}, 'invalid')

    def test_numeric_root(self):
        self.check_payload(b'123', {}, 'invalid')

    def test_string_root(self):
        self.check_payload(b'"text"', {}, 'invalid')

    def test_boolean_root(self):
        self.check_payload(b'true', {}, 'invalid')

    def test_null_root(self):
        self.check_payload(b'null', {}, 'invalid')

    def test_duplicate_keys(self):
        self.check_payload(b'{"x":1,"x":2}', {}, 'invalid')

    def test_nested_duplicate_keys(self):
        self.check_payload(b'{"a":{"x":1,"x":2}}', {}, 'invalid')

    def test_nan_constant(self):
        self.check_payload(b'{"x":NaN}', {}, 'invalid')

    def test_positive_infinity(self):
        self.check_payload(b'{"x":Infinity}', {}, 'invalid')

    def test_negative_infinity(self):
        self.check_payload(b'{"x":-Infinity}', {}, 'invalid')

    def test_invalid_utf8(self):
        self.check_payload(b'\xff\xfe', {}, 'invalid')

    def test_missing_file(self):
        self.assertEqual(read_json_object(self.path), ({}, 'missing'))

    def test_directory_instead_of_file(self):
        self.path.mkdir()
        self.assertEqual(read_json_object(self.path), ({}, 'invalid'))


class SettingsValidationTests(unittest.TestCase):
    'Verify preference normalization and fail-closed account selectors.'

    def test_default_settings(self):
        self.assertEqual(validate_settings({}, 'ok'), {'language': 'cs', 'theme': 'light', 'widget_scale': 100, 'refresh_minutes': 15, 'paused': False, 'diagnostics_enabled': False, 'welcome_seen': False, 'hide_widget': False, 'x': None, 'y': None, 'dashboard_ref': 'auto', 'phone': '', 'session_reset_pending': False})

    def test_missing_settings(self):
        self.assertEqual(validate_settings({}, 'missing')['session_reset_pending'], False)

    def test_invalid_settings(self):
        self.assertEqual(validate_settings({}, 'invalid')['session_reset_pending'], True)

    def test_unknown_status(self):
        self.assertEqual(validate_settings({}, 'unknown')['session_reset_pending'], True)

    def test_non_object_settings(self):
        self.assertEqual(validate_settings([], 'ok')['session_reset_pending'], True)

    def test_initial_language(self):
        self.assertEqual(validate_settings({}, 'ok', 'en')['language'], 'en')

    def test_invalid_language(self):
        for value in ['de', None, [], True]:
            with self.subTest(value=value):
                self.assertEqual(validate_settings({'language': value}, 'ok')['language'], 'cs')

    def test_valid_theme(self):
        for value in ['light', 'dark']:
            with self.subTest(value=value):
                self.assertEqual(validate_settings({'theme': value}, 'ok')['theme'], value)

    def test_invalid_theme(self):
        for value in ['blue', None, [], True]:
            with self.subTest(value=value):
                self.assertEqual(validate_settings({'theme': value}, 'ok')['theme'], 'light')

    def test_valid_scale(self):
        for value in [50, 75, 100, 125, 150, 175, 200]:
            with self.subTest(value=value):
                self.assertEqual(validate_settings({'widget_scale': value}, 'ok')['widget_scale'], value)

    def test_invalid_scale(self):
        for value in [True, False, 100.0, '100', 0, 250, None]:
            with self.subTest(value=value):
                self.assertEqual(validate_settings({'widget_scale': value}, 'ok')['widget_scale'], 100)

    def test_valid_interval(self):
        for value in [15, 30, 60]:
            with self.subTest(value=value):
                self.assertEqual(validate_settings({'refresh_minutes': value}, 'ok')['refresh_minutes'], value)

    def test_invalid_interval(self):
        for value in [True, False, 15.0, '15', 0, 5, 10, 120, None]:
            with self.subTest(value=value):
                self.assertEqual(validate_settings({'refresh_minutes': value}, 'ok')['refresh_minutes'], 15)

    def test_valid_boolean_preferences(self):
        for key in ['paused', 'diagnostics_enabled', 'welcome_seen', 'hide_widget']:
            for value in (True, False):
                with self.subTest(key=key,value=value):
                    self.assertIs(validate_settings({key:value}, 'ok')[key], value)

    def test_invalid_paused(self):
        for value in [0, 1, 'false', None, []]:
            with self.subTest(value=value):
                self.assertEqual(validate_settings({'paused': value}, 'ok')['paused'], True)

    def test_invalid_diagnostics(self):
        for value in [0, 1, 'true', None, []]:
            with self.subTest(value=value):
                self.assertEqual(validate_settings({'diagnostics_enabled': value}, 'ok')['diagnostics_enabled'], False)

    def test_invalid_welcome_seen(self):
        for value in [0, 1, 'true', None, []]:
            with self.subTest(value=value):
                self.assertEqual(validate_settings({'welcome_seen': value}, 'ok')['welcome_seen'], False)

    def test_valid_coordinates(self):
        self.assertEqual(validate_settings({'x': -100, 'y': 200}, 'ok')['x'], -100)
        self.assertEqual(validate_settings({'x': -100, 'y': 200}, 'ok')['y'], 200)

    def test_coordinate_boundaries(self):
        self.assertEqual(validate_settings({'x': -2147483648, 'y': 2147483647}, 'ok')['x'], -2147483648)
        self.assertEqual(validate_settings({'x': -2147483648, 'y': 2147483647}, 'ok')['y'], 2147483647)

    def test_incomplete_coordinates(self):
        self.assertEqual(validate_settings({'x': 100}, 'ok')['x'], None)
        self.assertEqual(validate_settings({'y': 100}, 'ok')['y'], None)

    def test_invalid_coordinates(self):
        for x,y in [(True, 1), (1, False), (1.0, 2), (2147483648, 0), (0, -2147483649), ('10', 20)]:
            with self.subTest(x=x,y=y):
                result=validate_settings(dict(x=x,y=y), 'ok')
                self.assertEqual((result['x'],result['y']), (None,None))

    def test_reset_pending(self):
        self.assertEqual(validate_settings({'session_reset_pending': True}, 'ok')['session_reset_pending'], True)

    def test_reset_not_pending(self):
        self.assertEqual(validate_settings({'session_reset_pending': False}, 'ok')['session_reset_pending'], False)

    def test_invalid_reset_flag(self):
        for value in [0, 1, None, 'false', []]:
            with self.subTest(value=value):
                self.assertEqual(validate_settings({'session_reset_pending': value}, 'ok')['session_reset_pending'], True)

    def test_valid_dashboard_reference(self):
        for value in ['auto', 'O2PRP.TARIFF.123']:
            with self.subTest(value=value):
                self.assertEqual(validate_settings({'dashboard_ref': value}, 'ok')['dashboard_ref'], value)

    def test_invalid_dashboard_reference(self):
        for value in ['', 'AUTO', 'O2PRP.TARIFF.X', 'O2PRP.TARIFF.123x', None, 123, []]:
            with self.subTest(value=value):
                result=validate_settings(dict(dashboard_ref=value), 'ok')
                self.assertEqual(result['dashboard_ref'], 'auto')
                self.assertIs(result['session_reset_pending'], True)

    def test_valid_phone(self):
        for value in ['', '420123456789']:
            with self.subTest(value=value):
                self.assertEqual(validate_settings({'phone': value}, 'ok')['phone'], value)

    def test_invalid_phone(self):
        for value in ['123456789', '+420123456789', '42012345678', '4201234567890', '42012345678x', None, 123, []]:
            with self.subTest(value=value):
                result=validate_settings(dict(phone=value), 'ok')
                self.assertEqual(result['phone'], '')
                self.assertIs(result['session_reset_pending'], True)

    def test_unknown_keys_removed(self):
        self.assertEqual(validate_settings({'password': 'dummy', 'unknown': True}, 'ok'), {'language': 'cs', 'theme': 'light', 'widget_scale': 100, 'refresh_minutes': 15, 'paused': False, 'diagnostics_enabled': False, 'welcome_seen': False, 'hide_widget': False, 'x': None, 'y': None, 'dashboard_ref': 'auto', 'phone': '', 'session_reset_pending': False})

    def test_input_not_modified(self):
        data = {'theme': 'dark', 'dashboard_ref': 'invalid', 'phone': None, 'unknown': [1, 2]}
        expected = {'theme': 'dark', 'dashboard_ref': 'invalid', 'phone': None, 'unknown': [1, 2]}
        validate_settings(data, 'ok')
        self.assertEqual(data, expected)


class SessionSettingsTests(unittest.TestCase):
    'Verify fail-closed session validation and persistent block reasons.'

    def check_session(self, data, status, credentials, artifacts, reason):
        result = validate_session_settings(data, status, credentials, artifacts)
        self.assertIs(result['session_reset_pending'], bool(reason))
        self.assertEqual(result['session_block_reason'], reason)
        return result

    def test_first_run(self):
        self.check_session({}, 'missing', 'missing', False, '')

    def test_clean_unconfigured(self):
        self.check_session({'dashboard_ref': 'auto', 'phone': ''}, 'ok', 'missing', False, '')

    def test_configured_account(self):
        self.check_session({'dashboard_ref': 'auto', 'phone': ''}, 'ok', 'present', False, '')

    def test_configured_with_artifacts(self):
        self.check_session({'dashboard_ref': 'auto', 'phone': ''}, 'ok', 'present', True, '')

    def test_explicit_selection(self):
        self.check_session({'dashboard_ref': 'O2PRP.TARIFF.123', 'phone': '420123456789'}, 'ok', 'present', True, '')

    def test_missing_config_with_credentials(self):
        self.check_session({}, 'missing', 'present', False, 'config_missing')

    def test_missing_config_with_artifacts(self):
        self.check_session({}, 'missing', 'missing', True, 'config_missing')

    def test_invalid_config(self):
        self.check_session({'dashboard_ref': 'auto', 'phone': ''}, 'invalid', 'present', True, 'config_invalid')

    def test_non_object_config(self):
        self.check_session([], 'ok', 'present', True, 'config_invalid')

    def test_incomplete_config(self):
        for data in [{}, {'phone': ''}, {'dashboard_ref': 'auto'}]:
            with self.subTest(data=data):
                self.check_session(data, 'ok', 'present', True, 'config_incomplete')

    def test_invalid_reference(self):
        self.check_session({'dashboard_ref': 'invalid', 'phone': ''}, 'ok', 'present', True, 'selector_invalid')

    def test_invalid_phone(self):
        self.check_session({'dashboard_ref': 'auto', 'phone': 'invalid'}, 'ok', 'present', True, 'selector_invalid')

    def test_partial_credentials(self):
        self.check_session({'dashboard_ref': 'auto', 'phone': ''}, 'ok', 'partial', False, 'credentials_partial')

    def test_unavailable_credentials(self):
        self.check_session({'dashboard_ref': 'auto', 'phone': ''}, 'ok', 'unavailable', False, 'credentials_unavailable')

    def test_unknown_credential_state(self):
        self.check_session({'dashboard_ref': 'auto', 'phone': ''}, 'ok', 'unknown', False, 'credentials_unavailable')

    def test_orphaned_artifacts(self):
        self.check_session({'dashboard_ref': 'auto', 'phone': ''}, 'ok', 'missing', True, 'orphaned_session')

    def test_pending_reset(self):
        self.check_session({'dashboard_ref': 'auto', 'phone': '', 'session_reset_pending': True}, 'ok', 'present', False, 'reset_pending')

    def test_invalid_reset_flag(self):
        for flag in [None, 0, 1, 'false', []]:
            with self.subTest(flag=flag):
                self.check_session(dict({'dashboard_ref': 'auto', 'phone': ''},session_reset_pending=flag), 'ok', 'present', False, 'reset_flag_invalid')

    def test_all_known_reasons_preserved(self):
        self.assertEqual(SESSION_BLOCK_REASONS, frozenset(['config_missing', 'config_invalid', 'config_incomplete', 'selector_invalid', 'credentials_partial', 'credentials_unavailable', 'orphaned_session', 'reset_pending', 'reset_flag_invalid', 'config_write_failed', 'selection_changed']))
        for reason in ['config_missing', 'config_invalid', 'config_incomplete', 'selector_invalid', 'credentials_partial', 'credentials_unavailable', 'orphaned_session', 'reset_pending', 'reset_flag_invalid', 'config_write_failed', 'selection_changed']:
            with self.subTest(reason=reason):
                self.check_session(dict({'dashboard_ref': 'auto', 'phone': ''},session_reset_pending=True,session_block_reason=reason), 'ok', 'present', False, reason)

    def test_unknown_reason_normalized(self):
        for reason in ['unknown', '', None, 123, []]:
            with self.subTest(reason=reason):
                self.check_session(dict({'dashboard_ref': 'auto', 'phone': ''},session_reset_pending=True,session_block_reason=reason), 'ok', 'present', False, 'reset_pending')

    def test_inactive_reason_cleared(self):
        self.check_session({'dashboard_ref': 'auto', 'phone': '', 'session_reset_pending': False, 'session_block_reason': 'selection_changed'}, 'ok', 'present', False, '')

    def test_invalid_config_priority(self):
        self.check_session({'dashboard_ref': 'auto', 'phone': '', 'session_reset_pending': True, 'session_block_reason': 'reset_pending'}, 'invalid', 'partial', True, 'config_invalid')

    def test_invalid_flag_priority(self):
        self.check_session({'dashboard_ref': 'invalid', 'phone': '', 'session_reset_pending': 'false'}, 'ok', 'partial', True, 'reset_flag_invalid')

    def test_existing_barrier_priority(self):
        self.check_session({'dashboard_ref': 'invalid', 'phone': '', 'session_reset_pending': True, 'session_block_reason': 'selection_changed'}, 'ok', 'partial', True, 'selection_changed')

    def test_selector_priority(self):
        self.check_session({'dashboard_ref': 'invalid', 'phone': ''}, 'ok', 'partial', True, 'selector_invalid')

    def test_credential_priority(self):
        self.check_session({}, 'ok', 'partial', True, 'credentials_partial')

    def test_preferences_preserved(self):
        result = self.check_session({'dashboard_ref': 'auto', 'phone': '', 'theme': 'dark', 'language': 'en', 'widget_scale': 150, 'refresh_minutes': 30}, 'ok', 'partial', True, 'credentials_partial')
        self.assertEqual(tuple(result[k] for k in ['theme', 'language', 'widget_scale', 'refresh_minutes']), ('dark', 'en', 150, 30))

    def test_input_not_modified(self):
        data = {'dashboard_ref': 'O2PRP.TARIFF.123', 'phone': '420123456789', 'session_reset_pending': True, 'session_block_reason': 'reset_pending', 'unknown': [1, 2]}
        expected = {'dashboard_ref': 'O2PRP.TARIFF.123', 'phone': '420123456789', 'session_reset_pending': True, 'session_block_reason': 'reset_pending', 'unknown': [1, 2]}
        validate_session_settings(data, 'ok', 'present', True)
        self.assertEqual(data, expected)


class AccountDataValidationTests(unittest.TestCase):
    'Validate complete account records without accessing live account data.'

    def setUp(self):
        self.record = {'total_gb': 100, 'remaining_gb': 75, 'credit': 408, 'updated_at': '2026-12-24T12:00:00+00:00', 'dashboard_ref': 'O2PRP.TARIFF.123', 'expiry_iso': '2027-01-19T12:00:00+00:00'}

    def accepted(self, **changes):
        result = validate_account_data(dict(self.record, **changes))
        self.assertTrue(result)
        return result

    def rejected(self, **changes):
        self.assertEqual(validate_account_data(dict(self.record, **changes)), {})

    def test_valid_record(self):
        self.assertEqual(self.accepted(), {'total_gb': 100.0, 'remaining_gb': 75.0, 'credit': None, 'credit_reported': 408.0, 'credit_expiry_iso': None, 'bonus_credit': None, 'bonus_credit_expiry_iso': None, 'updated_at': '2026-12-24T12:00:00+00:00', 'dashboard_ref': 'O2PRP.TARIFF.123', 'expiry_iso': '2027-01-19T12:00:00+00:00', 'expiry': '19.01.2027'})

    def test_numeric_normalization(self):
        result = self.accepted()
        for key in ['total_gb', 'remaining_gb', 'credit_reported']:
            self.assertIs(type(result[key]), float)

    def test_empty_allowance_remaining(self):
        self.assertEqual(self.accepted(**{'remaining_gb': 0})['remaining_gb'], 0.0)

    def test_full_allowance_remaining(self):
        self.assertEqual(self.accepted(**{'remaining_gb': 100})['remaining_gb'], 100.0)

    def test_fractional_allowance(self):
        result = self.accepted(total_gb=1.5,remaining_gb=0.25)
        self.assertEqual((result['total_gb'],result['remaining_gb']), (1.5,0.25))

    def test_non_object_record(self):
        for value in (None, [], 123, True, 'invalid'):
            with self.subTest(value=value):
                self.assertEqual(validate_account_data(value), {})

    def test_empty_record(self):
        self.assertEqual(validate_account_data({}), {})

    def test_missing_required_fields(self):
        for key in ['updated_at', 'dashboard_ref']:
            with self.subTest(key=key):
                data = dict(self.record)
                del data[key]
                self.assertEqual(validate_account_data(data), {})

    def test_zero_total(self):
        self.assertIsNone(self.accepted(total_gb=0)['total_gb'])

    def test_negative_total(self):
        self.assertIsNone(self.accepted(total_gb=-100)['total_gb'])

    def test_boolean_total(self):
        for value in (True, False):
            with self.subTest(value=value):
                self.assertIsNone(self.accepted(**{'total_gb': value})['total_gb'])

    def test_invalid_total_types(self):
        for value in ['100', None, [], {}]:
            with self.subTest(value=value):
                self.assertIsNone(self.accepted(**{'total_gb': value})['total_gb'])

    def test_nonfinite_total(self):
        for value in (float('nan'), float('inf'), -float('inf')):
            with self.subTest(value=value):
                self.assertIsNone(self.accepted(**{'total_gb': value})['total_gb'])

    def test_overflowing_total(self):
        self.assertIsNone(self.accepted(total_gb=10**400)['total_gb'])

    def test_maximum_finite_total(self):
        value = float.fromhex('0x1.fffffffffffffp+1023')
        self.assertEqual(self.accepted(total_gb=value,remaining_gb=value)['total_gb'], value)

    def test_negative_remaining(self):
        self.assertIsNone(self.accepted(remaining_gb=-1)['remaining_gb'])

    def test_remaining_above_total(self):
        result = self.accepted(remaining_gb=100.01)
        self.assertIsNone(result['total_gb'])
        self.assertIsNone(result['remaining_gb'])

    def test_boolean_remaining(self):
        for value in (True, False):
            with self.subTest(value=value):
                self.assertIsNone(self.accepted(**{'remaining_gb': value})['remaining_gb'])

    def test_invalid_remaining_types(self):
        for value in ['75', None, [], {}]:
            with self.subTest(value=value):
                self.assertIsNone(self.accepted(**{'remaining_gb': value})['remaining_gb'])

    def test_nonfinite_remaining(self):
        for value in (float('nan'), float('inf'), -float('inf')):
            with self.subTest(value=value):
                self.assertIsNone(self.accepted(**{'remaining_gb': value})['remaining_gb'])

    def test_overflowing_remaining(self):
        self.assertIsNone(self.accepted(remaining_gb=10**400)['remaining_gb'])

    def test_unknown_credit(self):
        self.assertIsNone(self.accepted(credit=None)['credit'])
        data = dict(self.record)
        del data['credit']
        self.assertIsNone(validate_account_data(data)['credit'])

    def test_numeric_credit_string(self):
        self.assertEqual(self.accepted(**{'credit': '408.50'})['credit_reported'], 408.5)

    def test_negative_credit(self):
        self.assertEqual(self.accepted(**{'credit': -25})['credit_reported'], -25.0)

    def test_boolean_credit(self):
        for value in (True, False):
            with self.subTest(value=value):
                self.assertIsNone(self.accepted(**{'credit': value})['credit_reported'])

    def test_invalid_credit_types(self):
        for value in ['', 'invalid', '1,5', [], {}]:
            with self.subTest(value=value):
                self.assertIsNone(self.accepted(**{'credit': value})['credit_reported'])

    def test_nonfinite_or_overflowing_credit(self):
        for value in (float('nan'), float('inf'), -float('inf'), 'NaN', 'Infinity', '1e999', 10**400):
            with self.subTest(value=value):
                self.assertIsNone(self.accepted(**{'credit': value})['credit_reported'])

    def test_aware_timestamp(self):
        self.assertEqual(self.accepted(**{'updated_at': '2026-12-24T12:00:00+01:00'})['updated_at'], '2026-12-24T12:00:00+01:00')

    def test_naive_timestamp(self):
        self.assertEqual(self.accepted(**{'updated_at': '2026-12-24T12:00:00'})['updated_at'], '2026-12-24T12:00:00')

    def test_utc_timestamp(self):
        self.assertEqual(self.accepted(**{'updated_at': '2026-12-24T12:00:00Z'})['updated_at'], '2026-12-24T12:00:00Z')

    def test_invalid_timestamp_format(self):
        for value in ['', 'invalid', '2026-12-24', '2026-02-30T12:00:00', '2026-12-24 12:00:00']:
            with self.subTest(value=value):
                self.rejected(**{'updated_at': value})

    def test_invalid_timestamp_type(self):
        for value in [None, 123, True, [], {}]:
            with self.subTest(value=value):
                self.rejected(**{'updated_at': value})

    def test_iso_expiry_precedence(self):
        result = self.accepted(expiry='invalid')
        self.assertEqual(result['expiry'], '19.01.2027')

    def test_legacy_expiry(self):
        result = self.accepted(expiry_iso='',expiry='19.01.2027')
        self.assertEqual((result['expiry'],result['expiry_iso']), ('19.01.2027', ''))

    def test_legacy_expiry_with_spaces(self):
        self.assertEqual(self.accepted(expiry_iso=None,expiry='19. 01. 2027')['expiry'], '19.01.2027')

    def test_unknown_expiry(self):
        for value in (None, '', chr(8212)):
            with self.subTest(value=value):
                result = self.accepted(expiry_iso=None,expiry=value)
                self.assertEqual((result['expiry'],result['expiry_iso']), (chr(8212), ''))

    def test_missing_expiry(self):
        data = dict(self.record)
        del data['expiry_iso']
        result = validate_account_data(data)
        self.assertEqual((result['expiry'],result['expiry_iso']), (chr(8212), ''))

    def test_invalid_iso_expiry(self):
        for value in ['invalid', '2027-01-19', '2027-02-30T12:00:00', 123, True, [], {}]:
            with self.subTest(value=value):
                result = self.accepted(expiry_iso=value)
                self.assertEqual(result['expiry_iso'], '')
                self.assertEqual(result['expiry'], chr(8212))

    def test_invalid_legacy_expiry(self):
        for value in ['invalid', '31.02.2027', '2027-01-19', 123, True, [], {}]:
            with self.subTest(value=value):
                result = self.accepted(expiry_iso=None, expiry=value)
                self.assertEqual(result['expiry_iso'], '')
                self.assertEqual(result['expiry'], chr(8212))

    def test_invalid_iso_never_falls_back(self):
        result = self.accepted(expiry_iso='invalid', expiry='19.01.2027')
        self.assertEqual(result['expiry_iso'], '')
        self.assertEqual(result['expiry'], chr(8212))

    def test_no_usable_account_values(self):
        self.rejected(total_gb=None, remaining_gb=None,
                      credit=None, expiry_iso=None)

    def test_missing_optional_allowance(self):
        for key in ('total_gb', 'remaining_gb'):
            with self.subTest(key=key):
                data = dict(self.record)
                del data[key]
                result = validate_account_data(data)
                self.assertTrue(result)
                self.assertIsNone(result[key])

    def test_valid_reference(self):
        self.assertEqual(self.accepted(**{'dashboard_ref': 'O2PRP.TARIFF.987654'})['dashboard_ref'], 'O2PRP.TARIFF.987654')

    def test_invalid_reference(self):
        for value in ['auto', '', 'O2PRP.TARIFF.X', 'O2PRP.TARIFF.123x', None, 123, []]:
            with self.subTest(value=value):
                self.rejected(**{'dashboard_ref': value})

    def test_valid_phone_filter(self):
        self.assertEqual(self.accepted(**{'phone': '420123456789'})['phone'], '420123456789')
        self.assertNotIn('phone', self.accepted(phone=''))

    def test_invalid_phone_filter(self):
        for value in ['123456789', '+420123456789', '42012345678', '4201234567890', '42012345678x', None, 123, []]:
            with self.subTest(value=value):
                self.rejected(**{'phone': value})

    def test_unknown_fields_removed(self):
        result = self.accepted(password='dummy',unknown=True)
        self.assertEqual(set(result), set(self.record) | {'expiry', 'credit_reported', 'credit_expiry_iso', 'bonus_credit', 'bonus_credit_expiry_iso'})

    def test_input_not_modified(self):
        data = dict(self.record,credit='408',unknown=[1,2])
        expected = dict(self.record,credit='408',unknown=[1,2])
        validate_account_data(data)
        self.assertEqual(data, expected)


class SessionAuthorizationTests(unittest.TestCase):
    'Enforce the same account identity and barrier for refresh and persistence.'

    def check_authorization(self, active, saved, status, credentials, artifacts, state, reason):
        args = (active, saved, status, credentials, artifacts)
        self.assertEqual(validate_refresh_session(*args), (state, reason))
        allowed = state in ('ready', 'unconfigured')
        self.assertEqual(validate_session_write(*args), (allowed, reason))

    def test_ready_account(self):
        self.check_authorization({'dashboard_ref': 'auto', 'phone': ''}, {'dashboard_ref': 'auto', 'phone': ''}, 'ok', 'present', False, 'ready', '')

    def test_ready_with_artifacts(self):
        self.check_authorization({'dashboard_ref': 'auto', 'phone': ''}, {'dashboard_ref': 'auto', 'phone': ''}, 'ok', 'present', True, 'ready', '')

    def test_ready_explicit_selection(self):
        self.check_authorization({'dashboard_ref': 'O2PRP.TARIFF.123', 'phone': '420123456789'}, {'dashboard_ref': 'O2PRP.TARIFF.123', 'phone': '420123456789'}, 'ok', 'present', True, 'ready', '')

    def test_clean_unconfigured(self):
        self.check_authorization({'dashboard_ref': 'auto', 'phone': ''}, {'dashboard_ref': 'auto', 'phone': ''}, 'ok', 'missing', False, 'unconfigured', '')

    def test_first_run(self):
        self.check_authorization({'dashboard_ref': 'auto', 'phone': ''}, {}, 'missing', 'missing', False, 'unconfigured', '')

    def test_missing_config(self):
        self.check_authorization({'dashboard_ref': 'auto', 'phone': ''}, {}, 'missing', 'present', False, 'blocked', 'config_missing')

    def test_invalid_config(self):
        self.check_authorization({'dashboard_ref': 'auto', 'phone': ''}, {'dashboard_ref': 'auto', 'phone': ''}, 'invalid', 'present', True, 'blocked', 'config_invalid')

    def test_incomplete_config(self):
        self.check_authorization({'dashboard_ref': 'auto', 'phone': ''}, {'phone': ''}, 'ok', 'present', True, 'blocked', 'config_incomplete')

    def test_invalid_selector(self):
        self.check_authorization({'dashboard_ref': 'auto', 'phone': ''}, {'dashboard_ref': 'invalid', 'phone': ''}, 'ok', 'present', True, 'blocked', 'selector_invalid')

    def test_partial_credentials(self):
        self.check_authorization({'dashboard_ref': 'auto', 'phone': ''}, {'dashboard_ref': 'auto', 'phone': ''}, 'ok', 'partial', False, 'blocked', 'credentials_partial')

    def test_unavailable_credentials(self):
        self.check_authorization({'dashboard_ref': 'auto', 'phone': ''}, {'dashboard_ref': 'auto', 'phone': ''}, 'ok', 'unavailable', False, 'blocked', 'credentials_unavailable')

    def test_unknown_credentials(self):
        self.check_authorization({'dashboard_ref': 'auto', 'phone': ''}, {'dashboard_ref': 'auto', 'phone': ''}, 'ok', 'unknown', False, 'blocked', 'credentials_unavailable')

    def test_orphaned_artifacts(self):
        self.check_authorization({'dashboard_ref': 'auto', 'phone': ''}, {'dashboard_ref': 'auto', 'phone': ''}, 'ok', 'missing', True, 'blocked', 'orphaned_session')

    def test_external_reference_change(self):
        self.check_authorization({'dashboard_ref': 'auto', 'phone': ''}, {'dashboard_ref': 'O2PRP.TARIFF.123', 'phone': ''}, 'ok', 'present', True, 'blocked', 'selection_changed')

    def test_external_phone_change(self):
        self.check_authorization({'dashboard_ref': 'auto', 'phone': ''}, {'dashboard_ref': 'auto', 'phone': '420123456789'}, 'ok', 'present', True, 'blocked', 'selection_changed')

    def test_external_preferences_change(self):
        self.check_authorization({'dashboard_ref': 'auto', 'phone': ''}, {'dashboard_ref': 'auto', 'phone': '', 'theme': 'dark', 'language': 'en', 'refresh_minutes': 30}, 'ok', 'present', True, 'ready', '')

    def test_disk_barrier(self):
        self.check_authorization({'dashboard_ref': 'auto', 'phone': ''}, {'dashboard_ref': 'auto', 'phone': '', 'session_reset_pending': True, 'session_block_reason': 'reset_pending'}, 'ok', 'present', False, 'blocked', 'reset_pending')

    def test_memory_barrier(self):
        self.check_authorization({'dashboard_ref': 'auto', 'phone': '', 'session_reset_pending': True, 'session_block_reason': 'selection_changed'}, {'dashboard_ref': 'auto', 'phone': ''}, 'ok', 'present', False, 'blocked', 'selection_changed')

    def test_memory_barrier_priority(self):
        self.check_authorization({'dashboard_ref': 'auto', 'phone': '', 'session_reset_pending': True, 'session_block_reason': 'config_write_failed'}, {}, 'invalid', 'partial', True, 'blocked', 'config_write_failed')

    def test_unknown_memory_reason(self):
        self.check_authorization({'dashboard_ref': 'auto', 'phone': '', 'session_reset_pending': True, 'session_block_reason': 'unknown'}, {'dashboard_ref': 'auto', 'phone': ''}, 'ok', 'present', False, 'blocked', 'reset_pending')

    def test_invalid_memory_flag(self):
        for flag in (None, 0, 1, 'false', []):
            with self.subTest(flag=flag):
                self.check_authorization(dict({'dashboard_ref': 'auto', 'phone': ''},session_reset_pending=flag), {'dashboard_ref': 'auto', 'phone': ''}, 'ok', 'present', False, 'blocked', 'reset_pending')

    def test_inputs_not_modified(self):
        active = {'dashboard_ref': 'auto', 'phone': '', 'theme': 'light', 'unknown': [1, 2]}
        saved = {'dashboard_ref': 'O2PRP.TARIFF.123', 'phone': '420123456789', 'theme': 'dark', 'unknown': [3, 4]}
        expected_active = {'dashboard_ref': 'auto', 'phone': '', 'theme': 'light', 'unknown': [1, 2]}
        expected_saved = {'dashboard_ref': 'O2PRP.TARIFF.123', 'phone': '420123456789', 'theme': 'dark', 'unknown': [3, 4]}
        self.check_authorization(active, saved, 'ok', 'present', True, 'blocked', 'selection_changed')
        self.assertEqual(active, expected_active)
        self.assertEqual(saved, expected_saved)


class SetupMetadataTests(unittest.TestCase):
    def test_valid_metadata(self):
        for value in (True, False):
            result = validate_settings({'setup_install_id': 'a'*32,
                                        'retained_autostart': value}, 'ok')
            self.assertEqual(result['setup_install_id'], 'a'*32)
            self.assertIs(result['retained_autostart'], value)

    def test_invalid_metadata(self):
        for value in (None, 1, [], {}, 'A'*32, 'a'*31, 'a'*32+'\n'):
            result = validate_settings({'setup_install_id': value,
                                        'retained_autostart': value}, 'ok')
            self.assertNotIn('setup_install_id', result)
            self.assertNotIn('retained_autostart', result)

    def test_metadata_does_not_clear_barrier(self):
        result = validate_session_settings({'setup_install_id': 'a'*32,
            'retained_autostart': True, 'session_reset_pending': True},
            'ok', 'present', False)
        self.assertTrue(result['session_reset_pending'])


if __name__ == '__main__':
    unittest.main(verbosity=2)
