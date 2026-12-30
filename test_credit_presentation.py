"""Regression tests for credit validation and localized presentation."""

import unittest
from unittest.mock import patch

import translations
from data_validation import validate_account_data
from test_credit_balances import REF, STANDARD_EXPIRY, BONUS_EXPIRY


def record(**fields):
    """Create a synthetic account record using the current cache schema."""
    result = {
        "dashboard_ref": REF,
        "updated_at": "2027-01-01T12:00:00+01:00",
        "total_gb": 100,
        "remaining_gb": 50,
        "credit": 700,
        "credit_reported": 800,
        "credit_expiry_iso": STANDARD_EXPIRY,
        "bonus_credit": 100,
        "bonus_credit_expiry_iso": BONUS_EXPIRY,
    }
    result.update(fields)
    return result


class CreditValidationTests(unittest.TestCase):
    """Preserve valid independent fields without inventing missing values."""

    def test_complete_record(self):
        result = validate_account_data(record())
        self.assertEqual(result["credit"], 700)
        self.assertEqual(result["bonus_credit"], 100)
        self.assertEqual(result["credit_reported"], 800)
        self.assertEqual(result["credit_expiry_iso"], STANDARD_EXPIRY)
        self.assertEqual(result["bonus_credit_expiry_iso"], BONUS_EXPIRY)

    def test_zero_credit(self):
        result = validate_account_data(record(credit=0, bonus_credit=0))
        self.assertEqual(result["credit"], 0)
        self.assertEqual(result["bonus_credit"], 0)

    def test_negative_credit(self):
        result = validate_account_data(record(credit=-50, bonus_credit=-20))
        self.assertEqual(result["credit"], -50)
        self.assertEqual(result["bonus_credit"], -20)

    def test_decimal_credit(self):
        result = validate_account_data(record(
            credit="700.25", bonus_credit="100.50"
        ))
        self.assertEqual(result["credit"], 700.25)
        self.assertEqual(result["bonus_credit"], 100.50)

    def test_invalid_standard_amount(self):
        for value in (True, "invalid", "NaN", "Infinity"):
            with self.subTest(value=value):
                result = validate_account_data(record(credit=value))
                self.assertIsNone(result["credit"])
                self.assertEqual(result["bonus_credit"], 100)
                self.assertEqual(
                    result["credit_expiry_iso"], STANDARD_EXPIRY
                )

    def test_invalid_bonus_amount(self):
        result = validate_account_data(record(bonus_credit=True))
        self.assertEqual(result["credit"], 700)
        self.assertIsNone(result["bonus_credit"])

    def test_invalid_standard_expiry(self):
        result = validate_account_data(record(
            credit_expiry_iso="invalid"
        ))
        self.assertEqual(result["credit"], 700)
        self.assertIsNone(result["credit_expiry_iso"])
        self.assertEqual(
            result["bonus_credit_expiry_iso"], BONUS_EXPIRY
        )

    def test_invalid_bonus_expiry(self):
        result = validate_account_data(record(
            bonus_credit_expiry_iso="invalid"
        ))
        self.assertEqual(result["bonus_credit"], 100)
        self.assertIsNone(result["bonus_credit_expiry_iso"])

    def test_unknown_remaining_allowance(self):
        result = validate_account_data(record(remaining_gb=None))
        self.assertEqual(result["total_gb"], 100)
        self.assertIsNone(result["remaining_gb"])

    def test_inconsistent_allowance(self):
        result = validate_account_data(record(remaining_gb=101))
        self.assertIsNone(result["total_gb"])
        self.assertIsNone(result["remaining_gb"])
        self.assertEqual(result["credit"], 700)

    def test_bonus_only_record(self):
        result = validate_account_data(record(
            total_gb=None,
            remaining_gb=None,
            credit=None,
            credit_reported=None,
            credit_expiry_iso=None,
            bonus_credit_expiry_iso=None,
        ))
        self.assertEqual(result["bonus_credit"], 100)
        self.assertIsNone(result["credit"])

    def test_legacy_credit_remains_unclassified(self):
        # Old cache records did not distinguish standard and bonus credit.
        for amount in (800, 0, -50):
            with self.subTest(amount=amount):
                legacy = {
                    "dashboard_ref": REF,
                    "updated_at": "2027-01-01T12:00:00+01:00",
                    "total_gb": 100,
                    "remaining_gb": 50,
                    "credit": amount,
                }
                result = validate_account_data(legacy)
                self.assertIsNone(result["credit"])
                self.assertIsNone(result["bonus_credit"])
                self.assertEqual(result["credit_reported"], amount)

    def test_current_record_preserves_classification(self):
        result = validate_account_data(record(
            credit=700,
            bonus_credit=None,
            credit_reported=None,
        ))
        self.assertEqual(result["credit"], 700)
        self.assertIsNone(result["bonus_credit"])
        self.assertIsNone(result["credit_reported"])

    def test_validation_is_idempotent(self):
        first = validate_account_data(record())
        second = validate_account_data(first)
        self.assertEqual(first, second)


