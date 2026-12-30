"""Regression tests for shared authentication deadlines and cancellation."""
import inspect
import unittest

from o2_auth import login_automatically
from request_budget import RequestBudget, RequestCancelled, RequestDeadlineExceeded


class AuthProbe:
    def __init__(self, mode=None, seconds=120, buttons=True, tabs=True):
        self.mode = mode
        self.buttons = buttons
        self.tabs = tabs
        self.now = 0.0
        self.cancelled = False
        self.events = []
        self.url = "https://login-a-moje.o2.cz/"
        self.budget = RequestBudget(seconds, lambda: self.cancelled, clock=lambda: self.now)

    def record(self, operation, kind, timeout=None):
        self.events.append((operation, kind, timeout))
        if self.mode == "tab-cancel" and operation == "wait" and kind == "tab":
            self.cancelled = True
        elif self.mode == "tab-deadline" and operation == "wait" and kind == "tab":
            self.now = 120
        elif self.mode == "count-cancel" and operation == "count":
            self.cancelled = True
        elif self.mode == "fill-cancel" and operation == "fill":
            self.cancelled = True
        elif self.mode == "fill-deadline" and operation == "fill":
            self.now = 120
        elif self.mode == "click-cancel" and operation == "click" and kind == "button":
            self.cancelled = True
        elif self.mode == "press-cancel" and operation == "press":
            self.cancelled = True
        elif self.mode == "origin-change" and operation == "fill":
            self.url = "https://example.invalid/"

    def get_by_text(self, *args, **kwargs):
        # Protection markers are absent on the normal synthetic
        # login page. Do not confuse them with login tabs.
        markers = (
            "Request Rejected",
            "The requested URL was rejected",
            "This question is for testing whether you are a human visitor",
        )

        if args and args[0] in markers:
            class ProtectionLocator:
                def count(self):
                    return 0

            return ProtectionLocator()

        return Control(self, "tab")

    def locator(self, selector):
        kind = "button" if selector.startswith(("button", "input[type=" + chr(34) + "submit")) else "field"
        return Control(self, kind)

    def is_closed(self):
        return False

    def wait_for_load_state(self, *args, **kwargs):
        self.record("wait-load", "page", kwargs.get("timeout"))

    def wait_for_url(self, *args, **kwargs):
        self.record("wait-url", "page", kwargs.get("timeout"))

    def wait_for_timeout(self, ms):
        self.record("wait-ms", "page", ms)
        self.now += ms / 1000

    def authenticate(self):
        return login_automatically(self, ("synthetic-user", "synthetic-password"), budget=self.budget)

    def count_events(self, operation, kind=None):
        return sum(op == operation and (kind is None or k == kind) for op, k, _ in self.events)

    def submitted(self):
        return bool(self.count_events("click", "button") or self.count_events("press"))


class Control:
    def __init__(self, probe, kind):
        self.probe = probe
        self.kind = kind

    @property
    def first(self):
        return self

    def count(self):
        self.probe.record("count", self.kind)
        return 0 if self.kind == "button" and not self.probe.buttons else 1

    def nth(self, index):
        return self

    def is_visible(self, **kwargs):
        self.probe.record("visible", self.kind)
        return True

    def is_enabled(self, **kwargs):
        self.probe.record("enabled", self.kind, kwargs.get("timeout"))
        return True

    def wait_for(self, **kwargs):
        self.probe.record("wait", self.kind, kwargs.get("timeout"))
        if self.kind == "tab" and not self.probe.tabs:
            raise RuntimeError("Synthetic missing optional tab")

    def click(self, **kwargs):
        self.probe.record("click", self.kind, kwargs.get("timeout"))

    def fill(self, value, **kwargs):
        self.probe.record("fill", self.kind, kwargs.get("timeout"))

    def press(self, key, **kwargs):
        self.probe.record("press", self.kind, kwargs.get("timeout"))


