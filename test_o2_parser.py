"""Permanent tests for the standalone O2 response parser."""
import unittest
from datetime import datetime
from o2_parser import (_walk_containers, response_shape, parse_data,
                       discover_refs, normalize_phone, phone_numbers, is_datamanie)


def balance(**changes):
    value = dict(balanceElementType="data", balanceElementUOM="kB",
                 grantedAmount=104857600, availableAmount=62914560,
                 validTo="2027-01-15T12:00:00+01:00")
    value.update(changes)
    return value


class ContainerTests(unittest.TestCase):
    def test_nested_containers(self):
        child = {"value": 1}
        root = {"nested": [child]}
        self.assertEqual(list(_walk_containers(root)), [root, child])

    def test_scalar_ignored(self):
        self.assertEqual(list(_walk_containers("private")), [])

    def test_depth_limit(self):
        self.assertEqual(list(_walk_containers({}, 25)), [])

    def test_depth_boundary(self):
        self.assertEqual(list(_walk_containers({}, 24)), [{}])


class ShapeTests(unittest.TestCase):
    def test_invalid_type(self):
        self.assertEqual(response_shape(None), "unexpected response type")

    def test_schema_count(self):
        result = response_shape({"balances": [{"balances": []}]})
        self.assertIn(chr(39) + "balances" + chr(39) + ": 2", result)

    def test_private_values_excluded(self):
        result = response_shape({"balances": ["synthetic-private-value"], "private-key": "secret"})
        self.assertNotIn("synthetic-private-value", result)
        self.assertNotIn("private-key", result)
        self.assertNotIn("secret", result)


class BalanceTests(unittest.TestCase):
    def test_valid_balance(self):
        result = parse_data({"balances": [balance()], "currentOpenBalance": 200})
        self.assertEqual(result["total_gb"], 100)
        self.assertEqual(result["remaining_gb"], 60)
        self.assertEqual(result["credit"], 200)

    def test_nested_balance(self):
        self.assertEqual(parse_data({"outer": [{"inner": balance()}]})["remaining_gb"], 60)

    def test_prefer_100_gib(self):
        other = balance(grantedAmount=10485760, availableAmount=5242880)
        self.assertEqual(parse_data({"balances": [other, balance()]})["total_gb"], 100)

    def test_zero_remaining(self):
        self.assertEqual(parse_data(balance(availableAmount=0))["remaining_gb"], 0)

    def test_full_remaining(self):
        self.assertEqual(parse_data(balance(availableAmount=104857600))["remaining_gb"], 100)

    def test_negative_remaining(self):
        result = parse_data(balance(availableAmount=-1))
        self.assertEqual(result["total_gb"], 100)
        self.assertIsNone(result["remaining_gb"])
        self.assertEqual(result["expiry_iso"], "2027-01-15T12:00:00+01:00")

    def test_remaining_above_total(self):
        result = parse_data(balance(availableAmount=104857601))
        self.assertIsNone(result["total_gb"])
        self.assertIsNone(result["remaining_gb"])
        self.assertEqual(result["expiry_iso"], "2027-01-15T12:00:00+01:00")

    def test_zero_total(self):
        result = parse_data(balance(grantedAmount=0, availableAmount=0))
        self.assertIsNone(result["total_gb"])
        self.assertEqual(result["remaining_gb"], 0)

    def test_no_usable_account_values(self):
        from error_types import InvalidDataError
        with self.assertRaises(InvalidDataError):
            parse_data(balance(
                grantedAmount=0,
                availableAmount=-1,
                validTo=""
            ))

    def test_invalid_root(self):
        with self.assertRaises(ValueError):
            parse_data([])

    def test_missing_balance(self):
        with self.assertRaises(ValueError):
            parse_data({})

    def test_wrong_unit(self):
        with self.assertRaises(ValueError):
            parse_data(balance(balanceElementUOM="MB"))

    def test_expiry(self):
        result = parse_data(balance())
        self.assertEqual(result["expiry"], "15.01.2027")
        self.assertEqual(result["expiry_iso"], "2027-01-15T12:00:00+01:00")

    def test_missing_expiry(self):
        result = parse_data(balance(validTo=""))
        self.assertEqual(result["expiry"], chr(8212))
        self.assertEqual(result["expiry_iso"], "")

    def test_timestamp_timezone(self):
        timestamp = datetime.fromisoformat(parse_data(balance())["updated_at"])
        self.assertIsNotNone(timestamp.utcoffset())


