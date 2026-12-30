"""Regression tests for prepaid credit association and parsing."""

import unittest
from copy import deepcopy

from o2_parser import resolve_credit_account, parse_credit_balances


# Synthetic identifiers must never represent real customer accounts.
IDENTITY = ("synthetic-cu", "synthetic-ca", "synthetic-su")
REF = "O2PRP.TARIFF.123"
STANDARD_EXPIRY = "2027-11-22T08:30:12+01:00"
BONUS_EXPIRY = "2027-01-19T13:51:13+01:00"


def account():
    """Create independent synthetic account metadata."""
    return dict(
        customerMasterSource="O2PRP",
        cuRefNo=IDENTITY[0],
        caRefNo=IDENTITY[1],
        suRefNo=IDENTITY[2],
    )


def customers():
    return [{"customerList": [account()]}]


def products():
    return [{"dashboardProductList": [
        dict(account(), dashboardProductRefNo=REF)
    ]}]


def balance(kind, amount, expiry):
    return dict(
        monetaryBalanceType=kind,
        balance=amount,
        currency="CZK",
        expiryDate=expiry,
    )


def balances(standard=700, bonus=100):
    return [dict(account(), monetaryBalances=[
        balance("PRP_STANDARD", standard, STANDARD_EXPIRY),
        balance("PRP_BONUS", bonus, BONUS_EXPIRY),
    ])]


class CreditAssociationTests(unittest.TestCase):
    """Require exact and unambiguous subscription association."""

    def test_exact_association(self):
        self.assertEqual(
            resolve_credit_account(customers(), products(), REF),
            IDENTITY,
        )

    def test_missing_customers(self):
        self.assertIsNone(resolve_credit_account([], products(), REF))

    def test_missing_products(self):
        self.assertIsNone(resolve_credit_account(customers(), [], REF))

    def test_other_subscription(self):
        self.assertIsNone(resolve_credit_account(
            customers(), products(), "O2PRP.TARIFF.456"
        ))

    def test_identical_snapshots(self):
        self.assertEqual(resolve_credit_account(
            customers() * 2, products() * 2, REF
        ), IDENTITY)

    def test_conflicting_association(self):
        payload = products()
        other = dict(account(), dashboardProductRefNo=REF)
        other["suRefNo"] = "synthetic-other-su"
        payload[0]["dashboardProductList"].append(other)
        self.assertIsNone(resolve_credit_account(
            customers(), payload, REF
        ))

    def test_missing_identity_component(self):
        for key in ("cuRefNo", "caRefNo", "suRefNo"):
            with self.subTest(key=key):
                payload = products()
                del payload[0]["dashboardProductList"][0][key]
                self.assertIsNone(resolve_credit_account(
                    customers(), payload, REF
                ))

    def test_wrong_customer_source(self):
        payload = products()
        payload[0]["dashboardProductList"][0][
            "customerMasterSource"
        ] = "synthetic-other"
        self.assertIsNone(resolve_credit_account(
            customers(), payload, REF
        ))

    def test_unknown_customer(self):
        payload = customers()
        payload[0]["customerList"][0]["cuRefNo"] = "synthetic-other"
        self.assertIsNone(resolve_credit_account(
            payload, products(), REF
        ))


