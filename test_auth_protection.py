"""Regression tests for remote authentication protection.

All browser observations and elapsed time are simulated.
No real browser, network connection or credentials are required.
"""

import unittest

from error_types import ErrorKind, OperationError
from o2_auth import (
    detect_auth_protection,
    require_no_auth_protection,
    wait_for_manual_verification,
)
from request_budget import (
    RequestBudget,
    RequestCancelled,
    RequestDeadlineExceeded,
)


LOGIN = "https://login-a-moje.o2.cz/cas-external/login"
DASHBOARD = "https://pwsc-a-moje.o2.cz/"
CAPTCHA = "This question is for testing whether you are a human visitor"
REJECTED = "Request Rejected"
REJECTED_DETAIL = "The requested URL was rejected"


class FakeClock:
    """Advance monotonic time without sleeping."""

    def __init__(self):
        self.now = 0.0
        self.cancelled = False

    def __call__(self):
        return self.now

    def advance(self, seconds):
        self.now += seconds

    def budget(self, seconds=120):
        return RequestBudget(
            seconds,
            lambda: self.cancelled,
            clock=self,
        )


class FakeLocator:
    """Expose only the locator operations required by the detector."""

    def __init__(self, visibility, on_visible=None):
        self.visibility = visibility
        self.on_visible = on_visible

    def count(self):
        return len(self.visibility)

    def nth(self, index):
        return FakeLocator(
            [self.visibility[index]],
            self.on_visible,
        )

    def is_visible(self):
        if self.on_visible is not None:
            self.on_visible()
        return self.visibility[0]


class FakePage:
    """Model browser observations without implementing form interaction."""

    def __init__(self, clock, url=LOGIN):
        self.clock = clock
        self.url = url
        self.closed = False
        self.markers = {}
        self.queries = []
        self.waits = []
        self.on_visible = None
        self.on_wait = None
        self.on_query = None

    def is_closed(self):
        return self.closed

    def get_by_text(self, text, *, exact):
        self.queries.append((text, exact))

        if self.on_query is not None:
            self.on_query(text)

        return FakeLocator(
            self.markers.get(text, []),
            self.on_visible,
        )

    def wait_for_timeout(self, milliseconds):
        self.waits.append(milliseconds)
        self.clock.advance(milliseconds / 1000)

        if self.on_wait is not None:
            self.on_wait()


class ProtectionTestCase(unittest.TestCase):
    """Provide isolated browser state and deterministic request budgets."""

    def setUp(self):
        self.clock = FakeClock()
        self.page = FakePage(self.clock)
        self.budget = self.clock.budget()

    def assert_kind(self, kind, operation, *args):
        with self.assertRaises(OperationError) as caught:
            operation(*args)
        self.assertIs(caught.exception.kind, kind)


