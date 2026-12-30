"""Regression tests for optional prepaid credit enrichment."""

import ast
import unittest
from pathlib import Path
from urllib.parse import urlencode, urlparse, parse_qs

from o2_parser import resolve_credit_account, parse_credit_balances
from request_budget import RequestCancelled, RequestDeadlineExceeded
from test_credit_balances import (
    IDENTITY, REF, STANDARD_EXPIRY, BONUS_EXPIRY,
    customers, products, balances,
)


class SyntheticPlaywrightError(Exception):
    """Represent a browser transport failure without browser access."""


class EnrichmentProbe:
    """Execute the actual production helper with controlled dependencies."""

    def __init__(self):
        self.responses = {
            "customers": customers(),
            "dashboard-products": products(),
            "open-balances": [],
        }
        self.values = {
            "dashboard_ref": REF,
            "total_gb": 100,
            "remaining_gb": 50,
            "credit": 800,
        }
        self.seconds = 60
        self.calls = []
        self.drains = 0
        self.checkpoints = 0
        self.terminal = None
        self.response = {"status": 200, "data": balances()}
        self.fetch_action = lambda: None
        self.drain_action = lambda: None

        # Load the production helper without starting Qt or Playwright.
        path = Path(__file__).with_name("o2_client.py")
        tree = ast.parse(path.read_text(encoding="utf-8-sig"))
        worker, = [
            node for node in tree.body
            if isinstance(node, ast.FunctionDef)
            and node.name == "fetch_account_data"
        ]
        helper, = [
            node for node in ast.walk(worker)
            if isinstance(node, ast.FunctionDef)
            and node.name == "enrich_credit_balances"
        ]

        namespace = {
            "checkpoint": self.checkpoint,
            "drain_completed": self.drain,
            "account_responses": self.responses,
            "resolve_credit_account": resolve_credit_account,
            "parse_credit_balances": parse_credit_balances,
            "budget": self,
            "urlencode": urlencode,
            "api_origin": "https://api-a-moje.o2.cz",
            "fetch_api": self.fetch,
            "RequestCancelled": RequestCancelled,
            "RequestDeadlineExceeded": RequestDeadlineExceeded,
            "PlaywrightError": SyntheticPlaywrightError,
        }

        module = ast.Module(body=[helper], type_ignores=[])
        exec(compile(module, str(path), "exec"), namespace)
        self.enrich = namespace["enrich_credit_balances"]

    def checkpoint(self):
        self.checkpoints += 1
        if self.terminal is not None:
            raise self.terminal

    def drain(self):
        self.drains += 1
        self.drain_action()

    def remaining_seconds(self):
        return self.seconds

    def fetch(self, url, *, maximum_ms, attempts):
        self.calls.append((url, maximum_ms, attempts))
        self.fetch_action()
        return self.response

    def run(self):
        return self.enrich(self.values)