class CreditBalanceTests(unittest.TestCase):
    """Validate independent monetary values and expiry timestamps."""

    def assert_unknown(self, result):
        self.assertEqual(result, dict(
            credit=None,
            credit_expiry_iso=None,
            bonus_credit=None,
            bonus_credit_expiry_iso=None,
        ))

    def test_standard_and_bonus(self):
        self.assertEqual(
            parse_credit_balances(balances(), IDENTITY),
            dict(
                credit=700,
                credit_expiry_iso=STANDARD_EXPIRY,
                bonus_credit=100,
                bonus_credit_expiry_iso=BONUS_EXPIRY,
            ),
        )

    def test_zero_balances(self):
        result = parse_credit_balances(balances(0, 0), IDENTITY)
        self.assertEqual(result["credit"], 0)
        self.assertEqual(result["bonus_credit"], 0)

    def test_negative_balances(self):
        result = parse_credit_balances(balances(-50, -20), IDENTITY)
        self.assertEqual(result["credit"], -50)
        self.assertEqual(result["bonus_credit"], -20)

    def test_decimal_balances(self):
        result = parse_credit_balances(
            balances("700.25", "100.50"), IDENTITY
        )
        self.assertEqual(result["credit"], 700.25)
        self.assertEqual(result["bonus_credit"], 100.50)

    def test_missing_standard(self):
        payload = balances()
        del payload[0]["monetaryBalances"][0]
        result = parse_credit_balances(payload, IDENTITY)
        self.assertIsNone(result["credit"])
        self.assertIsNone(result["credit_expiry_iso"])
        self.assertEqual(result["bonus_credit"], 100)

    def test_missing_bonus(self):
        payload = balances()
        del payload[0]["monetaryBalances"][1]
        result = parse_credit_balances(payload, IDENTITY)
        self.assertEqual(result["credit"], 700)
        self.assertIsNone(result["bonus_credit"])
        self.assertIsNone(result["bonus_credit_expiry_iso"])

    def test_invalid_amount_isolated(self):
        for amount in (True, None, "invalid", "NaN", "Infinity"):
            with self.subTest(amount=amount):
                result = parse_credit_balances(
                    balances(amount, 100), IDENTITY
                )
                self.assertIsNone(result["credit"])
                self.assertEqual(
                    result["credit_expiry_iso"], STANDARD_EXPIRY
                )
                self.assertEqual(result["bonus_credit"], 100)

    def test_invalid_expiry_isolated(self):
        for expiry in (None, "invalid", "2027-11-22",
                       "2027-11-22T08:30:12"):
            with self.subTest(expiry=expiry):
                payload = balances()
                payload[0]["monetaryBalances"][0][
                    "expiryDate"
                ] = expiry
                result = parse_credit_balances(payload, IDENTITY)
                self.assertEqual(result["credit"], 700)
                self.assertIsNone(result["credit_expiry_iso"])
                self.assertEqual(
                    result["bonus_credit_expiry_iso"], BONUS_EXPIRY
                )

    def test_wrong_currency(self):
        payload = balances()
        payload[0]["monetaryBalances"][0]["currency"] = "EUR"
        result = parse_credit_balances(payload, IDENTITY)
        self.assertIsNone(result["credit"])
        self.assertIsNone(result["credit_expiry_iso"])
        self.assertEqual(result["bonus_credit"], 100)

    def test_wrong_account(self):
        for key in ("cuRefNo", "caRefNo", "suRefNo"):
            with self.subTest(key=key):
                payload = balances()
                payload[0][key] = "synthetic-other"
                self.assert_unknown(
                    parse_credit_balances(payload, IDENTITY)
                )

    def test_duplicate_account(self):
        payload = balances()
        payload.append(deepcopy(payload[0]))
        self.assert_unknown(parse_credit_balances(payload, IDENTITY))

    def test_duplicate_standard_balance(self):
        payload = balances()
        payload[0]["monetaryBalances"].append(
            balance("PRP_STANDARD", 900, STANDARD_EXPIRY)
        )
        result = parse_credit_balances(payload, IDENTITY)
        self.assertIsNone(result["credit"])
        self.assertIsNone(result["credit_expiry_iso"])
        self.assertEqual(result["bonus_credit"], 100)

    def test_malformed_payload(self):
        for payload in (None, {}, [], "invalid", [None]):
            with self.subTest(payload=payload):
                self.assert_unknown(
                    parse_credit_balances(payload, IDENTITY)
                )

    def test_no_account_identifiers_in_result(self):
        result = parse_credit_balances(balances(), IDENTITY)
        self.assertEqual(set(result), {
            "credit", "credit_expiry_iso",
            "bonus_credit", "bonus_credit_expiry_iso",
        })

    def test_input_not_modified(self):
        payload = balances()
        original = deepcopy(payload)
        parse_credit_balances(payload, IDENTITY)
        self.assertEqual(payload, original)


if __name__ == "__main__":
    unittest.main()