class ProtectionDetectionTests(ProtectionTestCase):

    def detect(self):
        return detect_auth_protection(self.page, self.budget)

    def test_normal_login_page(self):
        self.assertIsNone(self.detect())

    def test_normal_dashboard(self):
        self.page.url = DASHBOARD
        self.assertIsNone(self.detect())

    def test_visible_captcha(self):
        self.page.markers[CAPTCHA] = [True]
        self.assertIs(self.detect(), ErrorKind.CAPTCHA_REQUIRED)
        self.assertIn((CAPTCHA, False), self.page.queries)

    def test_visible_rejection_heading(self):
        self.page.markers[REJECTED] = [True]
        self.assertIs(self.detect(), ErrorKind.REQUEST_BLOCKED)
        self.assertIn((REJECTED, True), self.page.queries)

    def test_visible_rejection_detail(self):
        self.page.markers[REJECTED_DETAIL] = [True]
        self.assertIs(self.detect(), ErrorKind.REQUEST_BLOCKED)
        self.assertIn((REJECTED_DETAIL, False), self.page.queries)

    def test_rejection_takes_precedence(self):
        self.page.markers[CAPTCHA] = [True]
        self.page.markers[REJECTED] = [True]
        self.assertIs(self.detect(), ErrorKind.REQUEST_BLOCKED)

    def test_hidden_markers_ignored(self):
        self.page.markers[CAPTCHA] = [False]
        self.page.markers[REJECTED] = [False]
        self.assertIsNone(self.detect())

    def test_second_visible_match_detected(self):
        self.page.markers[CAPTCHA] = [False, True]
        self.assertIs(self.detect(), ErrorKind.CAPTCHA_REQUIRED)

    def test_locator_inspection_is_bounded(self):
        # The sixth match is deliberately outside the inspection limit.
        self.page.markers[CAPTCHA] = [False] * 5 + [True]
        self.assertIsNone(self.detect())

    def test_untrusted_origins_not_inspected(self):
        for url in (
            "http://login-a-moje.o2.cz/",
            "https://login-a-moje.o2.cz.example.invalid/",
            "https://example.invalid/",
            "https://login-a-moje.o2.cz@example.invalid/",
        ):
            with self.subTest(url=url):
                self.page.url = url
                self.page.markers[CAPTCHA] = [True]
                self.assertIsNone(self.detect())
                self.assertEqual(self.page.queries, [])

    def test_closed_page_not_inspected(self):
        self.page.closed = True
        self.assertIsNone(self.detect())
        self.assertEqual(self.page.queries, [])

    def test_navigation_invalidates_observation(self):
        self.page.markers[CAPTCHA] = [True]
        self.page.on_visible = lambda: setattr(
            self.page, "url", DASHBOARD
        )
        self.assertIsNone(self.detect())

    def test_locator_failure_does_not_invent_protection(self):
        def fail(text):
            raise RuntimeError("Synthetic locator failure")

        self.page.on_query = fail
        self.assertIsNone(self.detect())

    def test_cancellation_during_inspection_propagates(self):
        self.page.markers[CAPTCHA] = [True]
        self.page.on_visible = lambda: setattr(
            self.clock, "cancelled", True
        )
        with self.assertRaises(RequestCancelled):
            self.detect()

    def test_deadline_during_inspection_propagates(self):
        self.page.markers[CAPTCHA] = [True]
        self.page.on_visible = lambda: self.clock.advance(120)

        with self.assertRaises(RequestDeadlineExceeded):
            self.detect()

    def test_guard_allows_normal_page(self):
        self.assertIsNone(
            require_no_auth_protection(self.page, self.budget)
        )

    def test_guard_raises_typed_captcha(self):
        self.page.markers[CAPTCHA] = [True]
        self.assert_kind(
            ErrorKind.CAPTCHA_REQUIRED,
            require_no_auth_protection,
            self.page,
            self.budget,
        )

    def test_guard_raises_typed_rejection(self):
        self.page.markers[REJECTED] = [True]
        self.assert_kind(
            ErrorKind.REQUEST_BLOCKED,
            require_no_auth_protection,
            self.page,
            self.budget,
        )


class ManualVerificationTests(ProtectionTestCase):

    def wait(self):
        return wait_for_manual_verification(
            self.page, self.budget
        )

    def test_dashboard_redirect_completes_wait(self):
        self.page.markers[CAPTCHA] = [True]

        def complete():
            self.page.markers.clear()
            self.page.url = DASHBOARD

        self.page.on_wait = complete
        self.assertIsNone(self.wait())
        self.assertTrue(self.page.waits)

    def test_login_without_challenge_does_not_complete(self):
        # Removing the challenge alone is not a dashboard redirect.
        self.budget = self.clock.budget(1)
        self.assert_kind(ErrorKind.CAPTCHA_REQUIRED, self.wait)
        self.assertTrue(self.page.waits)

    def test_dashboard_with_challenge_does_not_complete(self):
        self.page.url = DASHBOARD
        self.page.markers[CAPTCHA] = [True]
        self.budget = self.clock.budget(1)
        self.assert_kind(ErrorKind.CAPTCHA_REQUIRED, self.wait)

    def test_rejection_terminates_wait(self):
        self.page.markers[REJECTED] = [True]
        self.assert_kind(ErrorKind.REQUEST_BLOCKED, self.wait)
        self.assertEqual(self.page.waits, [])

    def test_rejection_during_wait(self):
        self.page.markers[CAPTCHA] = [True]

        def reject():
            self.page.markers[REJECTED] = [True]

        self.page.on_wait = reject
        self.assert_kind(ErrorKind.REQUEST_BLOCKED, self.wait)

    def test_untrusted_origin_terminates_wait(self):
        self.page.url = "https://example.invalid/"
        self.assert_kind(ErrorKind.LOGIN_ORIGIN_BLOCKED, self.wait)
        self.assertEqual(self.page.waits, [])

    def test_closed_window_terminates_wait(self):
        self.page.closed = True
        self.assert_kind(ErrorKind.CAPTCHA_REQUIRED, self.wait)

    def test_window_closed_during_wait(self):
        self.page.on_wait = lambda: setattr(
            self.page, "closed", True
        )
        self.assert_kind(ErrorKind.CAPTCHA_REQUIRED, self.wait)

    def test_cancellation_during_wait_propagates(self):
        self.page.on_wait = lambda: setattr(
            self.clock, "cancelled", True
        )
        with self.assertRaises(RequestCancelled):
            self.wait()

    def test_manual_timeout_is_not_transient_error(self):
        self.page.markers[CAPTCHA] = [True]

        with self.assertRaises(OperationError) as caught:
            with self.budget.manual_verification():
                self.page.on_wait = lambda: self.clock.advance(300)
                self.wait()

        self.assertIs(caught.exception.kind, ErrorKind.CAPTCHA_REQUIRED)
        self.assertEqual(self.budget.remaining_seconds(), 120)