class RequestAuthTests(unittest.TestCase):
    def test_successful_authentication(self):
        p = AuthProbe()
        self.assertTrue(p.authenticate())
        self.assertEqual(p.count_events("fill"), 2)
        self.assertEqual(p.count_events("click", "button"), 1)
        self.assertEqual(p.count_events("wait-url"), 1)

    def test_shared_budget_caps_operations(self):
        p = AuthProbe(seconds=2)
        self.assertTrue(p.authenticate())
        limits = [t for _, _, t in p.events if t is not None]
        self.assertTrue(limits)
        self.assertTrue(all(0 < t <= 2000 for t in limits))
        self.assertTrue(all(t <= 100 for op, _, t in p.events if op == "wait-ms"))
        self.assertTrue(all(t <= 1300 for op, _, t in p.events if op == "wait-url"))

    def test_cancel_before_authentication(self):
        p = AuthProbe()
        p.cancelled = True
        with self.assertRaises(RequestCancelled):
            p.authenticate()
        self.assertFalse(p.events)

    def test_cancel_after_tab_wait(self):
        p = AuthProbe("tab-cancel")
        with self.assertRaises(RequestCancelled):
            p.authenticate()
        self.assertEqual(p.count_events("click"), 0)
        self.assertEqual(p.count_events("fill"), 0)

    def test_deadline_after_tab_wait(self):
        p = AuthProbe("tab-deadline")
        with self.assertRaises(RequestDeadlineExceeded):
            p.authenticate()
        self.assertEqual(p.count_events("click"), 0)
        self.assertEqual(p.count_events("fill"), 0)

    def test_locator_lookup_propagates_cancellation(self):
        p = AuthProbe("count-cancel")
        with self.assertRaises(RequestCancelled):
            p.authenticate()
        self.assertEqual(p.count_events("enabled"), 0)

    def test_disallowed_origin_blocks_credentials(self):
        p = AuthProbe()
        p.url = "https://example.invalid/"
        with self.assertRaises(RuntimeError):
            p.authenticate()
        self.assertEqual(p.count_events("fill"), 0)
        self.assertFalse(p.submitted())

    def test_enter_fallback_uses_remaining_budget(self):
        p = AuthProbe(seconds=2, buttons=False)
        self.assertTrue(p.authenticate())
        self.assertEqual(p.count_events("press"), 1)
        self.assertEqual(p.count_events("click", "button"), 0)
        self.assertTrue(all(0 < t <= 1300 for op, _, t in p.events if op == "press"))

    def test_missing_optional_tabs_are_tolerated(self):
        p = AuthProbe(tabs=False)
        self.assertTrue(p.authenticate())
        self.assertEqual(p.count_events("fill"), 2)

    def test_cancel_during_fill(self):
        p = AuthProbe("fill-cancel")
        with self.assertRaises(RequestCancelled):
            p.authenticate()
        self.assertEqual(p.count_events("fill"), 1)
        self.assertFalse(p.submitted())

    def test_deadline_during_fill(self):
        p = AuthProbe("fill-deadline")
        with self.assertRaises(RequestDeadlineExceeded):
            p.authenticate()
        self.assertEqual(p.count_events("fill"), 1)
        self.assertFalse(p.submitted())

    def test_cancel_during_submit_click(self):
        p = AuthProbe("click-cancel")
        with self.assertRaises(RequestCancelled):
            p.authenticate()
        self.assertTrue(p.submitted())
        self.assertEqual(p.count_events("wait-url"), 0)

    def test_cancel_during_enter_fallback(self):
        p = AuthProbe("press-cancel", buttons=False)
        with self.assertRaises(RequestCancelled):
            p.authenticate()
        self.assertEqual(p.count_events("press"), 1)
        self.assertEqual(p.count_events("wait-url"), 0)

    def test_origin_change_blocks_further_credentials(self):
        p = AuthProbe("origin-change")
        try:
            p.authenticate()
        except RuntimeError:
            pass
        self.assertEqual(p.count_events("fill"), 1)
        self.assertFalse(p.submitted())

    def test_budget_is_mandatory_keyword_only(self):
        parameter = inspect.signature(login_automatically).parameters["budget"]
        self.assertIs(parameter.default, inspect.Parameter.empty)
        self.assertIs(parameter.kind, inspect.Parameter.KEYWORD_ONLY)


if __name__ == "__main__":
    unittest.main(verbosity=2)
