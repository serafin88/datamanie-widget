"""Integrated worker tests for prepaid credit enrichment."""

import unittest
from unittest.mock import patch
from urllib.parse import urlparse, parse_qs

import test_request_worker as harness
from test_credit_balances import (
    IDENTITY, REF, STANDARD_EXPIRY, BONUS_EXPIRY,
    customers, products, balances,
)


ORIGIN = "https://api-a-moje.o2.cz"
CUSTOMERS = "/api/bffgw-crm/customers"
PRODUCTS = "/api/bffgw-crm/dashboard-products"
BALANCES = "/api/bffgw-crmfin/open-balances"


class AccountResponse(harness.CallbackResponse):
    """Provide synthetic JSON through the existing callback lifecycle."""

    def __init__(self, endpoint, payload):
        super().__init__(url=ORIGIN + endpoint)
        self.payload = payload

    def json(self):
        self.reads += 1
        return self.payload


class CreditIntegrationTests(unittest.TestCase):
    """Exercise production worker and client code together."""

    def exercise(self, scenario):
        credit_only = scenario.startswith("credit-only-")
        tile_endpoint = (
            PRODUCTS + "/" + REF + "/tile"
        )

        # Supply identity evidence without usable allowance or tile credit.
        tile_payload = {"productCode": "-1900182"}
        if scenario in (
            "credit-only-invalid-identity",
            "credit-only-explicit-no-marker",
            "credit-only-explicit-no-association",
        ):
            tile_payload = {}
        elif scenario == "credit-only-auto-mismatch":
            tile_payload = {"productCode": "123"}

        probes = []
        original_context = harness.IntegratedContext.__init__

        class Probe(harness.IntegratedProbe):
            def __init__(self, mode, auth=False):
                super().__init__(mode, auth)

                if scenario in (
                    "credit-only-invalid-identity",
                    "credit-only-auto-valid",
                    "credit-only-auto-mismatch",
                    "credit-only-ambiguous",
                ):
                    self.dashboard_ref = "auto"
                self.api_calls = []
                self.account_callbacks = []
                probes.append(self)

        class Page(harness.IntegratedPage):
            def goto(self, url, **kwargs):
                p = self.probe
                p.events.append(("goto", kwargs["timeout"]))

                # Provide the subscription tile through normal callbacks.
                if credit_only:
                    response = AccountResponse(
                        tile_endpoint, dict(tile_payload)
                    )
                    p.callback(response)
                else:
                    p.callback(harness.CallbackResponse())

                if scenario == "credit-only-ambiguous":
                    p.callback(AccountResponse(
                        PRODUCTS + "/O2PRP.TARIFF.456/tile",
                        dict(tile_payload),
                    ))

                if scenario not in (
                    "missing-association",
                    "credit-only-missing-association",
                    "credit-only-explicit-no-association",
                ):
                    payloads = [
                        (CUSTOMERS, customers()[0]),
                        (PRODUCTS, products()[0]),
                    ]

                    if scenario in ("observed", "credit-only-observed"):
                        payloads.append((BALANCES, balances()))

                    if scenario == "conflicting":
                        payloads.extend([
                            (BALANCES, balances()),
                            (BALANCES, balances(900, 200)),
                        ])

                    for endpoint, payload in payloads:
                        response = AccountResponse(endpoint, payload)
                        p.account_callbacks.append(response)
                        p.callback(response)

            def evaluate(self, script, args):
                p = self.probe
                p.api_calls.append(dict(args))

                # Reject unexpected requests instead of hiding regressions.
                target = urlparse(args["url"])
                # Exercise the normal tile search before credit recovery.
                if (
                    credit_only
                    and (
                        target.path == tile_endpoint
                        or (
                            scenario == "credit-only-ambiguous"
                            and target.path
                            == PRODUCTS + "/O2PRP.TARIFF.456/tile"
                        )
                    )
                ):
                    if scenario == "credit-only-main-401":
                        return {"status": 401}
                    if scenario == "credit-only-main-403":
                        return {"status": 403}
                    if scenario == "credit-only-regular-priority":
                        return {"status": 200, "data": {
                            "productCode": "-1900182",
                            "balanceElementType": "data",
                            "balanceElementUOM": "kB",
                            "grantedAmount": 104857600,
                            "availableAmount": 52428800,
                        }}
                    return {"status": 200, "data": dict(tile_payload)}

                if target.path != BALANCES:
                    raise AssertionError("Unexpected API endpoint")

                # Optional credit failures must not publish empty records.
                if scenario == "credit-only-bonus-only":
                    payload = balances()
                    payload[0]["monetaryBalances"] = [
                        item for item in payload[0]["monetaryBalances"]
                        if item.get("monetaryBalanceType") == "PRP_BONUS"
                    ]
                    return {"status": 200, "data": payload}
                if scenario == "credit-only-zero":
                    return {"status": 200, "data": balances(0, 0)}
                if scenario == "credit-only-empty":
                    return {"status": 200, "data": []}
                if scenario == "credit-only-wrong-account":
                    payload = balances()
                    payload[0]["suRefNo"] = "synthetic-other"
                    return {"status": 200, "data": payload}
                if scenario == "credit-only-cancel":
                    p.cancel()
                if scenario == "credit-only-deadline":
                    p.expire()

                if scenario == "cancel":
                    p.cancel()
                elif scenario == "deadline":
                    p.expire()
                elif scenario == "http-failure":
                    return {"status": 503}
                elif scenario == "http-401":
                    return {"status": 401}
                elif scenario == "http-403":
                    return {"status": 403}
                elif scenario == "wrong-account":
                    payload = balances()
                    payload[0]["suRefNo"] = "synthetic-other"
                    return {"status": 200, "data": payload}

                return {"status": 200, "data": balances()}

        def context_init(context, probe):
            original_context(context, probe)
            context.pages = [Page(probe)]

        # Reuse the original worker harness without modifying it.
        with patch.object(harness, "IntegratedProbe", Probe):
            with patch.object(
                harness.IntegratedContext,
                "__init__",
                context_init,
            ):
                p = harness.exercise_integrated_worker(
                    "success",
                    real_parser=credit_only,
                    discover=(lambda payload: (
                        [REF, "O2PRP.TARIFF.456"]
                        if scenario == "credit-only-ambiguous"
                        else [REF]
                    )) if credit_only else None,
                )

        self.assertIs(p, probes[0])
        self.assertTrue(p.cleaned())

        # Every completed account response is consumed exactly once.
        for response in p.account_callbacks:
            self.assertEqual(response.reads, 1)

        return p

    def result(self, p):
        self.assertEqual(len(p.terminal()), 1)
        name, values = p.terminal()[0]
        self.assertEqual(name, "result")
        self.assertEqual(p.events[-2][0], "exit")
        self.assertEqual(values["dashboard_ref"], REF)
        self.assertEqual(values["value"], 60)

        # Account association identifiers must remain worker-local.
        for identifier in IDENTITY:
            self.assertNotIn(identifier, repr(values))

        return values

    def assert_classified(self, values):
        self.assertEqual(values["credit"], 700)
        self.assertEqual(values["bonus_credit"], 100)
        self.assertEqual(values["credit_expiry_iso"], STANDARD_EXPIRY)
        self.assertEqual(values["bonus_credit_expiry_iso"], BONUS_EXPIRY)

    def assert_unclassified(self, values):
        for key in (
            "credit", "credit_expiry_iso",
            "bonus_credit", "bonus_credit_expiry_iso",
        ):
            self.assertIsNone(values[key])

    def test_observed_credit_requires_no_extra_request(self):
        p = self.exercise("observed")
        self.assert_classified(self.result(p))
        self.assertEqual(p.api_calls, [])

    def test_direct_credit_request(self):
        p = self.exercise("direct")
        self.assert_classified(self.result(p))
        self.assertEqual(len(p.api_calls), 1)

        args = p.api_calls[0]
        target = urlparse(args["url"])

        self.assertEqual(target.scheme, "https")
        self.assertEqual(target.netloc, "api-a-moje.o2.cz")
        self.assertEqual(target.path, BALANCES)
        self.assertEqual(parse_qs(target.query), {
            "channel": ["PWSC"],
            "forceCheck": ["false"],
            "customerMasterSource": ["O2PRP"],
            "cuRefNoList": [IDENTITY[0]],
        })
        self.assertGreater(args["timeout"], 0)
        self.assertLessEqual(args["timeout"], 3000)

    def test_missing_association_prevents_request(self):
        p = self.exercise("missing-association")
        self.assert_unclassified(self.result(p))
        self.assertEqual(p.api_calls, [])

    def test_conflicting_observed_balances(self):
        p = self.exercise("conflicting")
        self.assert_unclassified(self.result(p))
        self.assertEqual(p.api_calls, [])

    def test_optional_http_failure_preserves_result(self):
        p = self.exercise("http-failure")
        self.assert_unclassified(self.result(p))
        self.assertEqual(len(p.api_calls), 1)

    def test_optional_401_preserves_successful_tile(self):
        p = self.exercise("http-401")
        self.assert_unclassified(self.result(p))
        self.assertEqual(len(p.api_calls), 1)

    def test_optional_403_preserves_successful_tile(self):
        p = self.exercise("http-403")
        self.assert_unclassified(self.result(p))
        self.assertEqual(len(p.api_calls), 1)

    def test_wrong_account_preserves_unclassified_result(self):
        p = self.exercise("wrong-account")
        self.assert_unclassified(self.result(p))
        self.assertEqual(len(p.api_calls), 1)

    def test_cancellation_prevents_publication(self):
        p = self.exercise("cancel")
        self.assertEqual(p.terminal(), [])
        self.assertEqual(len(p.api_calls), 1)

    def test_deadline_prevents_successful_publication(self):
        p = self.exercise("deadline")
        self.assertEqual(p.terminal(), [
            ("error", harness.RequestIntegratedTests.timeout_message)
        ])
        self.assertEqual(len(p.api_calls), 1)


    def credit_requests(self, p):
        return [
            args for args in p.api_calls
            if urlparse(args["url"]).path == BALANCES
        ]

    def real_result(self, p):
        self.assertEqual(len(p.terminal()), 1)
        name, values = p.terminal()[0]
        self.assertEqual(name, "result")
        self.assertEqual(p.events[-2][0], "exit")
        self.assertEqual(values["dashboard_ref"], REF)
        for identifier in IDENTITY:
            self.assertNotIn(identifier, repr(values))
        return values

    def assert_no_result(self, p):
        self.assertFalse(any(
            name == "result" for name, value in p.terminal()
        ))

    def test_credit_only_direct_recovery(self):
        p = self.exercise("credit-only-direct")
        values = self.real_result(p)
        self.assert_classified(values)
        self.assertIsNone(values["total_gb"])
        self.assertIsNone(values["remaining_gb"])
        self.assertIsNone(values["credit_reported"])
        self.assertEqual(len(self.credit_requests(p)), 1)

    def test_credit_only_observed_recovery(self):
        p = self.exercise("credit-only-observed")
        self.assert_classified(self.real_result(p))
        self.assertEqual(self.credit_requests(p), [])

    def test_credit_only_zero_is_valid(self):
        p = self.exercise("credit-only-zero")
        values = self.real_result(p)
        self.assertEqual(values["credit"], 0)
        self.assertEqual(values["bonus_credit"], 0)
        self.assertEqual(len(self.credit_requests(p)), 1)

    def test_credit_only_regular_candidate_has_priority(self):
        p = self.exercise("credit-only-regular-priority")
        values = self.real_result(p)
        self.assertEqual(values["total_gb"], 100)
        self.assertEqual(values["remaining_gb"], 50)
        self.assert_classified(values)
        self.assertEqual(len(self.credit_requests(p)), 1)

    def test_credit_only_missing_association(self):
        p = self.exercise("credit-only-missing-association")
        self.assert_no_result(p)
        self.assertEqual(self.credit_requests(p), [])

    def test_credit_only_invalid_identity(self):
        p = self.exercise("credit-only-invalid-identity")
        self.assert_no_result(p)
        self.assertEqual(self.credit_requests(p), [])

    def test_credit_only_wrong_account(self):
        p = self.exercise("credit-only-wrong-account")
        self.assert_no_result(p)
        self.assertEqual(len(self.credit_requests(p)), 1)

    def test_credit_only_empty_result_rejected(self):
        p = self.exercise("credit-only-empty")
        self.assert_no_result(p)
        self.assertEqual(len(self.credit_requests(p)), 1)

    def test_credit_only_main_authentication_failure(self):
        for status in (401, 403):
            with self.subTest(status=status):
                p = self.exercise("credit-only-main-" + str(status))
                self.assert_no_result(p)
                self.assertEqual(self.credit_requests(p), [])

    def test_credit_only_cancellation(self):
        p = self.exercise("credit-only-cancel")
        self.assertEqual(p.terminal(), [])
        self.assertEqual(len(self.credit_requests(p)), 1)

    def test_credit_only_deadline(self):
        p = self.exercise("credit-only-deadline")
        self.assertEqual(p.terminal(), [
            ("error", harness.RequestIntegratedTests.timeout_message)
        ])
        self.assertEqual(len(self.credit_requests(p)), 1)

    def test_credit_only_automatic_valid_identity(self):
        p = self.exercise("credit-only-auto-valid")
        self.assertEqual(p.dashboard_ref, "auto")
        self.assert_classified(self.real_result(p))
        self.assertEqual(len(self.credit_requests(p)), 1)

    def test_credit_only_automatic_tariff_mismatch(self):
        p = self.exercise("credit-only-auto-mismatch")
        self.assertEqual(p.dashboard_ref, "auto")
        self.assert_no_result(p)
        self.assertEqual(self.credit_requests(p), [])

    def test_credit_only_explicit_reference_without_marker(self):
        p = self.exercise("credit-only-explicit-no-marker")
        self.assertEqual(p.dashboard_ref, REF)
        self.assert_classified(self.real_result(p))
        self.assertEqual(len(self.credit_requests(p)), 1)

    def test_credit_only_explicit_reference_without_association(self):
        p = self.exercise("credit-only-explicit-no-association")
        self.assertEqual(p.dashboard_ref, REF)
        self.assert_no_result(p)
        self.assertEqual(self.credit_requests(p), [])

    def test_credit_only_ambiguous_candidates_rejected(self):
        p = self.exercise("credit-only-ambiguous")
        self.assertEqual(p.dashboard_ref, "auto")
        self.assert_no_result(p)
        self.assertEqual(self.credit_requests(p), [])

        # Verify that both candidates reached the tile search.
        from urllib.parse import urlparse
        paths = {
            urlparse(args["url"]).path
            for args in p.api_calls
        }
        self.assertIn(PRODUCTS + "/" + REF + "/tile", paths)
        self.assertIn(
            PRODUCTS + "/O2PRP.TARIFF.456/tile", paths
        )

    def test_credit_only_bonus_without_standard_balance(self):
        p = self.exercise("credit-only-bonus-only")
        values = self.real_result(p)
        self.assertIsNone(values["credit"])
        self.assertIsNone(values["credit_expiry_iso"])
        self.assertEqual(values["bonus_credit"], 100)
        self.assertEqual(
            values["bonus_credit_expiry_iso"], BONUS_EXPIRY
        )
        self.assertIsNone(values["total_gb"])
        self.assertIsNone(values["remaining_gb"])
        self.assertEqual(len(self.credit_requests(p)), 1)




if __name__ == "__main__":
    unittest.main()