class ManualBudgetTests(ProtectionTestCase):

    def test_shared_budget_identity(self):
        with self.budget.manual_verification() as manual:
            self.assertIs(manual, self.budget)
            self.assertEqual(manual.remaining_seconds(), 300)

    def test_existing_callbacks_observe_manual_deadline(self):
        checkpoint = self.budget.checkpoint

        with self.budget.manual_verification():
            self.clock.advance(150)
            checkpoint()
            self.assertEqual(self.budget.remaining_seconds(), 150)

    def test_ordinary_remaining_time_restored(self):
        self.clock.advance(25)

        with self.budget.manual_verification():
            self.clock.advance(200)

        self.assertEqual(self.budget.remaining_seconds(), 95)

    def test_manual_window_cannot_be_repeated(self):
        with self.budget.manual_verification():
            pass

        with self.assertRaises(RuntimeError):
            with self.budget.manual_verification():
                self.fail("Repeated manual window was accepted")

    def test_nested_manual_window_rejected(self):
        with self.budget.manual_verification():
            with self.assertRaises(RuntimeError):
                with self.budget.manual_verification():
                    self.fail("Nested manual window was accepted")

    def test_manual_deadline_and_restoration(self):
        self.clock.advance(20)

        with self.assertRaises(RequestDeadlineExceeded):
            with self.budget.manual_verification():
                self.clock.advance(300)
                self.budget.checkpoint()

        self.assertEqual(self.budget.remaining_seconds(), 100)

    def test_expired_ordinary_budget_cannot_be_extended(self):
        self.clock.advance(120)

        with self.assertRaises(RequestDeadlineExceeded):
            with self.budget.manual_verification():
                self.fail("Expired budget was extended")

    def test_cancellation_preserved(self):
        with self.assertRaises(RequestCancelled):
            with self.budget.manual_verification():
                self.clock.cancelled = True
                self.budget.checkpoint()

        with self.assertRaises(RequestCancelled):
            self.budget.checkpoint()

    def test_unrelated_failure_restores_ordinary_budget(self):
        self.clock.advance(30)

        with self.assertRaises(ValueError):
            with self.budget.manual_verification():
                self.clock.advance(200)
                raise ValueError("Synthetic failure")

        self.assertEqual(self.budget.remaining_seconds(), 90)

    def test_context_exit_enforces_manual_deadline(self):
        with self.assertRaises(RequestDeadlineExceeded):
            with self.budget.manual_verification():
                self.clock.advance(300)

        self.assertEqual(self.budget.remaining_seconds(), 120)




class AutomaticLoginProtectionTests(ProtectionTestCase):
    """Exercise the real login flow with existing synthetic controls."""

    def exercise(self, marker, kind, during_tab=False):
        from test_request_auth import AuthProbe

        probe = AuthProbe()
        original_query = probe.get_by_text

        def query(text, **kwargs):
            if text == marker:
                active = not during_tab or bool(
                    probe.count_events("wait", "tab")
                )
                return FakeLocator([True] if active else [])
            return original_query(text, **kwargs)

        probe.get_by_text = query

        self.assert_kind(kind, probe.authenticate)
        self.assertEqual(probe.count_events("fill"), 0)
        self.assertEqual(probe.count_events("click"), 0)
        self.assertEqual(probe.count_events("press"), 0)

        if during_tab:
            self.assertGreater(
                probe.count_events("wait", "tab"), 0
            )

    def test_initial_captcha_prevents_interaction(self):
        self.exercise(CAPTCHA, ErrorKind.CAPTCHA_REQUIRED)

    def test_initial_rejection_prevents_interaction(self):
        self.exercise(REJECTED, ErrorKind.REQUEST_BLOCKED)

    def test_captcha_before_tab_click_prevents_interaction(self):
        self.exercise(
            CAPTCHA, ErrorKind.CAPTCHA_REQUIRED, during_tab=True
        )

    def test_rejection_before_tab_click_prevents_interaction(self):
        self.exercise(
            REJECTED, ErrorKind.REQUEST_BLOCKED, during_tab=True
        )