class ReferenceTests(unittest.TestCase):
    def test_reference_discovery(self):
        self.assertEqual(discover_refs({"productRefNo": "O2PRP.TARIFF.123"}), ["O2PRP.TARIFF.123"])

    def test_duplicate_reference(self):
        payload = {"productRefNo": "O2PRP.TARIFF.123", "dashboardProductRefNo": "O2PRP.TARIFF.123"}
        self.assertEqual(discover_refs(payload), ["O2PRP.TARIFF.123"])

    def test_invalid_reference(self):
        self.assertEqual(discover_refs({"productRefNo": "O2PRP.TARIFF.123/extra"}), [])


class PhoneTests(unittest.TestCase):
    def test_local_number(self):
        self.assertEqual(normalize_phone("123456789"), "420123456789")

    def test_international_number(self):
        self.assertEqual(normalize_phone("+420 123 456 789"), "420123456789")

    def test_invalid_length(self):
        with self.assertRaises(ValueError):
            normalize_phone("123")

    def test_foreign_number(self):
        with self.assertRaises(ValueError):
            normalize_phone("+421123456789")

    def test_phone_discovery(self):
        payload = {"msisdn": "+420123456789", "nested": {"mainIdentifier": "123456789", "displayIdentifier": "invalid"}}
        self.assertEqual(phone_numbers(payload), {"420123456789"})


class TariffTests(unittest.TestCase):
    def test_string_product_code(self):
        self.assertTrue(is_datamanie({"productCode": "-1900182"}))

    def test_numeric_product_code(self):
        self.assertTrue(is_datamanie({"productCode": -1900182}))

    def test_unrelated_tariff(self):
        self.assertFalse(is_datamanie({"productCode": "123", "displayName": "Other tariff"}))


class SubscriptionSelectionTests(unittest.TestCase):
     
    def setUp(self):
        self.ref = "O2PRP.TARIFF.123"
        self.phone = "420601234567"
        self.payload = {
            "productCode": "-1900182",
            "displayIdentifier": self.phone,
            "balanceElementType": "data",
            "balanceElementUOM": "kB",
            "grantedAmount": 104857600,
            "availableAmount": 52428800,
        }
    def select(self, auto=True, phone=""):
        from o2_parser import parse_candidate
        return parse_candidate(self.payload, self.ref, auto=auto, phone=phone)
    def test_auto_matching_tariff(self):
        self.assertEqual(self.select()["remaining_gb"], 50.0)
    def test_auto_wrong_tariff(self):
        self.payload["productCode"] = "123"
        self.assertIsNone(self.select())
    def test_manual_wrong_tariff_allowed(self):
        self.payload["productCode"] = "other"
        self.assertEqual(self.select(auto=False)["total_gb"], 100.0)
    def test_matching_phone(self):
        self.assertEqual(self.select(phone=self.phone)["phone"], self.phone)
    def test_nonmatching_phone(self):
        self.assertIsNone(self.select(phone="420609876543"))
    def test_missing_phone(self):
        from error_types import InvalidDataError
        del self.payload["displayIdentifier"]
        with self.assertRaises(InvalidDataError):
            self.select(phone=self.phone)
    def test_disabled_phone_filter(self):
        self.assertNotIn("phone", self.select())
    def test_manual_phone_filter_retained(self):
        self.payload["productCode"] = "other"
        self.assertIsNone(self.select(auto=False, phone="420609876543"))
    def test_reference_preserved(self):
        self.assertEqual(self.select()["dashboard_ref"], self.ref)
    def test_input_not_modified(self):
        import copy
        before = copy.deepcopy(self.payload)
        self.select(phone=self.phone)
        self.assertEqual(self.payload, before)
    def test_missing_total_preserves_remaining(self):
        del self.payload["grantedAmount"]
        result = self.select()
        self.assertIsNone(result["total_gb"])
        self.assertEqual(result["remaining_gb"], 50)
        self.assertEqual(result["dashboard_ref"], self.ref)
    def test_rejection_precedes_parsing(self):
        del self.payload["grantedAmount"]
        self.payload["productCode"] = "123"
        self.assertIsNone(self.select())


