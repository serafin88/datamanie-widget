import sys
import unittest
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import Mock, patch

import app
import translations
from data_validation import SESSION_BLOCK_REASONS


class FixedClock(datetime):
    @classmethod
    def now(cls, tz=None):
        fixed = datetime(2026, 12, 15, 12, tzinfo=timezone.utc)
        return fixed.astimezone(tz) if tz is not None else fixed.astimezone().replace(tzinfo=None)


class WidgetNumericTests(unittest.TestCase):
    'Verify finite usage calculations and deterministic freshness checks.'

    def setUp(self):
        self.widget = SimpleNamespace(values=dict(total_gb=100, remaining_gb=70, expiry_iso='2026-12-30T12:00:00+00:00'), expired_period=Mock(return_value=False), data_age=Mock(return_value=timedelta(minutes=5)), interval=10)

    def average(self):
        with patch.object(app, 'datetime', FixedClock):
            return app.Widget.daily_average(self.widget)

    def stale(self):
        return app.Widget.is_data_stale(self.widget)

    def test_daily_average(self):
        self.assertAlmostEqual(self.average(), 2.0)

    def test_zero_usage(self):
        self.widget.values['remaining_gb'] = 100
        self.assertEqual(self.average(), 0)

    def test_expired_period(self):
        self.widget.expired_period.return_value = True
        self.assertIsNone(self.average())

    def test_invalid_expiry(self):
        self.widget.values['expiry_iso'] = 'invalid'
        self.assertIsNone(self.average())

    def test_missing_values(self):
        self.widget.values = {}
        self.assertIsNone(self.average())

    def test_average_overflow(self):
        self.widget.values.update(total_gb=sys.float_info.max, remaining_gb=0, expiry_iso='2027-01-14T11:59:59+00:00')
        self.assertIsNone(self.average())

    def test_fresh_data(self):
        self.assertFalse(self.stale())
        self.widget.data_age.assert_called_once()

    def test_freshness_boundary(self):
        self.widget.data_age.return_value = timedelta(minutes=20)
        self.assertFalse(self.stale())
        self.widget.data_age.assert_called_once()

    def test_stale_data(self):
        self.widget.data_age.return_value = timedelta(minutes=20, seconds=1)
        self.assertTrue(self.stale())
        self.widget.data_age.assert_called_once()

    def test_unknown_age(self):
        self.widget.data_age.return_value = None
        self.assertTrue(self.stale())

    def test_future_timestamp(self):
        self.widget.data_age.return_value = timedelta(seconds=-1)
        self.assertTrue(self.stale())

    def test_expired_data_short_circuit(self):
        self.widget.expired_period.return_value = True
        self.assertTrue(self.stale())
        self.widget.data_age.assert_not_called()


class SessionLocalizationTests(unittest.TestCase):
    'Verify localized explanations for every supported session block reason.'

    def setUp(self):
        context = patch.object(translations, '_language', 'cs')
        context.start()
        self.addCleanup(context.stop)

    def test_all_reasons_in_czech(self):
        self.assertEqual(len(SESSION_BLOCK_REASONS), 11)
        translations.set_language('cs')
        for reason in sorted(SESSION_BLOCK_REASONS):
            with self.subTest(reason=reason):
                label, hint = translations.session_block_message(reason)
                self.assertIsInstance(label, str)
                self.assertIsInstance(hint, str)
                self.assertTrue(label.strip())
                self.assertTrue(hint.strip())
                self.assertNotEqual(label, reason)

    def test_all_reasons_in_english(self):
        for reason in sorted(SESSION_BLOCK_REASONS):
            with self.subTest(reason=reason):
                translations.set_language('cs')
                cs_label, cs_hint = translations.session_block_message(reason)
                translations.set_language('en')
                en_label, en_hint = translations.session_block_message(reason)
                self.assertTrue(en_label.strip())
                self.assertTrue(en_hint.strip())
                self.assertNotEqual(cs_label, en_label)
                self.assertNotEqual(cs_hint, en_hint)

    def test_unknown_reason_fallback(self):
        for language in ('cs', 'en'):
            translations.set_language(language)
            expected = translations.session_block_message(None)
            for reason in ('unknown', str(), 123, [], {}):
                with self.subTest(language=language, reason=reason):
                    self.assertEqual(translations.session_block_message(reason), expected)
            self.assertTrue(all(isinstance(value, str) and value.strip() for value in expected))

    def test_language_switch_is_reversible(self):
        translations.set_language('cs')
        original = translations.session_block_message('selection_changed')
        translations.set_language('en')
        self.assertNotEqual(translations.session_block_message('selection_changed'), original)
        translations.set_language('cs')
        self.assertEqual(translations.session_block_message('selection_changed'), original)


class WidgetTimeTests(unittest.TestCase):
    'Verify timestamp and expiry handling with a deterministic clock.'

    def setUp(self):
        self.widget = SimpleNamespace(values={})
        context = patch.object(app, 'datetime', FixedClock)
        context.start()
        self.addCleanup(context.stop)

    def age(self, value):
        self.widget.values = dict(updated_at=value)
        return app.Widget.data_age(self.widget)

    def expired(self, **values):
        self.widget.values = values
        return app.Widget.expired_period(self.widget)

    def test_aware_timestamp(self):
        self.assertEqual(self.age('2026-12-15T11:30:00+00:00'), timedelta(minutes=30))

    def test_offset_timestamp(self):
        self.assertEqual(self.age('2026-12-15T12:30:00+01:00'), timedelta(minutes=30))

    def test_naive_local_timestamp(self):
        local = FixedClock.now() - timedelta(minutes=30)
        self.assertEqual(self.age(local.isoformat()), timedelta(minutes=30))

    def test_future_timestamp(self):
        self.assertEqual(self.age('2026-12-15T12:01:00+00:00'), timedelta(minutes=-1))

    def test_invalid_timestamp(self):
        for value in (None, 123, [], {}, 'invalid'):
            with self.subTest(value=value):
                self.assertIsNone(self.age(value))

    def test_missing_timestamp(self):
        self.assertIsNone(app.Widget.data_age(self.widget))

    def test_expired_iso_period(self):
        self.assertTrue(self.expired(expiry_iso='2026-12-14T12:00:00+00:00'))

    def test_active_iso_period(self):
        self.assertFalse(self.expired(expiry_iso='2026-12-16T12:00:00+00:00'))

    def test_legacy_expired_date(self):
        day = FixedClock.now().date() - timedelta(days=1)
        self.assertTrue(self.expired(expiry=day.strftime('%d.%m.%Y')))

    def test_legacy_current_date(self):
        day = FixedClock.now().date()
        self.assertFalse(self.expired(expiry=day.strftime('%d.%m.%Y')))

    def test_legacy_future_date(self):
        day = FixedClock.now().date() + timedelta(days=1)
        self.assertFalse(self.expired(expiry=day.strftime('%d.%m.%Y')))

    def test_unknown_expiry(self):
        self.assertFalse(self.expired())
        for value in (None, 123, [], {}, 'invalid'):
            with self.subTest(value=value):
                self.assertFalse(self.expired(expiry=value))


if __name__ == '__main__':
    unittest.main(verbosity=2)