class ClientProtectionProbe:
    """Execute actual nested client functions with isolated dependencies.

    Production function bodies remain unchanged. Browser I/O and
    enrichment are isolated test boundaries.
    """

    def __init__(self, visible=False):
        import ast
        from pathlib import Path
        from o2_auth import is_trusted_origin

        self.clock = FakeClock()
        self.page = FakePage(self.clock, DASHBOARD)
        self.budget = self.clock.budget()
        self.calls = []
        self.enrich_calls = []
        self.manual_calls = []
        self.response = {"status": 200, "data": {"value": 60}}
        self.api_action = lambda: self.response
        self.enrich_action = lambda values: dict(values)
        self.manual_action = lambda: None

        def evaluate(script, arguments):
            self.calls.append(dict(arguments))
            return self.api_action()

        def enrich(values):
            self.enrich_calls.append(dict(values))
            return self.enrich_action(values)

        def manual(page, budget):
            self.manual_calls.append(budget)
            self.manual_action()
            wait_for_manual_verification(page, budget)

        self.page.evaluate = evaluate

        source = Path(__file__).with_name(
            "o2_client.py"
        ).read_text(encoding="utf-8-sig")

        tree = ast.parse(source)
        fetch, = [
            node for node in tree.body
            if isinstance(node, ast.FunctionDef)
            and node.name == "fetch_account_data"
        ]

        names = (
            "handle_auth_protection",
            "check_auth_protection",
            "require_result_session",
            "fetch_api",
            "finalize_result",
        )

        functions = []

        for name in names:
            node, = [
                node for node in ast.walk(fetch)
                if isinstance(node, ast.FunctionDef)
                and node.name == name
            ]
            functions.append(node)

        # Reconstruct the original nonlocal verification state.
        # Build the factory using actual newline characters.
        factory_source = chr(10).join((
            "def factory():",
            "    manual_verification_started = False",
            "    manual_verification_completed = False",
            "    def state():",
            "        return (manual_verification_started, "
            "manual_verification_completed)",
        ))

        factory = ast.parse(factory_source).body[0]
        factory.body.extend(functions)
        factory.body.append(
            ast.Return(
                value=ast.Tuple(
                    elts=[
                        ast.Name(id=name, ctx=ast.Load())
                        for name in (
                            "check_auth_protection",
                            "fetch_api",
                            "finalize_result",
                            "state",
                        )
                    ],
                    ctx=ast.Load(),
                )
            )
        )

        module = ast.fix_missing_locations(
            ast.Module(body=[factory], type_ignores=[])
        )

        namespace = {
            "page": self.page,
            "budget": self.budget,
            "checkpoint": self.budget.checkpoint,
            "show_browser": visible,
            "ErrorKind": ErrorKind,
            "OperationError": OperationError,
            "RequestCancelled": RequestCancelled,
            "RequestDeadlineExceeded": RequestDeadlineExceeded,
            "is_trusted_origin": is_trusted_origin,
            "require_no_auth_protection": require_no_auth_protection,
            "wait_for_manual_verification": manual,
            "enrich_credit_balances": enrich,
        }

        exec(
            compile(module, "o2_client.py:protection", "exec"),
            namespace,
        )

        (
            self.check,
            self.fetch,
            self.finalize,
            self.state,
        ) = namespace["factory"]()

    def protect(self, marker):
        self.page.markers[marker] = [True]

    def complete_verification(self):
        self.page.markers.clear()
        self.page.url = DASHBOARD