class CreditEnrichmentTests(unittest.TestCase):

    def setUp(self):
        self.probe = EnrichmentProbe()

    def assert_unknown(self, result):
        for key in (
            "credit", "credit_expiry_iso",
            "bonus_credit", "bonus_credit_expiry_iso",
        ):
            self.assertIsNone(result[key])
        self.assertEqual(result["credit_reported"], 800)

    def test_observed_balances(self):
        p = self.probe
        p.responses["open-balances"].append(balances())
        result = p.run()
        self.assertEqual(result["credit"], 700)
        self.assertEqual(result["bonus_credit"], 100)
        self.assertEqual(result["credit_expiry_iso"], STANDARD_EXPIRY)
        self.assertEqual(result["bonus_credit_expiry_iso"], BONUS_EXPIRY)
        self.assertEqual(result["credit_reported"], 800)
        self.assertEqual(p.calls, [])

    def test_identical_observed_snapshots(self):
        p = self.probe
        p.responses["open-balances"].extend([balances(), balances()])
        self.assertEqual(p.run()["credit"], 700)
        self.assertEqual(p.calls, [])

    def test_conflicting_observed_snapshots(self):
        p = self.probe
        p.responses["open-balances"].extend([
            balances(), balances(900, 200)
        ])
        self.assert_unknown(p.run())
        self.assertEqual(p.calls, [])

    def test_partial_observed_balance(self):
        p = self.probe
        payload = balances()
        del payload[0]["monetaryBalances"][1]
        p.responses["open-balances"].append(payload)
        result = p.run()
        self.assertEqual(result["credit"], 700)
        self.assertIsNone(result["bonus_credit"])
        self.assertEqual(p.calls, [])

    def test_zero_and_negative_balances(self):
        p = self.probe
        p.responses["open-balances"].append(balances(-50, 0))
        result = p.run()
        self.assertEqual(result["credit"], -50)
        self.assertEqual(result["bonus_credit"], 0)

    def test_missing_association(self):
        p = self.probe
        p.responses["customers"].clear()
        self.assert_unknown(p.run())
        self.assertEqual(p.calls, [])

    def test_insufficient_budget(self):
        p = self.probe
        p.seconds = 4.99
        self.assert_unknown(p.run())
        self.assertEqual(p.calls, [])

    def test_direct_request(self):
        p = self.probe
        result = p.run()
        self.assertEqual(result["credit"], 700)
        self.assertEqual(result["bonus_credit"], 100)
        self.assertEqual(len(p.calls), 1)

    def test_direct_request_policy(self):
        p = self.probe
        p.run()
        self.assertEqual(len(p.calls), 1)
        url, maximum_ms, attempts = p.calls[0]
        target = urlparse(url)
        self.assertEqual(target.scheme, "https")
        self.assertEqual(target.netloc, "api-a-moje.o2.cz")
        self.assertEqual(
            target.path, "/api/bffgw-crmfin/open-balances"
        )
        self.assertEqual(parse_qs(target.query), {
            "channel": ["PWSC"],
            "forceCheck": ["false"],
            "customerMasterSource": ["O2PRP"],
            "cuRefNoList": [IDENTITY[0]],
        })
        self.assertEqual(maximum_ms, 3000)
        self.assertEqual(attempts, 1)

    def test_association_changed_during_request(self):
        p = self.probe

        def change():
            p.responses["dashboard-products"][0][
                "dashboardProductList"
            ][0]["suRefNo"] = "synthetic-other"

        p.fetch_action = change
        self.assert_unknown(p.run())
        self.assertEqual(len(p.calls), 1)

    def test_wrong_subscription_response(self):
        p = self.probe
        p.response["data"][0]["suRefNo"] = "synthetic-other"
        self.assert_unknown(p.run())

    def test_optional_http_failure(self):
        p = self.probe
        p.response = {"status": 503}
        self.assert_unknown(p.run())
        self.assertEqual(len(p.calls), 1)

    def test_optional_browser_failure(self):
        p = self.probe

        def fail():
            raise SyntheticPlaywrightError("synthetic failure")

        p.fetch_action = fail
        self.assert_unknown(p.run())
        self.assertEqual(len(p.calls), 1)

    def test_pre_request_cancellation(self):
        p = self.probe
        p.terminal = RequestCancelled()
        with self.assertRaises(RequestCancelled):
            p.run()
        self.assertEqual(p.calls, [])

    def test_cancellation_during_request(self):
        p = self.probe

        def cancel():
            p.terminal = RequestCancelled()

        p.fetch_action = cancel
        with self.assertRaises(RequestCancelled):
            p.run()

    def test_deadline_during_request(self):
        p = self.probe

        def expire():
            p.terminal = RequestDeadlineExceeded()

        p.fetch_action = expire
        with self.assertRaises(RequestDeadlineExceeded):
            p.run()

    def test_original_values_preserved(self):
        p = self.probe
        original = dict(p.values)
        result = p.run()
        self.assertEqual(p.values, original)
        self.assertEqual(result["total_gb"], 100)
        self.assertEqual(result["remaining_gb"], 50)
        self.assertEqual(result["dashboard_ref"], REF)
        self.assertEqual(result["credit_reported"], 800)

    def test_no_association_identifiers_in_result(self):
        result = self.probe.run()
        self.assertEqual(set(result), {
            "dashboard_ref", "total_gb", "remaining_gb",
            "credit_reported", "credit", "credit_expiry_iso",
            "bonus_credit", "bonus_credit_expiry_iso",
        })
        for identifier in IDENTITY:
            self.assertNotIn(identifier, repr(result))


if __name__ == "__main__":
    unittest.main()