class CreditPresentationTests(unittest.TestCase):
    """Verify localized formatting independently of the Qt interface."""

    def test_czech_credit_formatting(self):
        minus = chr(8722)
        dash = chr(8212)
        currency = " K" + chr(269)

        cases = [
            (700, 100, None, "700 | 100"),
            (700, 0, None, "700"),
            (-50, 0, None, minus + "50"),
            (-50, 100, None, minus + "50 | 100"),
            (700, -20, None, "700 | " + minus + "20"),
            (-50, -20, None, minus + "50 | " + minus + "20"),
            (0, 0, None, "0"),
            (0, 100, None, "0 | 100"),
            (700, None, None, "700 | " + dash),
            (None, 100, None, dash + " | 100"),
            (None, 0, None, dash),
            (None, None, None, dash),
        ]

        with patch.object(translations, "_language", "cs"):
            for standard, bonus, reported, expected in cases:
                with self.subTest(standard=standard, bonus=bonus):
                    self.assertEqual(
                        translations.display_credit_balances(
                            standard, bonus, reported
                        ),
                        expected + currency,
                    )

    def test_english_credit_formatting(self):
        minus = chr(8722)
        dash = chr(8212)

        cases = [
            (700, 100, "700 | 100"),
            (700, 0, "700"),
            (-50, 0, minus + "50"),
            (-50, 100, minus + "50 | 100"),
            (700, -20, "700 | " + minus + "20"),
            (-50, -20, minus + "50 | " + minus + "20"),
            (0, 0, "0"),
            (0, 100, "0 | 100"),
            (700, None, "700 | " + dash),
            (None, 100, dash + " | 100"),
            (None, 0, dash),
            (None, None, dash),
        ]

        with patch.object(translations, "_language", "en"):
            for standard, bonus, expected in cases:
                with self.subTest(standard=standard, bonus=bonus):
                    self.assertEqual(
                        translations.display_credit_balances(
                            standard, bonus
                        ),
                        "CZK " + expected,
                    )

    def test_unclassified_fallback(self):
        with patch.object(translations, "_language", "cs"):
            self.assertEqual(
                translations.display_credit_balances(None, None, 800),
                "800 K" + chr(269) + "*",
            )

        with patch.object(translations, "_language", "en"):
            self.assertEqual(
                translations.display_credit_balances(None, None, 800),
                "CZK 800*",
            )

    def test_zero_unclassified_fallback(self):
        with patch.object(translations, "_language", "en"):
            self.assertEqual(
                translations.display_credit_balances(None, None, 0),
                "CZK 0*",
            )

    def test_negative_unclassified_fallback(self):
        with patch.object(translations, "_language", "en"):
            self.assertEqual(
                translations.display_credit_balances(None, None, -50),
                "CZK " + chr(8722) + "50*",
            )

    def test_classified_credit_takes_precedence(self):
        with patch.object(translations, "_language", "en"):
            self.assertEqual(
                translations.display_credit_balances(700, 100, 999),
                "CZK 700 | 100",
            )

    def test_partial_classification_takes_precedence(self):
        with patch.object(translations, "_language", "en"):
            self.assertEqual(
                translations.display_credit_balances(700, None, 999),
                "CZK 700 | " + chr(8212),
            )


if __name__ == "__main__":
    unittest.main()