class ClientManualProtectionTests(ProtectionTestCase):

    def test_headless_captcha_is_terminal(self):
        probe = ClientProtectionProbe()
        probe.protect(CAPTCHA)
        self.assert_kind(ErrorKind.CAPTCHA_REQUIRED, probe.check)
        self.assertEqual(probe.manual_calls, [])
        self.assertEqual(probe.state(), (False, False))

    def test_headless_rejection_is_terminal(self):
        probe = ClientProtectionProbe()
        probe.protect(REJECTED)
        self.assert_kind(ErrorKind.REQUEST_BLOCKED, probe.check)
        self.assertEqual(probe.manual_calls, [])

    def test_visible_rejection_does_not_start_verification(self):
        probe = ClientProtectionProbe(visible=True)
        probe.protect(REJECTED)
        self.assert_kind(ErrorKind.REQUEST_BLOCKED, probe.check)
        self.assertEqual(probe.manual_calls, [])

    def test_visible_verification_uses_shared_budget_once(self):
        probe = ClientProtectionProbe(visible=True)
        probe.page.url = LOGIN
        probe.protect(CAPTCHA)
        probe.page.on_wait = probe.complete_verification

        probe.check()

        self.assertEqual(probe.manual_calls, [probe.budget])
        self.assertEqual(probe.state(), (True, True))
        self.assertAlmostEqual(
            probe.budget.remaining_seconds(), 120
        )

        probe.protect(CAPTCHA)
        self.assert_kind(ErrorKind.CAPTCHA_REQUIRED, probe.check)
        self.assertEqual(len(probe.manual_calls), 1)

    def test_visible_verification_timeout_is_terminal(self):
        probe = ClientProtectionProbe(visible=True)
        probe.protect(CAPTCHA)
        probe.page.on_wait = lambda: probe.clock.advance(300)

        self.assert_kind(ErrorKind.CAPTCHA_REQUIRED, probe.check)
        self.assertEqual(probe.state(), (True, False))
        self.assertAlmostEqual(
            probe.budget.remaining_seconds(), 120
        )

    def test_visible_verification_cancellation_propagates(self):
        probe = ClientProtectionProbe(visible=True)
        probe.protect(CAPTCHA)
        probe.page.on_wait = lambda: setattr(
            probe.clock, "cancelled", True
        )

        with self.assertRaises(RequestCancelled):
            probe.check()

        self.assertEqual(probe.state(), (True, False))
        self.assertEqual(len(probe.manual_calls), 1)


class ClientApiProtectionTests(ProtectionTestCase):

    API = "https://api-a-moje.o2.cz/test"

    def test_normal_api_response_preserved(self):
        probe = ClientProtectionProbe()
        self.assertEqual(probe.fetch(self.API), probe.response)
        self.assertEqual(len(probe.calls), 1)

    def exercise_protection(self, marker, kind, after, attempts):
        probe = ClientProtectionProbe()

        if after:
            def action():
                probe.protect(marker)
                return probe.response

            probe.api_action = action
        else:
            probe.protect(marker)

        with self.assertRaises(OperationError) as caught:
            probe.fetch(self.API, attempts=attempts)

        self.assertIs(caught.exception.kind, kind)
        self.assertEqual(len(probe.calls), int(after))
        self.assertEqual(probe.page.waits, [])
        self.assertEqual(probe.manual_calls, [])

    def test_captcha_before_api(self):
        self.exercise_protection(
            CAPTCHA, ErrorKind.CAPTCHA_REQUIRED, False, 3
        )

    def test_rejection_before_api(self):
        self.exercise_protection(
            REJECTED, ErrorKind.REQUEST_BLOCKED, False, 3
        )

    def test_captcha_after_api_prevents_retry(self):
        self.exercise_protection(
            CAPTCHA, ErrorKind.CAPTCHA_REQUIRED, True, 3
        )

    def test_rejection_after_api_prevents_retry(self):
        self.exercise_protection(
            REJECTED, ErrorKind.REQUEST_BLOCKED, True, 3
        )

    def test_optional_api_preserves_captcha(self):
        self.exercise_protection(
            CAPTCHA, ErrorKind.CAPTCHA_REQUIRED, True, 1
        )

    def test_optional_api_preserves_rejection(self):
        self.exercise_protection(
            REJECTED, ErrorKind.REQUEST_BLOCKED, True, 1
        )

    def test_optional_api_timeout_is_bounded(self):
        probe = ClientProtectionProbe()
        probe.fetch(self.API, maximum_ms=3000, attempts=1)
        self.assertEqual(len(probe.calls), 1)
        self.assertEqual(probe.calls[0]["timeout"], 3000)

    def test_untrusted_api_origin_not_evaluated(self):
        probe = ClientProtectionProbe()
        result = probe.fetch("https://example.invalid/")
        self.assertEqual(result["error"], "origin_rejected")
        self.assertEqual(probe.calls, [])

    def test_login_page_not_used_for_api(self):
        probe = ClientProtectionProbe()
        probe.page.url = LOGIN
        self.assertEqual(probe.fetch(self.API)["status"], 0)
        self.assertEqual(probe.calls, [])

    def test_api_cancellation_propagates(self):
        probe = ClientProtectionProbe()

        def action():
            probe.clock.cancelled = True
            return probe.response

        probe.api_action = action

        with self.assertRaises(RequestCancelled):
            probe.fetch(self.API)

        self.assertEqual(len(probe.calls), 1)

    def test_api_deadline_propagates(self):
        probe = ClientProtectionProbe()

        def action():
            probe.clock.advance(120)
            return probe.response

        probe.api_action = action

        with self.assertRaises(RequestDeadlineExceeded):
            probe.fetch(self.API)

        self.assertEqual(len(probe.calls), 1)


class ClientResultProtectionTests(ProtectionTestCase):

    def test_normal_result_is_returned(self):
        probe = ClientProtectionProbe()
        values = {"remaining_gb": 60}
        self.assertEqual(probe.finalize(values), values)
        self.assertEqual(probe.enrich_calls, [values])

    def exercise_protection(self, marker, kind, after):
        probe = ClientProtectionProbe()

        if after:
            def enrich(values):
                probe.protect(marker)
                return values

            probe.enrich_action = enrich
        else:
            probe.protect(marker)

        self.assert_kind(
            kind, probe.finalize, {"remaining_gb": 60}
        )
        self.assertEqual(len(probe.enrich_calls), int(after))
        self.assertEqual(probe.manual_calls, [])

    def test_captcha_before_enrichment(self):
        self.exercise_protection(
            CAPTCHA, ErrorKind.CAPTCHA_REQUIRED, False
        )

    def test_rejection_before_enrichment(self):
        self.exercise_protection(
            REJECTED, ErrorKind.REQUEST_BLOCKED, False
        )

    def test_captcha_after_enrichment(self):
        self.exercise_protection(
            CAPTCHA, ErrorKind.CAPTCHA_REQUIRED, True
        )

    def test_rejection_after_enrichment(self):
        self.exercise_protection(
            REJECTED, ErrorKind.REQUEST_BLOCKED, True
        )

    def test_unconfirmed_result_origin_rejected(self):
        for url in (
            LOGIN,
            "http://pwsc-a-moje.o2.cz/",
            "https://pwsc-a-moje.o2.cz.example.invalid/",
            "https://example.invalid/",
        ):
            with self.subTest(url=url):
                probe = ClientProtectionProbe()
                probe.page.url = url

                self.assert_kind(
                    ErrorKind.LOGIN_UNCONFIRMED,
                    probe.finalize,
                    {"remaining_gb": 60},
                )
                self.assertEqual(probe.enrich_calls, [])

    def test_redirect_during_enrichment_rejects_result(self):
        probe = ClientProtectionProbe()

        def enrich(values):
            probe.page.url = LOGIN
            return values

        probe.enrich_action = enrich

        self.assert_kind(
            ErrorKind.LOGIN_UNCONFIRMED,
            probe.finalize,
            {"remaining_gb": 60},
        )
        self.assertEqual(len(probe.enrich_calls), 1)

    def test_typed_enrichment_error_is_preserved(self):
        for kind in (
            ErrorKind.CAPTCHA_REQUIRED,
            ErrorKind.REQUEST_BLOCKED,
        ):
            with self.subTest(kind=kind):
                probe = ClientProtectionProbe()

                def enrich(values):
                    raise OperationError(kind, "Synthetic protection")

                probe.enrich_action = enrich

                self.assert_kind(
                    kind, probe.finalize, {"remaining_gb": 60}
                )
                self.assertEqual(len(probe.enrich_calls), 1)




class WorkerProtectionSignalTests(ProtectionTestCase):
    """Verify typed protection errors at the production worker boundary."""

    def exercise(self, kind):
        import app
        from unittest.mock import Mock

        worker = Mock()
        worker.isInterruptionRequested.return_value = False
        worker._fetch.side_effect = OperationError(
            kind, "Synthetic authentication protection"
        )

        app.FetchThread.run(worker)

        worker.error.emit.assert_called_once_with(kind.value)
        worker.result.emit.assert_not_called()
        worker._fetch.assert_called_once()
        self.assertIsNone(worker.transient_failure)

    def test_worker_preserves_captcha(self):
        self.exercise(ErrorKind.CAPTCHA_REQUIRED)

    def test_worker_preserves_request_rejection(self):
        self.exercise(ErrorKind.REQUEST_BLOCKED)

    def test_worker_preserves_login_rejection(self):
        self.exercise(ErrorKind.LOGIN_REJECTED)


class QtWidgetProtectionTests(unittest.TestCase):
    """Exercise real widget methods and queued Qt worker signals."""

    # Reuse the isolated Qt fixture without inheriting existing tests.
    from test_worker_lifecycle import QtWorkerLifecycleTests as _fixture

    setUpClass = _fixture.__dict__["setUpClass"]
    setUp = _fixture.setUp
    until = _fixture.until
    dispose = _fixture.dispose

    def start_worker(self, action, *, explicit=False):
        self.worker_actions.append(action)
        self.widget.refresh(explicit=explicit)

        self.until(
            lambda: self.widget.fetcher is not None
            and self.widget.fetcher.entered.is_set()
        )

        return self.widget.fetcher

    def finish_worker(self, worker):
        worker.release.set()
        self.until(lambda: self.widget.fetcher is None)
        self.assertFalse(self.widget.fetching)

    def enter_hold(self, kind):
        w = self.widget

        def action(worker):
            worker.error.emit(kind.value)

        worker = self.start_worker(action)
        self.finish_worker(worker)

        self.assertEqual(w._auth_protection_hold, kind.value)
        self.assertFalse(w.timer.isActive())
        self.assertFalse(w._refresh_pending)
        self.assertEqual(w._transient_failures, 0)
        self.assertEqual(w.values.get("remaining_gb"), 60)

    def assert_hold(self, kind=ErrorKind.CAPTCHA_REQUIRED):
        self.assertEqual(
            self.widget._auth_protection_hold, kind.value
        )
        self.assertFalse(self.widget.timer.isActive())

    def test_captcha_stops_automatic_refresh(self):
        self.enter_hold(ErrorKind.CAPTCHA_REQUIRED)

    def test_request_rejection_stops_automatic_refresh(self):
        self.enter_hold(ErrorKind.REQUEST_BLOCKED)

    def test_login_rejection_stops_automatic_refresh(self):
        self.enter_hold(ErrorKind.LOGIN_REJECTED)

    def test_automatic_refresh_cannot_bypass_hold(self):
        self.enter_hold(ErrorKind.CAPTCHA_REQUIRED)

        self.widget.refresh()
        self.widget._restart_refresh_timer()
        self.qt.processEvents()

        self.assertEqual(len(self.workers), 1)
        self.assertIsNone(self.widget.fetcher)
        self.assert_hold()

    def test_pause_resume_does_not_release_hold(self):
        self.enter_hold(ErrorKind.CAPTCHA_REQUIRED)

        self.widget.toggle_pause()
        self.assertTrue(self.widget.paused)

        self.widget.toggle_pause()
        self.assertFalse(self.widget.paused)

        self.qt.processEvents()

        self.assertEqual(len(self.workers), 1)
        self.assertFalse(self.widget._refresh_pending)
        self.assert_hold()

    def test_pending_refresh_discarded_on_protection(self):
        w = self.widget

        def action(worker):
            worker.error.emit(ErrorKind.CAPTCHA_REQUIRED.value)

        worker = self.start_worker(action)
        w._refresh_pending = True
        self.finish_worker(worker)

        self.assertEqual(len(self.workers), 1)
        self.assertFalse(w._refresh_pending)
        self.assert_hold()

    def test_explicit_recovery_does_not_overlap_worker(self):
        self.enter_hold(ErrorKind.CAPTCHA_REQUIRED)
        w = self.widget

        def action(worker):
            worker.error.emit(ErrorKind.CAPTCHA_REQUIRED.value)

        worker = self.start_worker(action, explicit=True)

        w.refresh(explicit=True)
        w.refresh_visible()
        w.refresh()

        self.qt.processEvents()

        self.assertIs(w.fetcher, worker)
        self.assertEqual(len(self.workers), 2)
        self.assert_hold()

        self.finish_worker(worker)
        self.assert_hold()

    def test_failed_explicit_recovery_preserves_hold(self):
        self.enter_hold(ErrorKind.CAPTCHA_REQUIRED)

        def action(worker):
            worker.error.emit(ErrorKind.LOGIN_UNCONFIRMED.value)

        worker = self.start_worker(action, explicit=True)
        self.finish_worker(worker)

        self.assert_hold()
        self.assertEqual(len(self.workers), 2)

    def test_new_protection_updates_existing_hold(self):
        self.enter_hold(ErrorKind.CAPTCHA_REQUIRED)

        def action(worker):
            worker.error.emit(ErrorKind.REQUEST_BLOCKED.value)

        worker = self.start_worker(action, explicit=True)
        self.finish_worker(worker)

        self.assert_hold(ErrorKind.REQUEST_BLOCKED)

    def test_visible_recovery_restores_browser_preference(self):
        from unittest.mock import patch

        self.enter_hold(ErrorKind.CAPTCHA_REQUIRED)
        w = self.widget
        w.show_browser = False

        observed = []
        original_refresh = w.refresh

        def observe(*, explicit=False):
            observed.append((w.show_browser, explicit))
            return original_refresh(explicit=explicit)

        def action(worker):
            worker.error.emit(ErrorKind.CAPTCHA_REQUIRED.value)

        self.worker_actions.append(action)

        with patch.object(w, "refresh", side_effect=observe):
            w.refresh_visible()

        self.assertEqual(observed, [(True, True)])
        self.assertFalse(w.show_browser)

        self.until(
            lambda: w.fetcher is not None
            and w.fetcher.entered.is_set()
        )

        self.finish_worker(w.fetcher)
        self.assert_hold()

    def test_invalid_result_does_not_release_hold(self):
        self.enter_hold(ErrorKind.CAPTCHA_REQUIRED)

        def action(worker):
            worker.result.emit({})

        worker = self.start_worker(action, explicit=True)
        self.finish_worker(worker)

        self.assert_hold()
        self.assertEqual(
            self.widget.values.get("remaining_gb"), 60
        )

    def test_account_mismatch_does_not_release_hold(self):
        self.enter_hold(ErrorKind.CAPTCHA_REQUIRED)

        def action(worker):
            worker.result.emit(
                dict(self.previous, phone="420123456789")
            )

        worker = self.start_worker(action, explicit=True)
        self.finish_worker(worker)

        self.assert_hold()
        self.assertEqual(
            self.widget.values.get("remaining_gb"), 60
        )

    def test_cache_failure_does_not_release_hold(self):
        import app
        from unittest.mock import patch

        self.enter_hold(ErrorKind.CAPTCHA_REQUIRED)
        previous_cache = app.CACHE.read_bytes()

        def action(worker):
            worker.result.emit(
                dict(self.previous, remaining_gb=50)
            )

        worker = self.start_worker(action, explicit=True)

        # A valid response alone is insufficient when persistence fails.
        with patch.object(
            app, "write_json",
            side_effect=OSError("Synthetic cache failure"),
        ):
            self.finish_worker(worker)

        self.assert_hold()
        self.assertEqual(app.CACHE.read_bytes(), previous_cache)

    def test_valid_result_releases_hold_and_restarts_timer(self):
        import app

        self.enter_hold(ErrorKind.CAPTCHA_REQUIRED)

        def action(worker):
            worker.result.emit(
                dict(self.previous, remaining_gb=50)
            )

        worker = self.start_worker(action, explicit=True)

        # Starting recovery must not release protection prematurely.
        self.assert_hold()
        self.finish_worker(worker)

        w = self.widget
        self.assertIsNone(w._auth_protection_hold)
        self.assertEqual(w._transient_failures, 0)
        self.assertTrue(w.timer.isActive())
        self.assertEqual(w.timer.interval(), 15 * 60000)
        self.assertEqual(w.values.get("remaining_gb"), 50)

        saved, status = app.read_json_object(app.CACHE)
        self.assertEqual(status, "ok")
        self.assertEqual(saved, w.values)

    def test_stale_worker_error_cannot_activate_hold(self):
        from unittest.mock import Mock, patch

        import app

        w = self.widget
        stale = Mock()
        stale.generation = -1

        # A foreign sender must not alter the current session.
        with patch.object(w, "sender", return_value=stale):
            app.Widget._receive_fetch_error(
                w, ErrorKind.CAPTCHA_REQUIRED.value
            )

        self.assertIsNone(w._auth_protection_hold)
        self.assertEqual(len(self.workers), 0)


if __name__ == "__main__":
    unittest.main()
