"""Regression tests for worker deadlines, cancellation and resource cleanup."""
import ast
import unittest
from pathlib import Path
from unittest.mock import patch

from request_budget import RequestCancelled, RequestDeadlineExceeded
from log_manager import LogEvent, format_event
from o2_parser import response_shape as actual_response_shape


def record_diagnostic(messages, event, **fields):
    formatted = format_event(event, **fields)
    if formatted is None:
        raise AssertionError("Invalid diagnostic event")
    messages.append((event, fields, formatted))


def client_tree():
    return ast.parse(Path(__file__).with_name("o2_client.py").read_text(encoding="utf-8-sig"))


def load_transient_helpers(namespace):
    """Load actual production transient classification helpers."""
    from error_types import ErrorKind, OperationError
    namespace["ErrorKind"] = ErrorKind
    namespace["OperationError"] = OperationError
    from enum import Enum
    tree = client_tree()
    names = ('TransientFailureKind', 'TransientRequestError', 'api_transient_failure', 'combined_transient_failure', 'transient_failure_kind')
    helpers = [node for node in tree.body if isinstance(node, (ast.ClassDef, ast.FunctionDef)) and node.name in names]
    if {node.name for node in helpers} != set(names):
        raise RuntimeError('Production transient helpers missing')
    namespace.update(Enum=Enum, RequestDeadlineExceeded=RequestDeadlineExceeded)
    exec(compile(ast.Module(body=helpers, type_ignores=[]), '<production-transient>', 'exec'), namespace)
    from error_types import error_kind
    namespace['error_kind'] = error_kind
    app_tree = ast.parse(Path(__file__).with_name('app.py').read_text(encoding='utf-8-sig'))
    classifier, = [node for node in app_tree.body if isinstance(node, ast.FunctionDef) and node.name == 'safe_error_detail']
    exec(compile(ast.Module(body=[classifier], type_ignores=[]), '<production-error-detail>', 'exec'), namespace)

def load_cleanup_namespace():
    """Load production cleanup helpers without starting the application."""
    source = Path(__file__).with_name("app.py").read_text(encoding="utf-8-sig")
    tree = ast.parse(source)
    names = {"_preserve_cleanup_error", "_close_preserving_error"}
    helpers = [n for n in client_tree().body if isinstance(n, ast.FunctionDef) and n.name in names]
    if len(helpers) != 2:
        raise RuntimeError("Production cleanup helpers missing")
    import sys
    from contextlib import contextmanager
    namespace = {"LogEvent": LogEvent, "sys": sys, "contextmanager": contextmanager, "diagnostic": lambda event, **fields: None}
    exec(compile(ast.Module(body=helpers, type_ignores=[]), "<production-cleanup>", "exec"), namespace)
    load_transient_helpers(namespace)
    from o2_client import _prepare_browser_profile
    namespace['_prepare_browser_profile'] = _prepare_browser_profile
    # Keep extracted production functions connected to
    # their real authentication protection dependencies.
    from o2_auth import (
        is_trusted_origin,
        require_no_auth_protection,
        wait_for_manual_verification,
    )
    namespace.update(
        is_trusted_origin=is_trusted_origin,
        require_no_auth_protection=require_no_auth_protection,
        wait_for_manual_verification=wait_for_manual_verification,
    )
    return tree, namespace


class CleanupManager:
    def __init__(self, fail=False, suppress=False):
        self.fail = fail
        self.suppress = suppress
        self.events = []

    def __enter__(self):
        self.events.append(("enter", None))
        return self

    def __exit__(self, kind, value, tb):
        self.events.append(("exit", value))
        if self.fail:
            raise OSError("synthetic-private-cleanup")
        return self.suppress


class CleanupContext:
    def __init__(self, fail=False):
        self.fail = fail
        self.events = []

    def close(self):
        self.events.append("close")
        if self.fail:
            raise OSError("synthetic-private-cleanup")


def raise_error(error):
    raise error


class RequestCleanupTests(unittest.TestCase):
    def setUp(self):
        self.tree, self.namespace = load_cleanup_namespace()
        self.messages = []
        self.namespace["diagnostic"] = lambda event, **fields: record_diagnostic(self.messages, event, **fields)
        from functools import partial
        self.preserve = partial(self.namespace["_preserve_cleanup_error"], diagnostic=lambda event, **fields: record_diagnostic(self.messages, event, **fields))
        self.close = partial(self.namespace["_close_preserving_error"], diagnostic=lambda event, **fields: record_diagnostic(self.messages, event, **fields))

    def test_normal_context_enter_and_exit(self):
        manager = CleanupManager()
        with self.preserve(manager) as resource:
            self.assertIs(resource, manager)
        self.assertEqual(manager.events, [("enter", None), ("exit", None)])

    def test_context_cleanup_failure_after_success(self):
        with self.assertRaises(OSError):
            with self.preserve(CleanupManager(fail=True)):
                pass

    def assert_context_preserves(self, cls):
        primary = cls("synthetic-primary")
        manager = CleanupManager(fail=True)
        with self.assertRaises(cls) as caught:
            with self.preserve(manager):
                raise primary
        self.assertIs(caught.exception, primary)
        self.assertEqual(manager.events, [("enter", None), ("exit", primary)])

    def test_context_preserves_cancellation(self):
        self.assert_context_preserves(RequestCancelled)

    def test_context_preserves_deadline(self):
        self.assert_context_preserves(RequestDeadlineExceeded)

    def test_context_preserves_ordinary_error(self):
        self.assert_context_preserves(ValueError)

    def test_context_cannot_suppress_primary_failure(self):
        primary = ValueError("synthetic-primary")
        with self.assertRaises(ValueError) as caught:
            with self.preserve(CleanupManager(suppress=True)):
                raise primary
        self.assertIs(caught.exception, primary)

    def test_normal_explicit_close(self):
        context = CleanupContext()
        self.close(context.close, primary_error=False)
        self.assertEqual(context.events, ["close"])

    def test_explicit_close_failure_after_success(self):
        with self.assertRaises(OSError):
            self.close(CleanupContext(fail=True).close, primary_error=False)

    def assert_close_preserves(self, cls):
        primary = cls("synthetic-primary")
        context = CleanupContext(fail=True)
        with self.assertRaises(cls) as caught:
            try:
                raise primary
            finally:
                self.close(context.close, primary_error=True)
        self.assertIs(caught.exception, primary)
        self.assertEqual(context.events, ["close"])

    def test_explicit_close_preserves_cancellation(self):
        self.assert_close_preserves(RequestCancelled)

    def test_explicit_close_preserves_deadline(self):
        self.assert_close_preserves(RequestDeadlineExceeded)

    def test_explicit_close_preserves_ordinary_error(self):
        self.assert_close_preserves(ValueError)

    def test_secondary_diagnostics_omit_private_details(self):
        for cls in (RequestCancelled, RequestDeadlineExceeded, ValueError):
            self.assert_context_preserves(cls)
            self.assert_close_preserves(cls)
        self.assertEqual(len(self.messages), 6)
        self.assertEqual([event for event, fields, msg in self.messages], [LogEvent.RESOURCE_CLEANUP_FAILED, LogEvent.CONTEXT_CLEANUP_FAILED] * 3)
        self.assertTrue(all(not fields and "synthetic-private" not in msg and "synthetic-primary" not in msg for event, fields, msg in self.messages))

    def test_unrelated_exception_cannot_suppress_cleanup_failure(self):
        try:
            raise ValueError("unrelated caller exception")
        except ValueError:
            with self.assertRaises(OSError):
                self.close(CleanupContext(fail=True).close, primary_error=False)

    def test_unrelated_exception_cannot_skip_final_checkpoint(self):
        fetch = next(n for n in client_tree().body if isinstance(n, ast.FunctionDef) and n.name == "fetch_account_data")
        blocks = [n for n in ast.walk(fetch) if isinstance(n, ast.Try) and any(isinstance(c, ast.Call) and ast.unparse(c.func) == "_close_preserving_error" for statement in n.finalbody for c in ast.walk(statement))]
        self.assertEqual(len(blocks), 1)
        block = blocks[0]
        factory = ast.parse("def exercise(body, context, checkpoint):" + chr(10) + "    primary_error = False" + chr(10) + "    pass").body[0]
        factory.body[-1] = ast.Try(body=ast.parse("return body()").body, handlers=block.handlers, orelse=[], finalbody=block.finalbody)
        module = ast.fix_missing_locations(ast.Module(body=[factory], type_ignores=[]))
        exec(compile(module, "<production-cleanup-boundary>", "exec"), self.namespace)
        context = CleanupContext()
        try:
            raise ValueError("unrelated caller exception")
        except ValueError:
            result = self.namespace["exercise"](lambda: 60, context, lambda: context.events.append("checkpoint"))
        self.assertEqual(result, 60)
        self.assertEqual(context.events, ["close", "checkpoint"])


class TerminalSignal:
    def __init__(self, probe, name):
        self.probe = probe
        self.name = name

    def emit(self, value):
        self.probe.events.append((self.name, value))


class TerminalProbe:
    def __init__(self):
        self.now = 0.0
        self.cancelled = False
        self.events = []
        self.budgets = []
        self.fetch_budgets = []
        self.result = TerminalSignal(self, "result")
        self.error = TerminalSignal(self, "error")
        self.action = lambda budget: {chr(118): 60}

    def isInterruptionRequested(self):
        return self.cancelled

    def make_budget(self, seconds, interrupted):
        from request_budget import RequestBudget
        budget = RequestBudget(seconds, interrupted, clock=lambda: self.now)
        self.budgets.append((seconds, budget))
        return budget

    def _fetch(self, budget):
        self.fetch_budgets.append(budget)
        return self.action(budget)


class RequestTerminalTests(unittest.TestCase):
    def setUp(self):
        tree, namespace = load_cleanup_namespace()
        worker = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "FetchThread")
        run = next(n for n in worker.body if isinstance(n, ast.FunctionDef) and n.name == "run")
        self.p = TerminalProbe()
        self.namespace = namespace
        namespace["RequestBudget"] = self.p.make_budget
        namespace["RequestCancelled"] = RequestCancelled
        namespace["RequestDeadlineExceeded"] = RequestDeadlineExceeded
        load_transient_helpers(namespace)
        exec(compile(ast.Module(body=[run], type_ignores=[]), "<production-terminal>", "exec"), namespace)
        self.run_worker = namespace["run"]
        self.timeout_message = "timeout"

    def execute(self):
        self.run_worker(self.p)

    def test_success_publishes_one_result(self):
        self.execute()
        self.assertEqual(self.p.events, [("result", {"v": 60})])

    def test_cancel_before_fetch(self):
        self.p.cancelled = True
        self.execute()
        self.assertFalse(self.p.fetch_budgets)
        self.assertFalse(self.p.events)

    def test_cancel_during_fetch(self):
        def action(budget):
            self.p.cancelled = True
            budget.checkpoint()
        self.p.action = action
        self.execute()
        self.assertEqual(len(self.p.fetch_budgets), 1)
        self.assertFalse(self.p.events)

    def test_cancel_before_publication(self):
        def action(budget):
            self.p.cancelled = True
            return {"v": 60}
        self.p.action = action
        self.execute()
        self.assertFalse(self.p.events)

    def test_deadline_publishes_one_timeout_error(self):
        def action(budget):
            self.p.now = 120
            budget.checkpoint()
        self.p.action = action
        self.execute()
        self.assertEqual(self.p.events, [("error", self.timeout_message)])

    def test_deadline_before_publication(self):
        def action(budget):
            self.p.now = 120
            return {"v": 60}
        self.p.action = action
        self.execute()
        self.assertEqual(self.p.events, [("error", self.timeout_message)])

    def test_ordinary_exception_publishes_one_error(self):
        self.p.action = lambda budget: raise_error(ValueError("synthetic-error"))
        self.execute()
        self.assertEqual(self.p.events, [("error", "other")])

    def test_ordinary_exception_during_cancellation_is_silent(self):
        def action(budget):
            self.p.cancelled = True
            raise ValueError("synthetic-error")
        self.p.action = action
        self.execute()
        self.assertFalse(self.p.events)

    def test_cancellation_suppresses_pending_deadline_error(self):
        def action(budget):
            self.p.now = 120
            try:
                budget.checkpoint()
            except RequestDeadlineExceeded:
                self.p.cancelled = True
                raise
        self.p.action = action
        self.execute()
        self.assertFalse(self.p.events)

    def test_exactly_one_shared_budget(self):
        self.execute()
        self.assertEqual(len(self.p.budgets), 1)
        self.assertEqual(self.p.budgets[0][0], 120)
        self.assertEqual(len(self.p.fetch_budgets), 1)
        self.assertIs(self.p.fetch_budgets[0], self.p.budgets[0][1])

    def test_repeated_invocations_own_independent_budgets(self):
        self.execute()
        self.p.now = 200
        self.execute()
        self.assertEqual(len(self.p.budgets), 2)
        self.assertIsNot(self.p.budgets[0][1], self.p.budgets[1][1])
        self.assertIs(self.p.fetch_budgets[0], self.p.budgets[0][1])
        self.assertIs(self.p.fetch_budgets[1], self.p.budgets[1][1])
        self.assertEqual(self.p.budgets[1][1].remaining_seconds(), 120)
        self.assertEqual(self.p.events, [("result", {"v": 60}), ("result", {"v": 60})])

    def test_cleanup_failure_prevents_result_publication(self):
        def action(budget):
            try:
                return {"v": 60}
            finally:
                raise OSError("synthetic-cleanup-failure")
        self.p.action = action
        self.execute()
        self.assertEqual(self.p.events, [("error", "other")])


class CallbackResponse:
    url = "https://api-a-moje.o2.cz/api/bffgw-crm/dashboard-products/O2PRP.TARIFF.123/tile"
    status = 200

    def __init__(self, action=None, url=None):
        self.action = action
        from types import SimpleNamespace
        class SyntheticRequest(SimpleNamespace):
            __hash__ = object.__hash__
            __eq__ = object.__eq__
        self.request = SyntheticRequest(redirected_from=None)
        self.reads = 0
        if url is not None:
            self.url = url

    def json(self):
        self.reads += 1
        if self.action is not None:
            self.action()
        return {"synthetic-private-payload": True}


class CallbackProbe:
    def __init__(self, selected_ref=None):
        from collections import deque
        import re
        from urllib.parse import urlparse
        from request_budget import RequestBudget
        self.now = 0.0
        self.cancelled = False
        self.messages = []
        self.budget = RequestBudget(120, lambda: self.cancelled, clock=lambda: self.now)
        tree, namespace = load_cleanup_namespace()
        fetch = next(n for n in client_tree().body if isinstance(n, ast.FunctionDef) and n.name == "fetch_account_data")
        names = ("add_candidate", "checkpoint", "remember_terminal", "callback_failure", "observe_response", "observe_finished", "observe_failed", "drain_completed")
        functions = {n.name: n for n in ast.walk(fetch) if isinstance(n, ast.FunctionDef) and n.name in names}
        if set(functions) != set(names):
            raise RuntimeError("Production callback functions missing")
        factory = ast.parse(chr(10).join(["def factory(budget, selected_ref):", "    callback_terminal = None", "    candidates = []", "    observed = []", "    account_responses = dict(customers=[], **{'dashboard-products': [], 'open-balances': []})", "    diagnosed_shapes = set()", "    pending_responses = {}", "    completed_responses = deque()", "    seen_requests = set()", "    pass"])).body[0]
        factory.body.pop()
        factory.body.extend(functions[name] for name in names)
        factory.body.extend(ast.parse("return observe_response, observe_finished, observe_failed, drain_completed, checkpoint, candidates, observed").body)
        namespace.update({
            "deque": deque,
            "urlparse": urlparse,
            "tile_re": re.compile(r"/api/bffgw-crm/dashboard-products/(O2PRP[.]TARIFF[.][0-9]+)/tile"),
            "RequestCancelled": RequestCancelled,
            "RequestDeadlineExceeded": RequestDeadlineExceeded,
            "diagnostic": lambda event, **fields: record_diagnostic(self.messages, event, **fields),
            "response_shape": actual_response_shape,
            "discover_refs": lambda payload: ["O2PRP.TARIFF.456"],
        })
        module = ast.fix_missing_locations(ast.Module(body=[factory], type_ignores=[]))
        exec(compile(module, "<production-callback>", "exec"), namespace)
        self.observe_response, self.finish, self.fail, self.drain, self.checkpoint, self.candidates, self.observed = namespace["factory"](self.budget, selected_ref)

    def observe(self, response):
        self.observe_response(response)
        self.finish(response.request)
        try:
            self.drain()
        except (RequestCancelled, RequestDeadlineExceeded):
            pass

    def cancel(self):
        self.cancelled = True

    def expire(self):
        self.now = 120

    def terminal(self):
        try:
            self.checkpoint()
        except (RequestCancelled, RequestDeadlineExceeded) as error:
            return error
        return None


class RequestCallbackTests(unittest.TestCase):
    def test_valid_response_collected(self):
        p = CallbackProbe()
        response = CallbackResponse()
        p.observe(response)
        self.assertEqual(response.reads, 1)
        self.assertEqual(p.candidates, ["O2PRP.TARIFF.123"])
        self.assertEqual(p.observed, [("O2PRP.TARIFF.123", {"synthetic-private-payload": True})])
        self.assertIsNone(p.terminal())

    def test_foreign_hostname_ignored(self):
        p = CallbackProbe()
        response = CallbackResponse(url=CallbackResponse.url.replace("api-a-moje.o2.cz", "example.invalid"))
        p.observe(response)
        self.assertEqual(response.reads, 0)
        self.assertFalse(p.candidates)
        self.assertFalse(p.observed)

    def test_unselected_reference_ignored(self):
        p = CallbackProbe(selected_ref="O2PRP.TARIFF.456")
        response = CallbackResponse()
        p.observe(response)
        self.assertEqual(response.reads, 0)
        self.assertFalse(p.candidates)
        self.assertFalse(p.observed)

    def assert_terminal_response(self, action, error_type, during):
        p = CallbackProbe()
        operation = getattr(p, action)
        response = CallbackResponse(action=operation if during else None)
        if not during:
            operation()
        p.observe(response)
        self.assertEqual(response.reads, int(during))
        self.assertFalse(p.candidates)
        self.assertFalse(p.observed)
        self.assertIsInstance(p.terminal(), error_type)

    def test_cancel_before_response_read(self):
        self.assert_terminal_response("cancel", RequestCancelled, False)

    def test_deadline_before_response_read(self):
        self.assert_terminal_response("expire", RequestDeadlineExceeded, False)

    def test_cancel_during_response_read(self):
        self.assert_terminal_response("cancel", RequestCancelled, True)

    def test_deadline_during_response_read(self):
        self.assert_terminal_response("expire", RequestDeadlineExceeded, True)

    def test_first_terminal_exception_preserved(self):
        p = CallbackProbe()
        p.observe(CallbackResponse(action=p.expire))
        first = p.terminal()
        self.assertIsInstance(first, RequestDeadlineExceeded)
        p.cancel()
        p.observe(CallbackResponse())
        self.assertIs(p.terminal(), first)

    def test_subsequent_responses_ignored(self):
        p = CallbackProbe()
        p.observe(CallbackResponse(action=p.cancel))
        response = CallbackResponse()
        p.observe(response)
        self.assertEqual(response.reads, 0)
        self.assertFalse(p.candidates)
        self.assertFalse(p.observed)

    def test_ordinary_response_failure_is_recoverable(self):
        p = CallbackProbe()
        p.observe(CallbackResponse(action=lambda: raise_error(ValueError("synthetic-private-error"))))
        self.assertIsNone(p.terminal())
        self.assertFalse(p.observed)
        p.observe(CallbackResponse())
        self.assertEqual(len(p.observed), 1)
        self.assertIsNone(p.terminal())

    def test_cancellation_precedes_response_failure(self):
        p = CallbackProbe()
        def action():
            p.cancel()
            raise ValueError("synthetic-private-error")
        p.observe(CallbackResponse(action=action))
        self.assertIsInstance(p.terminal(), RequestCancelled)
        self.assertFalse(p.observed)
        self.assertFalse(p.candidates)

    def test_cancelled_discovery_does_not_collect_references(self):
        p = CallbackProbe()
        url = "https://api-a-moje.o2.cz/api/bffgw-crm/dashboard-products"
        response = CallbackResponse(action=p.cancel, url=url)
        p.observe(response)
        self.assertEqual(response.reads, 1)
        self.assertFalse(p.candidates)
        self.assertIsInstance(p.terminal(), RequestCancelled)

    def test_main_checkpoint_propagates_recorded_exception(self):
        p = CallbackProbe()
        p.observe(CallbackResponse(action=p.cancel))
        recorded = p.terminal()
        self.assertIsInstance(recorded, RequestCancelled)
        p.cancelled = False
        with self.assertRaises(RequestCancelled) as caught:
            p.checkpoint()
        self.assertIs(caught.exception, recorded)

    def test_diagnostics_omit_private_payload_and_error_details(self):
        p = CallbackProbe()
        p.observe(CallbackResponse())
        p.observe(CallbackResponse(action=lambda: raise_error(ValueError("synthetic-private-error"))))
        self.assertTrue(p.messages)
        self.assertIn((LogEvent.WEB_RESPONSE, {"shape": "root keys=[], occurrences={'dashboardProducts': 0, 'consumptionInfo': 0, 'coreProductConsumptionInfo': 0, 'consumptionBalances': 0, 'balances': 0, 'availableAmount': 0, 'billingInfo': 0}"}), [(event, fields) for event, fields, message in p.messages])
        self.assertIn((LogEvent.API_RESPONSE_FAILED, {}), [(event, fields) for event, fields, message in p.messages])
        self.assertTrue(all("synthetic-private" not in message and "synthetic-private" not in repr(fields) for event, fields, message in p.messages))


class IntegratedLocator:
    @property
    def first(self):
        return self

    def count(self):
        return 0

    def is_visible(self, **kwargs):
        return False


class IntegratedPage:
    def __init__(self, probe):
        self.probe = probe
        self.url = "https://login-a-moje.o2.cz/" if probe.auth else "https://pwsc-a-moje.o2.cz/dashboard"

    def is_closed(self):
        return False

    def goto(self, url, **kwargs):
        p = self.probe
        p.events.append(("goto", kwargs["timeout"]))
        # Simulate explicit Chromium navigation errors at the browser boundary.
        if p.mode in ("navigation-offline", "navigation-dns", "offline-cancel", "offline-deadline", "offline-frozen", "offline-frozen-cancel", "offline-frozen-deadline", "offline-suffix", "offline-call-log"):
            from playwright.sync_api import Error
            if p.mode in ("offline-cancel", "offline-frozen-cancel"):
                p.cancelled = True
            elif p.mode in ("offline-deadline", "offline-frozen-deadline"):
                p.now = 120
            code = "ERR_NAME_NOT_RESOLVED" if p.mode == "navigation-dns" else "ERR_INTERNET_DISCONNECTED"
            if p.mode.startswith("offline-frozen"):
                raise Error(f"net::{code} at {url}")
            if p.mode == "offline-suffix":
                raise Error("net::ERR_INTERNET_DISCONNECTED_EXTRA")
            if p.mode == "offline-call-log":
                raise Error("Navigation failed\nCall log: net::ERR_INTERNET_DISCONNECTED")
            raise Error(f"Page.goto: net::{code} at {url}")
        if p.auth:
            p.now += 20
        elif p.mode in ("navigation-cancel", "cancel-close-failure"):
            p.cancelled = True
        elif p.mode in ("navigation-deadline", "deadline-close-failure"):
            p.now = 120
        else:
            action = p.cancel if p.mode == "callback-cancel" else p.expire if p.mode == "callback-deadline" else None
            p.callback(CallbackResponse(action=action))

    def wait_for_url(self, url, **kwargs):
        self.probe.events.append(("wait-url", kwargs["timeout"]))

    def wait_for_timeout(self, ms):
        self.probe.now += ms / 1000
        self.probe.events.append(("wait", ms))

    def locator(self, *args, **kwargs):
        return IntegratedLocator()

    def get_by_text(self, *args, **kwargs):
        return IntegratedLocator()

    def evaluate(self, *args, **kwargs):
        self.probe.events.append(("unexpected-evaluate", None))
        raise AssertionError("Unexpected direct API evaluation")


class IntegratedContext:
    def __init__(self, probe):
        self.probe = probe
        self.pages = [IntegratedPage(probe)]

    def on(self, event, callback):
        if event not in ("response", "requestfinished", "requestfailed"):
            raise AssertionError("Unexpected browser event")
        self.probe.callbacks[event] = callback

    def close(self):
        p = self.probe
        p.events.append(("close", None))
        if p.mode == "cleanup-cancel":
            p.cancelled = True
        if p.mode in ("close-failure", "deadline-close-failure", "cancel-close-failure"):
            raise OSError("synthetic context close failure")


class IntegratedManager:
    def __init__(self, probe):
        self.probe = probe
        self.chromium = self

    def __enter__(self):
        self.probe.events.append(("enter", None))
        return self

    def launch_persistent_context(self, path, **kwargs):
        self.probe.events.append(("launch", kwargs["timeout"]))
        if kwargs.get("chromium_sandbox") is not True:
            raise AssertionError("Sandbox option missing")
        return IntegratedContext(self.probe)

    def __exit__(self, kind, value, tb):
        self.probe.events.append(("exit", None))
        if self.probe.mode == "exit-failure":
            raise OSError("synthetic Playwright exit failure")
        return False


class IntegratedProbe(TerminalProbe):
    def __init__(self, mode, auth=False):
        super().__init__()
        self.mode = mode
        self.auth = auth
        self.dashboard_ref = "O2PRP.TARIFF.123"
        self.phone = ""
        self.show_browser = False
        self.auth_budgets = []
        self.auth_remaining = []
        self.callbacks = {}

    def callback(self, response):
        self.callbacks["response"](response)
        self.callbacks["requestfinished"](response.request)

    def cancel(self):
        self.cancelled = True

    def expire(self):
        self.now = 120

    def credentials(self):
        return None if self.mode == "missing-credentials" else ("synthetic-user", "synthetic-password")

    def login(self, page, creds, *, budget):
        self.events.append(("login", None))
        self.auth_budgets.append(budget)
        self.auth_remaining.append(budget.remaining_seconds())
        if creds != ("synthetic-user", "synthetic-password"):
            raise AssertionError("Unexpected credentials")
        if self.mode == "auth-cancel":
            self.cancel()
            budget.checkpoint()
        if self.mode == "auth-deadline":
            self.expire()
            budget.checkpoint()
        if self.mode == "auth-rejected":
            return False
        page.url = "https://pwsc-a-moje.o2.cz/dashboard"
        self.callback(CallbackResponse())
        return True

    def terminal(self):
        return [event for event in self.events if event[0] in ("result", "error")]

    def cleaned(self):
        names = [name for name, value in self.events]
        return names.count("close") == 1 and names.count("exit") == 1 and names.index("close") < names.index("exit")


def exercise_integrated_worker(mode, auth=False, *, discover=None,
                               real_parser=False):
    import re
    import sys
    import types
    import tempfile
    p = IntegratedProbe(mode, auth)
    tree, namespace = load_cleanup_namespace()
    worker = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "FetchThread")
    methods = [n for n in worker.body if isinstance(n, ast.FunctionDef) and n.name in ("run", "_fetch")]
    if len(methods) != 2:
        raise RuntimeError("Production worker methods missing")
    fake = types.ModuleType("playwright.sync_api")
    fake.Error = type("PlaywrightError", (Exception,), {})
    fake.sync_playwright = lambda: IntegratedManager(p)
    parent = types.ModuleType("playwright")
    parent.sync_api = fake
    with tempfile.TemporaryDirectory() as root:
        namespace.update({
            "re": re, "ROOT": Path(root),
            "RequestBudget": p.make_budget,
            "RequestCancelled": RequestCancelled,
            "RequestDeadlineExceeded": RequestDeadlineExceeded,
            "get_credentials": p.credentials,
            "login_automatically": p.login,
            "response_shape": actual_response_shape,
            "parse_data": lambda *args, **kwargs: {"value": 60},
            "is_datamanie": lambda payload: True,
            "phone_numbers": lambda payload: [],
            "discover_refs": discover if discover is not None else lambda payload: [],
        })
        fetch = next(n for n in client_tree().body if isinstance(n, ast.FunctionDef) and n.name == "fetch_account_data")
        namespace["Path"] = Path
        from o2_parser import resolve_credit_account, parse_credit_balances
        from urllib.parse import urlencode
        namespace.update(
            resolve_credit_account=resolve_credit_account,
            parse_credit_balances=parse_credit_balances,
            urlencode=urlencode,
        )
        if real_parser:
            import o2_parser
            namespace.update(
                parse_data=o2_parser.parse_data,
                is_datamanie=o2_parser.is_datamanie,
                phone_numbers=o2_parser.phone_numbers,
            )

        parser_path = Path(__file__).with_name('o2_parser.py')
        parser_tree = ast.parse(parser_path.read_text(encoding='utf-8-sig'))
        selection_nodes = [n for n in parser_tree.body if isinstance(n, ast.FunctionDef) and n.name == 'parse_candidate']
        if len(selection_nodes) != 1:
            raise RuntimeError('Production selection function missing')
        selection_module = ast.Module(body=[ast.ImportFrom(module='__future__', names=[ast.alias(name='annotations')], level=0), selection_nodes[0]], type_ignores=[])
        if real_parser:
            namespace["parse_candidate"] = o2_parser.parse_candidate
        else:
            exec(compile(ast.fix_missing_locations(selection_module), str(parser_path), 'exec'), namespace)
        exec(compile(ast.Module(body=methods+[fetch], type_ignores=[]), "<production-integrated-worker>", "exec"), namespace)
        p._fetch = types.MethodType(namespace["_fetch"], p)
        with patch.dict(sys.modules, {"playwright": parent, "playwright.sync_api": fake}):
            namespace["run"](p)
    if any(name == "unexpected-evaluate" for name, value in p.events):
        raise AssertionError("Unexpected direct API fallback")
    return p


class RequestIntegratedTests(unittest.TestCase):
    timeout_message = "timeout"

    def assert_success_after_cleanup(self, p):
        self.assertTrue(p.cleaned())
        self.assertEqual(len(p.terminal()), 1)
        self.assertEqual(p.terminal()[0][0], "result")
        self.assertEqual(p.terminal()[0][1].get("value"), 60)
        self.assertEqual(p.events[-2][0], "exit")

    def assert_silent_cleanup(self, mode):
        p = exercise_integrated_worker(mode)
        self.assertTrue(p.cleaned())
        self.assertFalse(p.terminal())

    def assert_timeout_cleanup(self, mode):
        p = exercise_integrated_worker(mode)
        self.assertTrue(p.cleaned())
        self.assertEqual(p.terminal(), [("error", self.timeout_message)])
        self.assertEqual(p.events[-2][0], "exit")

    def test_result_published_after_both_cleanup_operations(self):
        self.assert_success_after_cleanup(exercise_integrated_worker("success"))

    def test_navigation_cancellation(self):
        self.assert_silent_cleanup("navigation-cancel")

    def test_navigation_offline_category(self):
        p = exercise_integrated_worker("navigation-offline")
        self.assertTrue(p.cleaned())
        self.assertEqual(p.terminal(), [("error", "network_offline")])
        self.assertIsNone(p.transient_failure)
        self.assertEqual(p.events[-2][0], "exit")

    def test_frozen_navigation_offline_category(self):
        p = exercise_integrated_worker("offline-frozen")
        self.assertTrue(p.cleaned())
        self.assertEqual(p.terminal(), [("error", "network_offline")])
        self.assertIsNone(p.transient_failure)
        self.assertEqual(p.events[-2][0], "exit")

    def test_frozen_offline_preserves_cancellation(self):
        self.assert_silent_cleanup("offline-frozen-cancel")

    def test_frozen_offline_preserves_deadline(self):
        self.assert_timeout_cleanup("offline-frozen-deadline")

    def test_offline_token_suffix_and_call_log_remain_other(self):
        for mode in ("offline-suffix", "offline-call-log"):
            with self.subTest(mode=mode):
                p = exercise_integrated_worker(mode)
                self.assertTrue(p.cleaned())
                self.assertEqual(p.terminal(), [("error", "other")])
                self.assertIsNone(p.transient_failure)

    def test_navigation_dns_error_remains_other(self):
        p = exercise_integrated_worker("navigation-dns")
        self.assertTrue(p.cleaned())
        self.assertEqual(p.terminal(), [("error", "other")])
        self.assertIsNone(p.transient_failure)

    def test_navigation_offline_preserves_cancellation(self):
        self.assert_silent_cleanup("offline-cancel")

    def test_navigation_offline_preserves_deadline(self):
        self.assert_timeout_cleanup("offline-deadline")

    def test_callback_cancellation(self):
        self.assert_silent_cleanup("callback-cancel")

    def test_navigation_deadline(self):
        self.assert_timeout_cleanup("navigation-deadline")

    def test_callback_deadline(self):
        self.assert_timeout_cleanup("callback-deadline")

    def test_context_close_failure_prevents_result(self):
        p = exercise_integrated_worker("close-failure")
        self.assertTrue(p.cleaned())
        self.assertEqual(p.terminal(), [("error", "other")])

    def test_deadline_survives_context_close_failure(self):
        self.assert_timeout_cleanup("deadline-close-failure")

    def test_cancellation_survives_context_close_failure(self):
        self.assert_silent_cleanup("cancel-close-failure")

    def test_playwright_exit_failure_prevents_result(self):
        p = exercise_integrated_worker("exit-failure")
        self.assertTrue(p.cleaned())
        self.assertEqual(p.terminal(), [("error", "other")])

    def test_cancellation_during_cleanup(self):
        self.assert_silent_cleanup("cleanup-cancel")

    def test_worker_enters_authentication_once(self):
        p = exercise_integrated_worker("success", auth=True)
        self.assertEqual(len(p.auth_budgets), 1)

    def test_authentication_receives_original_budget(self):
        p = exercise_integrated_worker("success", auth=True)
        self.assertEqual(len(p.budgets), 1)
        self.assertEqual(len(p.auth_budgets), 1)
        self.assertIs(p.auth_budgets[0], p.budgets[0][1])

    def test_navigation_consumes_authentication_budget(self):
        p = exercise_integrated_worker("success", auth=True)
        self.assertEqual(len(p.auth_remaining), 1)
        self.assertGreater(p.auth_remaining[0], 0)
        self.assertLessEqual(p.auth_remaining[0], 100)

    def test_successful_authentication_result_after_cleanup(self):
        self.assert_success_after_cleanup(exercise_integrated_worker("success", auth=True))

    def test_authentication_cancellation(self):
        p = exercise_integrated_worker("auth-cancel", auth=True)
        self.assertEqual(len(p.auth_budgets), 1)
        self.assertTrue(p.cleaned())
        self.assertFalse(p.terminal())

    def test_authentication_deadline(self):
        p = exercise_integrated_worker("auth-deadline", auth=True)
        self.assertEqual(len(p.auth_budgets), 1)
        self.assertTrue(p.cleaned())
        self.assertEqual(p.terminal(), [("error", self.timeout_message)])

    def test_rejected_authentication(self):
        p = exercise_integrated_worker("auth-rejected", auth=True)
        self.assertEqual(len(p.auth_budgets), 1)
        self.assertTrue(p.cleaned())
        self.assertEqual(len(p.terminal()), 1)
        self.assertEqual(p.terminal()[0][0], "error")

    def test_missing_credentials_prevent_browser_startup(self):
        p = exercise_integrated_worker("missing-credentials", auth=True)
        self.assertFalse(p.auth_budgets)
        self.assertFalse(any(name in ("enter", "launch", "goto") for name, value in p.events))
        self.assertEqual(len(p.terminal()), 1)
        self.assertEqual(p.terminal()[0][0], "error")




class DirectFetchProbe:
    """Exercise the actual direct-fetch method without browser or Qt startup."""
    def __init__(self, seconds=120):
        import ast
        from pathlib import Path
        from urllib.parse import urlparse
        from request_budget import RequestBudget, RequestCancelled, RequestDeadlineExceeded
        self.now = 0.0
        self.cancelled = False
        self.calls = []
        self.waits = []
        self.loads = []
        self.url = "https://pwsc-a-moje.o2.cz/dashboard"
        self.budget = RequestBudget(seconds, lambda: self.cancelled, clock=lambda: self.now)
        self.action = lambda: {"status": 200, "data": {"value": 60}}
        self.wait_action = lambda: None
        fetch, = [node for node in client_tree().body if isinstance(node, ast.FunctionDef) and node.name == "fetch_account_data"]
        direct, = [node for node in ast.walk(fetch) if isinstance(node, ast.FunctionDef) and node.name == "direct_fetch"]
        api, = [node for node in ast.walk(fetch) if isinstance(node, ast.FunctionDef) and node.name == "fetch_api"]
        namespace = {"page": self, "budget": self.budget, "checkpoint": self.budget.checkpoint, "urlparse": urlparse, "RequestCancelled": RequestCancelled, "RequestDeadlineExceeded": RequestDeadlineExceeded, "endpoint_for": lambda ref: "https://api-a-moje.o2.cz/test/" + ref}
        # Supply actual production dependencies to extracted
        # direct-fetch functions.
        from o2_auth import (
            is_trusted_origin,
            require_no_auth_protection,
        )
        from error_types import OperationError
        namespace.update(
            is_trusted_origin=is_trusted_origin,
            require_no_auth_protection=require_no_auth_protection,
            OperationError=OperationError,
        )
        exec(compile(ast.Module(body=[api, direct], type_ignores=[]), "o2_client.py:direct_fetch", "exec"), namespace)
        self.fetch = namespace["direct_fetch"]

    def is_closed(self):
        # The synthetic browser remains open during direct fetch.
        return False

    def get_by_text(self, *args, **kwargs):
        # Normal synthetic dashboard has no protection messages.
        class EmptyLocator:
            def count(self):
                return 0

        return EmptyLocator()

    def evaluate(self, js, args):
        self.calls.append((js, dict(args)))
        return self.action()

    def wait_for_load_state(self, state, timeout):
        self.loads.append((state, timeout))

    def wait_for_timeout(self, ms):
        self.waits.append(ms)
        self.now += ms / 1000
        self.wait_action()

    def run(self):
        return self.fetch("synthetic-ref")

    def timeouts(self):
        return [args["timeout"] for js, args in self.calls]

    def navigation_failure(self):
        raise RuntimeError("Execution context was destroyed")


class DirectFetchTests(unittest.TestCase):
    """Regression coverage for direct API request budgets and terminal states."""
    def test_successful_request_uses_operation_cap(self):
        p = DirectFetchProbe()
        self.assertEqual(p.run(), {"status": 200, "data": {"value": 60}})
        self.assertEqual(p.timeouts(), [15000])
        self.assertEqual(p.calls[0][1]["url"], "https://api-a-moje.o2.cz/test/synthetic-ref")

    def test_remaining_budget_caps_timeout(self):
        p = DirectFetchProbe(0.75)
        self.assertEqual(p.run()["status"], 200)
        self.assertEqual(p.timeouts(), [750])

    def test_pre_request_cancellation(self):
        from request_budget import RequestCancelled
        p = DirectFetchProbe()
        p.cancelled = True
        with self.assertRaises(RequestCancelled): p.run()
        self.assertFalse(p.calls)

    def test_pre_request_deadline(self):
        from request_budget import RequestDeadlineExceeded
        p = DirectFetchProbe(1)
        p.now = 1
        with self.assertRaises(RequestDeadlineExceeded): p.run()
        self.assertFalse(p.calls)

    def test_cancellation_during_evaluate(self):
        from request_budget import RequestCancelled
        p = DirectFetchProbe()
        def action():
            p.cancelled = True
            return {"status": 200, "data": {"value": 60}}
        p.action = action
        with self.assertRaises(RequestCancelled): p.run()
        self.assertEqual(len(p.calls), 1)

    def test_deadline_during_evaluate(self):
        from request_budget import RequestDeadlineExceeded
        p = DirectFetchProbe(1)
        def action():
            p.now = 1.1
            return {"status": 200, "data": {"value": 60}}
        p.action = action
        with self.assertRaises(RequestDeadlineExceeded): p.run()
        self.assertEqual(len(p.calls), 1)

    def test_local_timeout_preserves_shared_budget(self):
        p = DirectFetchProbe()
        def action():
            p.now += 15.01
            return {"status": 0, "error": "timeout"}
        p.action = action
        self.assertEqual(p.run(), {"status": 0, "error": "timeout"})
        self.assertGreater(p.budget.remaining_seconds(), 100)
        self.assertEqual(len(p.calls), 1)

    def test_json_error_contract(self):
        p = DirectFetchProbe()
        p.action = lambda: {"status": 0, "error": "json_error"}
        self.assertEqual(p.run(), {"status": 0, "error": "json_error"})
        self.assertEqual(len(p.calls), 1)

    def test_network_error_contract(self):
        p = DirectFetchProbe()
        p.action = lambda: {"status": 0, "error": "network_error"}
        self.assertEqual(p.run(), {"status": 0, "error": "network_error"})
        self.assertEqual(len(p.calls), 1)

    def test_foreign_origin_prevents_evaluation(self):
        p = DirectFetchProbe()
        p.url = "https://example.invalid/"
        self.assertEqual(p.run()["status"], 0)
        self.assertFalse(p.calls)

    def test_navigation_retry_uses_remaining_budget(self):
        p = DirectFetchProbe(10)
        def action():
            if len(p.calls) == 1:
                p.now += 1
                p.navigation_failure()
            return {"status": 200, "data": {"value": 60}}
        p.action = action
        self.assertEqual(p.run()["status"], 200)
        self.assertEqual(len(p.calls), 2)
        self.assertEqual(p.timeouts()[0], 10000)
        self.assertTrue(8098 <= p.timeouts()[1] <= 8100)
        self.assertEqual(sum(p.waits), 900)
        self.assertEqual(p.loads, [("domcontentloaded", 5000)])

    def test_navigation_retry_limit(self):
        p = DirectFetchProbe()
        p.action = p.navigation_failure
        self.assertEqual(p.run()["status"], 0)
        self.assertEqual(len(p.calls), 3)
        self.assertEqual(len(p.loads), 2)
        self.assertEqual(sum(p.waits), 1800)

    def test_unexpected_exception_propagates(self):
        p = DirectFetchProbe()
        def action(): raise ValueError("Synthetic unexpected failure")
        p.action = action
        with self.assertRaises(ValueError): p.run()
        self.assertEqual(len(p.calls), 1)
        self.assertFalse(p.waits)

    def test_cancellation_during_retry_wait(self):
        from request_budget import RequestCancelled
        p = DirectFetchProbe()
        p.action = p.navigation_failure
        p.wait_action = lambda: setattr(p, "cancelled", True)
        with self.assertRaises(RequestCancelled): p.run()
        self.assertEqual(len(p.calls), 1)
        self.assertEqual(sum(p.waits), 100)


class RequestResponseLifecycleTests(unittest.TestCase):
    def test_response_event_does_not_read_body(self):
        p = CallbackProbe()
        r = CallbackResponse()
        p.observe_response(r)
        self.assertEqual(r.reads, 0)
        self.assertEqual(p.observed, [])
        self.assertEqual(p.candidates, [])

    def test_finished_event_does_not_read_body(self):
        p = CallbackProbe()
        r = CallbackResponse()
        p.observe_response(r)
        p.finish(r.request)
        self.assertEqual(r.reads, 0)
        self.assertEqual(p.observed, [])
        p.drain()
        self.assertEqual(r.reads, 1)
        self.assertEqual(len(p.observed), 1)

    def test_incomplete_response_is_not_drained(self):
        p = CallbackProbe()
        r = CallbackResponse()
        p.observe_response(r)
        p.drain()
        self.assertEqual(r.reads, 0)
        self.assertEqual(p.observed, [])
        p.finish(r.request)
        p.drain()
        self.assertEqual(r.reads, 1)

    def test_failed_response_is_discarded(self):
        p = CallbackProbe()
        r = CallbackResponse()
        p.observe_response(r)
        p.fail(r.request)
        p.drain()
        self.assertEqual(r.reads, 0)
        self.assertEqual(p.observed, [])
        self.assertEqual(p.candidates, [])

    def test_duplicate_response_events_are_ignored(self):
        p = CallbackProbe()
        r = CallbackResponse()
        p.observe_response(r)
        p.observe_response(r)
        p.finish(r.request)
        p.drain()
        p.observe_response(r)
        p.finish(r.request)
        p.drain()
        self.assertEqual(r.reads, 1)
        self.assertEqual(len(p.observed), 1)

    def test_duplicate_completion_events_are_ignored(self):
        p = CallbackProbe()
        r = CallbackResponse()
        p.observe_response(r)
        p.finish(r.request)
        p.finish(r.request)
        p.drain()
        p.finish(r.request)
        p.drain()
        self.assertEqual(r.reads, 1)
        self.assertEqual(len(p.observed), 1)

    def test_unknown_completion_event_is_ignored(self):
        p = CallbackProbe()
        p.finish(object())
        p.drain()
        self.assertEqual(p.observed, [])
        self.assertEqual(p.candidates, [])

    def test_distinct_requests_with_identical_url_are_retained(self):
        p = CallbackProbe()
        first = CallbackResponse()
        second = CallbackResponse()
        self.assertEqual(first.url, second.url)
        self.assertIsNot(first.request, second.request)
        p.observe_response(first)
        p.observe_response(second)
        p.finish(first.request)
        p.finish(second.request)
        p.drain()
        self.assertEqual((first.reads, second.reads), (1, 1))
        self.assertEqual(len(p.observed), 2)
        self.assertEqual(len(p.candidates), 1)

    def test_completion_order_is_preserved(self):
        p = CallbackProbe()
        order = []
        first = CallbackResponse(action=lambda: order.append(1))
        second = CallbackResponse(action=lambda: order.append(2))
        p.observe_response(first)
        p.observe_response(second)
        p.finish(second.request)
        p.finish(first.request)
        p.drain()
        self.assertEqual(order, [2, 1])
        self.assertEqual(len(p.observed), 2)

    def test_fast_response_does_not_wait_for_slow_response(self):
        p = CallbackProbe()
        slow = CallbackResponse()
        fast = CallbackResponse()
        p.observe_response(slow)
        p.observe_response(fast)
        p.finish(fast.request)
        p.drain()
        self.assertEqual((slow.reads, fast.reads), (0, 1))
        self.assertEqual(len(p.observed), 1)
        p.finish(slow.request)
        p.drain()
        self.assertEqual((slow.reads, fast.reads), (1, 1))
        self.assertEqual(len(p.observed), 2)



class DeferredResponse(CallbackResponse):
    def __init__(self, probe, action=None):
        super().__init__(action=action)
        self.probe = probe
        self.finished = False
        self.failed = False

    def json(self):
        if not self.finished or self.failed:
            self.probe.premature_reads += 1
            raise AssertionError('Premature or failed response body read')
        return super().json()


class DeferredResponseProbe(IntegratedProbe):
    def __init__(self, mode, auth=False):
        super().__init__(mode, auth)
        self.dashboard_ref = 'auto'
        self.premature_reads = 0
        self.responses = []
        self.attempts = 0
        self.triggered = False
        self.retry_wait = 0

    def begin(self, action=None):
        response = DeferredResponse(self, action)
        self.responses.append(response)
        self.callbacks['response'](response)
        return response

    def finish(self, response):
        response.finished = True
        self.callbacks['requestfinished'](response.request)

    def fail(self, response):
        response.failed = True
        self.callbacks['requestfailed'](response.request)

    def login(self, page, creds, *, budget):
        self.auth_budgets.append(budget)
        self.auth_remaining.append(budget.remaining_seconds())
        page.url = 'https://pwsc-a-moje.o2.cz/dashboard'
        return True


class DeferredResponsePage(IntegratedPage):
    def goto(self, url, **kwargs):
        p = self.probe
        p.events.append(('goto', kwargs['timeout']))
        self.url = 'https://pwsc-a-moje.o2.cz/dashboard'
        action = p.cancel if p.mode == 'read-cancel' else p.expire if p.mode == 'read-deadline' else None
        p.begin(action)
        if p.mode == 'fast-and-slow':
            fast = p.begin()
            p.finish(fast)

    def wait_for_timeout(self, ms):
        super().wait_for_timeout(ms)
        p = self.probe
        if p.attempts:
            p.retry_wait += ms
        if p.triggered:
            return
        mode = p.mode
        if mode in ('initial', 'read-cancel', 'read-deadline') or (mode == 'late' and p.attempts >= 2) or (mode == 'last' and p.attempts == 8):
            p.triggered = True
            p.finish(p.responses[0])
        elif mode == 'failed' and p.attempts >= 1:
            p.triggered = True
            p.fail(p.responses[0])
        elif mode == 'wait-cancel' and p.attempts >= 1:
            p.triggered = True
            p.cancel()
        elif mode == 'wait-deadline' and p.attempts >= 1:
            p.triggered = True
            p.expire()


class DeferredResponseContext(IntegratedContext):
    def __init__(self, probe):
        super().__init__(probe)
        self.pages = [DeferredResponsePage(probe)]


class DeferredResponseManager(IntegratedManager):
    def launch_persistent_context(self, path, **kwargs):
        super().launch_persistent_context(path, **kwargs)
        return DeferredResponseContext(self.probe)


class RequestDeferredIntegrationTests(unittest.TestCase):
    def exercise(self, mode):
        from unittest.mock import patch
        active = [None]
        original_loader = load_cleanup_namespace

        def make_probe(mode, auth=False):
            p = DeferredResponseProbe(mode, auth)
            active[0] = p
            return p

        def loader():
            tree, namespace = original_loader()
            original_diagnostic = namespace.get('diagnostic', lambda event, **fields: None)

            def diagnostic(event, **fields):
                if event is LogEvent.RETRY:
                    active[0].attempts += 1
                original_diagnostic(event, **fields)

            namespace['diagnostic'] = diagnostic
            return tree, namespace

        with patch.dict(globals(), {'IntegratedProbe': make_probe, 'IntegratedManager': DeferredResponseManager, 'load_cleanup_namespace': loader}):
            p = exercise_integrated_worker(mode)
        self.assertTrue(p.cleaned())
        self.assertEqual(p.premature_reads, 0)
        self.assertLessEqual(len(p.terminal()), 1)
        return p

    def assert_success(self, p):
        self.assertEqual(len(p.terminal()), 1)
        self.assertEqual(p.terminal()[0][0], 'result')
        self.assertEqual(p.terminal()[0][1].get('value'), 60)
        self.assertEqual(p.terminal()[0][1].get('dashboard_ref'), 'O2PRP.TARIFF.123')
        self.assertEqual(p.events[-2][0], 'exit')

    def assert_api_failure(self, p):
        self.assertEqual(len(p.terminal()), 1)
        self.assertEqual(p.terminal()[0][0], 'error')
        self.assertEqual(p.terminal()[0][1], 'other')

    def assert_timeout(self, p):
        self.assertEqual(p.terminal(), [('error', RequestIntegratedTests.timeout_message)])

    def test_initial_completed_response(self):
        p = self.exercise('initial')
        self.assert_success(p)
        self.assertEqual(p.responses[0].reads, 1)

    def test_late_completed_response(self):
        p = self.exercise('late')
        self.assert_success(p)
        self.assertEqual(p.attempts, 2)
        self.assertEqual(p.retry_wait, 3600)
        self.assertEqual(p.responses[0].reads, 1)

    def test_final_wait_completed_response(self):
        p = self.exercise('last')
        self.assert_success(p)
        self.assertEqual(p.attempts, 8)
        self.assertEqual(p.retry_wait, 14400)
        self.assertEqual(p.responses[0].reads, 1)

    def test_incomplete_response_remains_bounded(self):
        p = self.exercise('incomplete')
        self.assert_api_failure(p)
        self.assertEqual(p.attempts, 8)
        self.assertEqual(p.retry_wait, 14400)
        self.assertEqual(p.responses[0].reads, 0)

    def test_failed_response_permits_early_exit(self):
        p = self.exercise('failed')
        self.assert_api_failure(p)
        self.assertEqual(p.attempts, 2)
        self.assertEqual(p.retry_wait, 1800)
        self.assertEqual(p.responses[0].reads, 0)

    def test_cancellation_during_pending_response_wait(self):
        p = self.exercise('wait-cancel')
        self.assertEqual(p.terminal(), [])
        self.assertEqual(p.responses[0].reads, 0)

    def test_deadline_during_pending_response_wait(self):
        p = self.exercise('wait-deadline')
        self.assert_timeout(p)
        self.assertEqual(p.responses[0].reads, 0)

    def test_cancellation_during_completed_response_read(self):
        p = self.exercise('read-cancel')
        self.assertEqual(p.terminal(), [])
        self.assertEqual(p.responses[0].reads, 1)

    def test_deadline_during_completed_response_read(self):
        p = self.exercise('read-deadline')
        self.assert_timeout(p)
        self.assertEqual(p.responses[0].reads, 1)

    def test_fast_response_succeeds_while_slow_response_is_pending(self):
        p = self.exercise('fast-and-slow')
        self.assert_success(p)
        self.assertEqual(len(p.responses), 2)
        self.assertEqual([r.reads for r in p.responses], [0, 1])



class RequestRetryGuardTests(unittest.TestCase):
    def exercise(self, status, pending=False, completed=False, recover=False):
        from error_types import ErrorKind
        kind, stop_if_idle = status
        import ast
        from pathlib import Path
        fetch, = [node for node in client_tree().body if isinstance(node, ast.FunctionDef) and node.name == "fetch_account_data"]
        loop, = [node for node in ast.walk(fetch) if isinstance(node, ast.For) and isinstance(node.target, ast.Name) and node.target.id == 'attempt' and ast.unparse(node.iter) == 'range(8)']
        state = {'attempts': 0, 'waits': 0}

        def check_data():
            state['attempts'] += 1
            if recover and state['attempts'] == 2:
                return {'value': 60}, 'success', ErrorKind.OTHER, False
            return None, "synthetic", kind, stop_if_idle

        class Budget:
            def wait_ms(self, ms, callback):
                if ms != 1800:
                    raise AssertionError('Unexpected retry delay')
                state['waits'] += 1

        class Page:
            def wait_for_timeout(self, ms):
                pass

        namespace = {
            # Isolate retry policy from authentication and enrichment.
            'check_auth_protection': lambda: None,
            'finalize_result': lambda values: values,
            "ErrorKind": ErrorKind,
            "LogEvent": LogEvent,
            'checkpoint': lambda: None,
            'check_data': check_data,
            'enrich_credit_balances': lambda values: values,
            'diagnostic': lambda event, **fields: None,
            'safe_error_detail': lambda value: 'synthetic-status',
            'pending_responses': [object()] if pending else [],
            'completed_responses': [object()] if completed else [],
            'budget': Budget(),
            'page': Page(),
        }
        function = ast.parse('def execute_retry():\n    pass').body[0]
        function.body = [loop, ast.Return(value=ast.Constant(value=None))]
        module = ast.fix_missing_locations(ast.Module(body=[function], type_ignores=[]))
        exec(compile(module, '<retry-loop>', 'exec'), namespace)
        result = namespace['execute_retry']()
        return state['attempts'], state['waits'], result

    def test_http_403_without_queued_responses_stops_immediately(self):
        from error_types import ErrorKind
        self.assertEqual(self.exercise((ErrorKind.ACCESS_DENIED, False)), (1, 0, None))

    def test_http_403_with_pending_response_stops_immediately(self):
        from error_types import ErrorKind
        self.assertEqual(self.exercise((ErrorKind.ACCESS_DENIED, False), pending=True), (1, 0, None))

    def test_http_403_with_completed_response_stops_immediately(self):
        from error_types import ErrorKind
        self.assertEqual(self.exercise((ErrorKind.ACCESS_DENIED, False), completed=True), (1, 0, None))

    def test_missing_reference_without_queued_responses_stops_immediately(self):
        from error_types import ErrorKind
        status = (ErrorKind.OTHER, True)
        self.assertEqual(self.exercise(status), (1, 0, None))

    def test_missing_reference_with_pending_response_permits_recovery(self):
        from error_types import ErrorKind
        status = (ErrorKind.OTHER, True)
        self.assertEqual(self.exercise(status, pending=True, recover=True), (2, 1, {'value': 60}))

    def test_datamanie_not_found_with_completed_response_permits_recovery(self):
        from error_types import ErrorKind
        self.assertEqual(self.exercise((ErrorKind.PRODUCT_NOT_FOUND, True), completed=True, recover=True), (2, 1, {'value': 60}))

    def test_http_503_retains_bounded_retry_behavior(self):
        from error_types import ErrorKind
        self.assertEqual(self.exercise((ErrorKind.SERVER_UNAVAILABLE, False)), (8, 8, None))


    def test_generic_failure_with_idle_stop_stops_immediately(self):
        from error_types import ErrorKind
        self.assertEqual(self.exercise((ErrorKind.OTHER, True)), (1, 0, None))

    def test_invalid_data_with_pending_response_permits_recovery(self):
        from error_types import ErrorKind
        self.assertEqual(self.exercise((ErrorKind.INVALID_DATA, True), pending=True, recover=True), (2, 1, {"value": 60}))

    def test_public_category_does_not_imply_idle_stop(self):
        from error_types import ErrorKind
        self.assertEqual(self.exercise((ErrorKind.PRODUCT_NOT_FOUND, False)), (8, 8, None))


class ErrorProducerSemanticTests(unittest.TestCase):
    def setUp(self):
        from error_types import ErrorKind
        from o2_client import combined_transient_failure, TransientFailureKind
        from o2_parser import parse_candidate, response_shape, phone_numbers
        self.kind = ErrorKind
        self.transient = TransientFailureKind
        self.namespace = dict(LogEvent=LogEvent, ErrorKind=ErrorKind, combined_transient_failure=combined_transient_failure, parse_candidate=parse_candidate, response_shape=response_shape, phone_numbers=phone_numbers)
        fetch, = [node for node in client_tree().body if isinstance(node, ast.FunctionDef) and node.name == "fetch_account_data"]
        check, = [node for node in ast.walk(fetch) if isinstance(node, ast.FunctionDef) and node.name == "check_data"]
        wrapper = ast.parse("def probe():\n    last_transient_failure = None\n    return check_data(), last_transient_failure")
        wrapper.body[0].body.insert(1, check)
        self.compiled = compile(ast.fix_missing_locations(wrapper), "<production-error-producer>", "exec")
        self.valid = dict(productCode="-1900182", msisdn="420777000001", balanceElementType="data", balanceElementUOM="kB", grantedAmount=104857600, availableAmount=52428800)

    def exercise(self, responses, expected, *, phone="", stop=True, transient=None, success=False):
        queue = iter(responses)
        namespace = dict(self.namespace)
        namespace.update(checkpoint=lambda:None, from_observed=lambda:None, selected_ref=None, candidates=["O2PRP.TARIFF." + str(i+123) for i in range(len(responses))], direct_fetch=lambda ref:next(queue), auto=True, phone=phone, diagnosed_shapes=set(), diagnostic=lambda event, **fields:None)
        # Load the actual production dependency of check_data.
        from pathlib import Path
        import ast

        client_tree = ast.parse(
            Path(__file__).with_name('o2_client.py').read_text(
                encoding='utf-8-sig'
            )
        )
        helper, = [
            node for node in ast.walk(client_tree)
            if isinstance(node, ast.FunctionDef)
            and node.name == 'remember_empty_candidate'
        ]
        namespace['empty_candidates'] = {}
        helper_module = ast.Module(body=[helper], type_ignores=[])
        exec(compile(helper_module, '<production-empty-candidate>',
                     'exec'), namespace)

        exec(self.compiled, namespace)
        outcome, metadata = namespace["probe"]()
        values, message, category, actual_stop = outcome
        self.assertIs(category, expected)
        self.assertIs(metadata, transient)
        self.assertIs(actual_stop, stop)
        self.assertEqual(bool(values), success)

    def test_unrecognized_http_status_is_not_product_absence(self):
        for status in (404, 429):
            with self.subTest(status=status):
                self.exercise([dict(status=status)], self.kind.OTHER)
                self.exercise([dict(status=status)], self.kind.OTHER, phone="420777000001")

    def test_invalid_http_status_types(self):
        for status in (401.0, False, True, "401", None):
            with self.subTest(status=status):
                self.exercise([dict(status=status, error="timeout")], self.kind.OTHER)

    def test_malformed_response_envelope(self):
        for response in (None, {}, []):
            with self.subTest(response=response):
                self.exercise([response], self.kind.OTHER)

    def test_parser_failure_is_invalid_data(self):
        for response in (dict(status=200), dict(status=200, data=dict(self.valid, grantedAmount=0, availableAmount=-1))):
            with self.subTest(response=response):
                self.exercise([response], self.kind.INVALID_DATA)

    def test_partial_allowance_is_successful(self):
        payload = dict(self.valid, availableAmount=-1)
        self.exercise(
            [dict(status=200, data=payload)],
            self.kind.OTHER,
            stop=False,
            success=True,
        )

        from o2_parser import parse_candidate
        values = parse_candidate(
            payload,
            "O2PRP.TARIFF.123",
            auto=True,
            phone="",
        )
        self.assertEqual(values["total_gb"], 100)
        self.assertIsNone(values["remaining_gb"])
        self.assertIsNone(values["credit"])

    def test_confirmed_selection_mismatch(self):
        self.exercise([dict(status=200, data=dict(self.valid, productCode="123"))], self.kind.PRODUCT_NOT_FOUND)
        self.exercise([dict(status=200, data=self.valid)], self.kind.PHONE_NOT_FOUND, phone="420777000002")

    def test_mixed_mismatch_and_failed_endpoint(self):
        mismatch = dict(status=200, data=dict(self.valid, productCode="123"))
        self.exercise([mismatch, dict(status=429)], self.kind.OTHER)
        self.exercise([mismatch, dict(status=200, data=dict(self.valid, grantedAmount=0, availableAmount=-1))], self.kind.INVALID_DATA)

    def test_valid_response_overrides_earlier_failure(self):
        for failure in (dict(status=429), dict(status=200, data=dict(self.valid, grantedAmount=0, availableAmount=-1))):
            with self.subTest(failure=failure):
                self.exercise([failure, dict(status=200, data=self.valid)], self.kind.OTHER, stop=False, success=True)

    def test_transport_metadata_and_public_category(self):
        self.exercise([dict(status=0, error="network_error")], self.kind.NETWORK_OFFLINE, stop=False, transient=self.transient.NETWORK)
        self.exercise([dict(status=0, error="timeout")], self.kind.TIMEOUT, stop=False, transient=self.transient.DEADLINE)
        self.exercise([dict(status=0, error="json_error")], self.kind.INVALID_DATA, stop=False)
        self.exercise([dict(status=503), dict(status=429)], self.kind.SERVER_UNAVAILABLE, stop=False)

    def test_invalid_status_does_not_override_transport_error(self):
        self.exercise([dict(status=False, error="timeout"), dict(status=0, error="json_error")], self.kind.INVALID_DATA, stop=False)
        self.exercise([dict(status=False, error="json_error"), dict(status=0, error="timeout")], self.kind.TIMEOUT, stop=False)

    def test_http_error_priority(self):
        self.exercise([dict(status=403), dict(status=401)], self.kind.SESSION_EXPIRED, stop=False)
        self.exercise([dict(status=503), dict(status=403)], self.kind.ACCESS_DENIED, stop=False)

    def test_missing_reference_is_generic_idle_stop(self):
        self.exercise([], self.kind.OTHER)

    def test_ambiguous_payload_is_invalid_data(self):
        missing_product = dict(self.valid)
        del missing_product["productCode"]
        for payload in (None, {}, [], 42, {"message":"temporary failure"}, missing_product):
            with self.subTest(payload=payload):
                self.exercise([dict(status=200,data=payload)], self.kind.INVALID_DATA)

    def test_missing_or_invalid_phone_evidence(self):
        missing_phone = dict(self.valid)
        del missing_phone["msisdn"]
        for payload in (missing_phone, dict(self.valid,msisdn="unknown"), None, dict(missing_phone,productCode="123")):
            with self.subTest(payload=payload):
                self.exercise([dict(status=200,data=payload)], self.kind.INVALID_DATA, phone="420777000001")

    def test_invalid_product_identity_types(self):
        for code in (True, False, 123.0, None, "", "unknown"):
            with self.subTest(code=code):
                self.exercise([dict(status=200,data=dict(self.valid,productCode=code))], self.kind.INVALID_DATA)

    def test_supported_product_identity_formats(self):
        self.exercise([dict(status=200,data=dict(self.valid,productCode=123))], self.kind.PRODUCT_NOT_FOUND)
        self.exercise([dict(status=200,data=dict(self.valid,productCode=-1900182))], self.kind.OTHER, stop=False, success=True)
        named = dict(self.valid,displayName="Bal\u00ed\u010dek 100 GB dat")
        del named["productCode"]
        self.exercise([dict(status=200,data=named)], self.kind.OTHER, stop=False, success=True)

    def test_product_mismatch_with_phone_filter(self):
        mismatch = dict(status=200,data=dict(self.valid,productCode="123"))
        self.exercise([mismatch], self.kind.PRODUCT_NOT_FOUND, phone="420777000001")
        self.exercise([mismatch], self.kind.PHONE_NOT_FOUND, phone="420777000002")

    def test_combined_mismatch_category_is_order_independent(self):
        product_mismatch = dict(status=200,data=dict(self.valid,productCode="123"))
        phone_mismatch = dict(status=200,data=dict(self.valid,msisdn="420777000002"))
        for responses in ([product_mismatch,phone_mismatch], [phone_mismatch,product_mismatch]):
            self.exercise(responses, self.kind.PRODUCT_NOT_FOUND, phone="420777000001")
        self.exercise([phone_mismatch,dict(status=200,data=dict(self.valid,msisdn="420777000002",productCode="123"))], self.kind.PHONE_NOT_FOUND, phone="420777000001")

    def test_ambiguous_response_prevents_confirmed_absence(self):
        mismatch = dict(status=200,data=dict(self.valid,productCode="123"))
        missing_phone = dict(self.valid)
        del missing_phone["msisdn"]
        self.exercise([mismatch,dict(status=200,data={})], self.kind.INVALID_DATA)
        self.exercise([mismatch,dict(status=200,data=missing_phone)], self.kind.INVALID_DATA, phone="420777000001")
        self.exercise([dict(status=200,data=self.valid),dict(status=200,data=missing_phone)], self.kind.INVALID_DATA, phone="420777000002")

    def test_matching_phone_mismatch_with_http_failure_or_recovery(self):
        mismatch = dict(status=200,data=dict(self.valid,productCode="123"))
        self.exercise([mismatch,dict(status=429)], self.kind.OTHER, phone="420777000001")
        self.exercise([mismatch,dict(status=200,data=self.valid)], self.kind.OTHER, phone="420777000001", stop=False, success=True)
        self.exercise([dict(status=200,data={}),dict(status=200,data=self.valid)], self.kind.OTHER, stop=False, success=True)

    def test_explicit_selection_preserves_product_filter_bypass(self):
        from o2_parser import parse_candidate
        from error_types import InvalidDataError
        payload = dict(self.valid)
        del payload["productCode"]
        ref = "O2PRP.TARIFF.123"
        self.assertIsNotNone(parse_candidate(payload,ref,auto=False,phone=""))
        self.assertIsNone(parse_candidate(payload,ref,auto=False,phone="420777000002"))
        del payload["msisdn"]
        with self.assertRaises(InvalidDataError):
            parse_candidate(payload,ref,auto=False,phone="420777000001")



class RequestBackoffPolicyTests(unittest.TestCase):
    def setUp(self):
        self.namespace = {}
        load_transient_helpers(self.namespace)
        self.kind = self.namespace['TransientFailureKind']
        self.classify = self.namespace['transient_failure_kind']
        self.api = self.namespace['api_transient_failure']
        self.combined = self.namespace['combined_transient_failure']
        self.error_type = self.namespace['TransientRequestError']
        source = Path(__file__).with_name('app.py').read_text(encoding='utf-8-sig')
        tree = ast.parse(source)
        helper, = [node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == 'effective_refresh_minutes']
        exec(compile(ast.Module(body=[helper], type_ignores=[]), '<production-backoff>', 'exec'), self.namespace)
        self.effective = self.namespace['effective_refresh_minutes']

    def test_base_interval_without_failures(self):
        for base in (5, 10, 15, 30, 60):
            with self.subTest(base=base):
                self.assertEqual(self.effective(base, 0), base)

    def test_exponential_backoff(self):
        self.assertEqual([self.effective(10, n) for n in range(4)], [10, 20, 40, 60])

    def test_failure_count_saturation(self):
        self.assertEqual(self.effective(5, 3), 40)
        self.assertEqual(self.effective(5, 100), 40)

    def test_interval_cap(self):
        self.assertEqual(self.effective(30, 1), 60)
        self.assertEqual(self.effective(30, 3), 60)

    def test_base_interval_not_shortened(self):
        self.assertEqual(self.effective(60, 3), 60)
        self.assertEqual(self.effective(90, 3), 90)

    def test_invalid_backoff_arguments(self):
        for base, count in ((0, 0), (-5, 0), (10, -1), (True, 0), (10, False), (10.0, 0), (10, 1.0)):
            with self.subTest(base=base, count=count):
                with self.assertRaises((TypeError, ValueError)):
                    self.effective(base, count)

    def test_budget_deadline_is_transient(self):
        self.assertIs(self.classify(RequestDeadlineExceeded('synthetic')), self.kind.DEADLINE)

    def test_typed_error_preserves_category_and_message(self):
        for kind in self.kind:
            error = self.error_type(kind, 'synthetic')
            self.assertIs(self.classify(error), kind)
            self.assertIsInstance(error, RuntimeError)
            self.assertEqual(str(error), 'synthetic')

    def test_untyped_messages_do_not_classify(self):
        for message in ('HTTP 503', 'timeout', 'network_error', 'HTTP 401', 'HTTP 403'):
            self.assertIsNone(self.classify(RuntimeError(message)))

    def test_cancellation_is_not_transient(self):
        self.assertIsNone(self.classify(RequestCancelled('synthetic')))

    def test_invalid_typed_error_category(self):
        for value in (None, 'server', 1):
            with self.assertRaises((TypeError, ValueError)):
                self.error_type(value, 'synthetic')

    def test_server_status_classification(self):
        for status in (500, 502, 503, 504):
            self.assertIs(self.api(dict(status=status)), self.kind.SERVER)

    def test_network_and_timeout_classification(self):
        self.assertIs(self.api(dict(status=0, error='network_error')), self.kind.NETWORK)
        self.assertIs(self.api(dict(status=0, error='timeout')), self.kind.DEADLINE)

    def test_nontransient_http_statuses(self):
        for status in (200, 400, 401, 403, 404, 429, 501):
            self.assertIsNone(self.api(dict(status=status)))

    def test_malformed_api_response(self):
        for response in (None, [], {}, dict(status=True), dict(status='503'), dict(status=0, error='json_error')):
            self.assertIsNone(self.api(response))

    def test_combined_transient_priority(self):
        responses = [dict(status=503), dict(status=0, error='network_error'), dict(status=0, error='timeout')]
        self.assertIs(self.combined(responses), self.kind.DEADLINE)
        self.assertIs(self.combined(list(reversed(responses))), self.kind.DEADLINE)
        self.assertIs(self.combined(responses[:2]), self.kind.NETWORK)
        self.assertIs(self.combined(responses[:1]), self.kind.SERVER)

    def test_combined_mixed_failure_is_not_transient(self):
        for response in (dict(status=401), dict(status=403), dict(status=200), dict(status=0, error='json_error')):
            self.assertIsNone(self.combined([dict(status=503), response]))

    def test_empty_combined_response_is_not_transient(self):
        self.assertIsNone(self.combined([]))


class RequestTransientTerminalTests(unittest.TestCase):
    def setUp(self):
        self.p = TerminalProbe()
        self.namespace = dict(RequestBudget=self.p.make_budget, RequestCancelled=RequestCancelled, RequestDeadlineExceeded=RequestDeadlineExceeded)
        load_transient_helpers(self.namespace)
        self.kind = self.namespace['TransientFailureKind']
        self.error_type = self.namespace['TransientRequestError']
        source = Path(__file__).with_name('app.py').read_text(encoding='utf-8-sig')
        tree = ast.parse(source)
        worker, = [node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == 'FetchThread']
        run, = [node for node in worker.body if isinstance(node, ast.FunctionDef) and node.name == 'run']
        exec(compile(ast.Module(body=[run], type_ignores=[]), '<production-transient-terminal>', 'exec'), self.namespace)
        self.published = []
        owner = self
        class SignalProbe:
            def __init__(self, name):
                self.name = name
            def emit(self, value):
                owner.published.append((self.name, value, owner.p.transient_failure))
        self.p.result = SignalProbe('result')
        self.p.error = SignalProbe('error')
        self.p.transient_failure = self.kind.SERVER

    def execute_error(self, error):
        def action(budget):
            raise error
        self.p.action = action
        self.namespace['run'](self.p)

    def assert_typed_terminal(self, kind):
        from error_types import ErrorKind
        public_kind = {self.kind.SERVER: ErrorKind.SERVER_UNAVAILABLE,
                       self.kind.NETWORK: ErrorKind.NETWORK_OFFLINE,
                       self.kind.DEADLINE: ErrorKind.TIMEOUT}[kind]
        self.execute_error(self.error_type(kind, 'synthetic-transient', error_kind=public_kind))
        self.assertEqual(self.published, [('error', public_kind.value, kind)])
        self.assertIs(self.p.transient_failure, kind)

    def test_server_failure_metadata_precedes_signal(self):
        self.assert_typed_terminal(self.kind.SERVER)

    def test_network_failure_metadata_precedes_signal(self):
        self.assert_typed_terminal(self.kind.NETWORK)

    def test_typed_timeout_metadata_precedes_signal(self):
        self.assert_typed_terminal(self.kind.DEADLINE)

    def test_budget_deadline_publishes_typed_metadata(self):
        self.execute_error(RequestDeadlineExceeded('synthetic-deadline'))
        self.assertEqual(len(self.published), 1)
        self.assertEqual(self.published[0][0], 'error')
        self.assertIs(self.published[0][2], self.kind.DEADLINE)
        self.assertIs(self.p.transient_failure, self.kind.DEADLINE)

    def test_untyped_failure_clears_previous_metadata(self):
        self.execute_error(RuntimeError('HTTP 503'))
        self.assertEqual(self.published, [('error', 'other', None)])
        self.assertIsNone(self.p.transient_failure)

    def test_cancellation_publishes_no_terminal_signal(self):
        self.execute_error(RequestCancelled('synthetic-cancel'))
        self.assertEqual(self.published, [])
        self.assertIsNone(self.p.transient_failure)

    def test_interrupted_transient_failure_is_not_published(self):
        def action(budget):
            self.p.cancelled = True
            raise self.error_type(self.kind.NETWORK, 'synthetic-interrupted')
        self.p.action = action
        self.namespace['run'](self.p)
        self.assertEqual(self.published, [])
        self.assertIsNone(self.p.transient_failure)

    def test_success_clears_previous_metadata(self):
        self.p.action = lambda budget: dict(value=60)
        self.namespace['run'](self.p)
        self.assertEqual(self.published, [('result', dict(value=60), None)])
        self.assertIsNone(self.p.transient_failure)



class RequestIntegratedTransportTests(unittest.TestCase):
    def exercise(self, responses, expected_kind, calls, *, recovery=False, cancel=False, deadline=False, mixed=False):
        published = []
        probes = []
        class Signal:
            def __init__(self, probe, name):
                self.probe = probe
                self.name = name
            def emit(self, value):
                published.append((self.name, value, self.probe.transient_failure))
                self.probe.events.append((self.name, value))
        class Probe(IntegratedProbe):
            def __init__(self, mode, auth=False):
                super().__init__(mode, auth)
                probes.append(self)
                self.api_calls = []
                if mixed:
                    self.dashboard_ref = "auto"
                self.transient_failure = object()
                self.result = Signal(self, "result")
                self.error = Signal(self, "error")
            def login(self, page, creds, *, budget):
                self.events.append(("login", None))
                budget.checkpoint()
                page.url = "https://pwsc-a-moje.o2.cz/dashboard"
                return True
        class Page(IntegratedPage):
            def goto(self, url, **kwargs):
                self.probe.events.append(("goto", kwargs["timeout"]))
                if mixed:
                    response = CallbackResponse(url="https://api-a-moje.o2.cz/api/bffgw-crm/dashboard-products")
                    self.probe.callback(response)
            def evaluate(self, script, args):
                p = self.probe
                p.api_calls.append(dict(args))
                index = len(p.api_calls)-1
                if cancel:
                    p.cancel()
                if deadline:
                    p.expire()
                if recovery and index == 1:
                    p.callback(CallbackResponse())
                return dict(responses[index % len(responses)])
        original_loader = load_cleanup_namespace
        def loader():
            tree, namespace = original_loader()
            return tree, namespace
        original_context = IntegratedContext.__init__
        def context_init(context, probe):
            original_context(context, probe)
            context.pages = [Page(probe)]
        with patch.dict(globals(), {"IntegratedProbe": Probe, "load_cleanup_namespace": loader}):
            with patch.object(IntegratedContext, "__init__", context_init):
                discover = (lambda payload: ["O2PRP.TARIFF.123", "O2PRP.TARIFF.456"]) if mixed else None
                p = exercise_integrated_worker("transport", discover=discover)
        self.assertIs(p, probes[0])
        self.assertTrue(p.cleaned())
        self.assertEqual(len(p.api_calls), calls)
        if mixed:
            refs = [args["url"].split("/dashboard-products/")[1].split("/")[0] for args in p.api_calls]
            self.assertEqual(refs, ["O2PRP.TARIFF.123", "O2PRP.TARIFF.456"] * (calls // 2))
        for args in p.api_calls:
            self.assertTrue(args["url"].startswith("https://api-a-moje.o2.cz/"))
            self.assertGreater(args["timeout"], 0)
            self.assertLessEqual(args["timeout"], 15000)
        if cancel:
            self.assertEqual(published, [])
            self.assertIsNone(p.transient_failure)
            return
        self.assertEqual(len(published), 1)
        name, value, kind = published[0]
        self.assertIs(kind, p.transient_failure)
        if expected_kind is None:
            self.assertIsNone(kind)
        else:
            self.assertEqual(type(kind).__name__, "TransientFailureKind")
            self.assertEqual(kind.name, expected_kind)
        if recovery or any(r.get("status") == 200 for r in responses):
            self.assertEqual(name, "result")
            self.assertEqual(value, {
                "value": 60,
                "dashboard_ref": "O2PRP.TARIFF.123",
                "credit_reported": None,
                "credit": None,
                "credit_expiry_iso": None,
                "bonus_credit": None,
                "bonus_credit_expiry_iso": None,
            })
        else:
            self.assertEqual(name, "error")
            self.assertIsInstance(value, str)
            self.assertTrue(value)

    def test_http_500(self):
        self.exercise([{"status": 500}], "SERVER", 9)

    def test_http_502(self):
        self.exercise([{"status": 502}], "SERVER", 9)

    def test_http_503(self):
        self.exercise([{"status": 503}], "SERVER", 9)

    def test_http_504(self):
        self.exercise([{"status": 504}], "SERVER", 9)

    def test_network(self):
        self.exercise([{"status": 0, "error": "network_error"}], "NETWORK", 9)

    def test_timeout(self):
        self.exercise([{"status": 0, "error": "timeout"}], "DEADLINE", 9)

    def test_json_error(self):
        self.exercise([{"status": 0, "error": "json_error"}], None, 9)

    def test_http_401(self):
        self.exercise([{"status": 401}], None, 9)

    def test_http_403(self):
        self.exercise([{"status": 403}], None, 2)

    def test_http_429(self):
        self.exercise([{"status": 429}], None, 2)

    def test_observed_recovery(self):
        self.exercise([{"status": 503}], None, 2, recovery=True)

    def test_direct_recovery(self):
        self.exercise([{"status": 503}, {"status": 200, "data": {}}], None, 2)

    def test_cancel_during_transport(self):
        self.exercise([{"status": 503}], None, 1, cancel=True)

    def test_deadline_during_transport(self):
        self.exercise([{"status": 503}], "DEADLINE", 1, deadline=True)


    def test_mixed_server_json_is_not_transient(self):
        self.exercise([{"status": 503}, {"status": 0, "error": "json_error"}], None, 18, mixed=True)

    def test_mixed_server_network_prefers_network(self):
        self.exercise([{"status": 503}, {"status": 0, "error": "network_error"}], "NETWORK", 18, mixed=True)

    def test_mixed_network_timeout_prefers_deadline(self):
        self.exercise([{"status": 0, "error": "network_error"}, {"status": 0, "error": "timeout"}], "DEADLINE", 18, mixed=True)




class TransportSecurityTests(unittest.TestCase):

    def assert_observed_rejected(self, url=None, redirected=False):
        probe = CallbackProbe()
        response = CallbackResponse(url=url)
        if redirected:
            response.request.redirected_from = object()
        probe.observe(response)
        self.assertEqual(response.reads, 0)
        self.assertFalse(probe.observed)
        self.assertFalse(probe.candidates)
        self.assertIsNone(probe.terminal())

    def test_observed_http_rejected(self):
        self.assert_observed_rejected(CallbackResponse.url.replace("https:", "http:"))

    def test_observed_nonstandard_port_rejected(self):
        self.assert_observed_rejected(CallbackResponse.url.replace("api-a-moje.o2.cz", "api-a-moje.o2.cz:444"))

    def test_observed_userinfo_rejected(self):
        self.assert_observed_rejected(CallbackResponse.url.replace("api-a-moje.o2.cz", "synthetic@api-a-moje.o2.cz"))

    def test_observed_redirect_rejected(self):
        self.assert_observed_rejected(redirected=True)

    def test_observed_explicit_https_port_accepted(self):
        probe = CallbackProbe()
        response = CallbackResponse(url=CallbackResponse.url.replace("api-a-moje.o2.cz", "api-a-moje.o2.cz:443"))
        probe.observe(response)
        self.assertEqual(response.reads, 1)
        self.assertEqual(len(probe.observed), 1)

    def assert_page_rejected(self, url):
        probe = DirectFetchProbe()
        probe.url = url
        self.assertEqual(probe.run()["status"], 0)
        self.assertFalse(probe.calls)

    def test_direct_http_page_rejected(self):
        self.assert_page_rejected("http://pwsc-a-moje.o2.cz/dashboard")

    def test_direct_page_port_rejected(self):
        self.assert_page_rejected("https://pwsc-a-moje.o2.cz:444/dashboard")

    def test_direct_page_userinfo_rejected(self):
        self.assert_page_rejected("https://synthetic@pwsc-a-moje.o2.cz/dashboard")

    def test_direct_invalid_endpoint_rejected(self):
        for url in ("http://api-a-moje.o2.cz/test", "https://api-a-moje.o2.cz:444/test", "https://synthetic@api-a-moje.o2.cz/test", "https://example.invalid/test"):
            with self.subTest(url=url):
                probe = DirectFetchProbe()
                probe.fetch.__globals__["endpoint_for"] = lambda ref: url
                self.assertEqual(probe.run()["status"], 0)
                self.assertFalse(probe.calls)

    def test_direct_explicit_https_port_accepted(self):
        probe = DirectFetchProbe()
        probe.url = "https://pwsc-a-moje.o2.cz:443/dashboard"
        probe.fetch.__globals__["endpoint_for"] = lambda ref: "https://api-a-moje.o2.cz:443/test"
        self.assertEqual(probe.run()["status"], 200)
        self.assertEqual(len(probe.calls), 1)

    def test_javascript_redirect_policy(self):
        probe = DirectFetchProbe()
        self.assertEqual(probe.run()["status"], 200)
        script = probe.calls[0][0]
        self.assertIn("redirect: "+repr("error"), script)

    def test_javascript_origin_guards(self):
        probe = DirectFetchProbe()
        self.assertEqual(probe.run()["status"], 200)
        script = probe.calls[0][0]
        self.assertIn("window.location.origin !== "+repr("https://pwsc-a-moje.o2.cz"), script)
        self.assertIn("target.origin !== "+repr("https://api-a-moje.o2.cz"), script)
        self.assertIn("target.username || target.password", script)
        self.assertLess(script.index("window.location.origin"), script.index("fetch("))




class BrowserProfileProtectionTests(unittest.TestCase):
    def setUp(self):
        import tempfile
        from o2_client import _prepare_browser_profile

        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.profile = Path(directory.name) / "browser-profile"
        self.preferences = self.profile / "Default" / "Preferences"
        self.prepare = _prepare_browser_profile

    def write_preferences(self, content):
        self.preferences.parent.mkdir(parents=True, exist_ok=True)
        self.preferences.write_text(content, encoding="utf-8")

    def read_preferences(self):
        import json
        return json.loads(self.preferences.read_text(encoding="utf-8"))

    def test_new_profile(self):
        self.assertFalse(self.profile.exists())
        self.prepare(self.profile)
        self.assertEqual(self.read_preferences(), {
            "credentials_enable_service": False
        })

    def test_existing_profile_without_preferences(self):
        self.profile.mkdir()
        self.prepare(self.profile)
        self.assertIs(
            self.read_preferences()["credentials_enable_service"], False
        )

    def test_missing_preference_preserves_existing_data(self):
        self.write_preferences('{"profile":{"name":"Synthetic"},"other":42}')
        self.prepare(self.profile)
        self.assertEqual(self.read_preferences(), {
            "profile": {"name": "Synthetic"},
            "other": 42,
            "credentials_enable_service": False
        })

    def test_enabled_preference_is_disabled(self):
        self.write_preferences('{"credentials_enable_service":true}')
        self.prepare(self.profile)
        self.assertIs(
            self.read_preferences()["credentials_enable_service"], False
        )

    def test_disabled_preference_preserves_original_bytes(self):
        self.write_preferences('{ "credentials_enable_service": false }')
        original = self.preferences.read_bytes()
        self.prepare(self.profile)
        self.assertEqual(self.preferences.read_bytes(), original)

    def test_invalid_preferences_fail_closed(self):
        from error_types import OperationError
        for content in ('{invalid', '[]', '{"x":1,"x":2}', '{"x":NaN}'):
            with self.subTest(content=content):
                self.write_preferences(content)
                original = self.preferences.read_bytes()
                with self.assertRaises(OperationError):
                    self.prepare(self.profile)
                self.assertEqual(self.preferences.read_bytes(), original)

    def test_replace_failure_preserves_original(self):
        from error_types import OperationError
        from unittest.mock import patch
        self.write_preferences('{"credentials_enable_service":true}')
        original = self.preferences.read_bytes()
        with patch.object(Path, "replace", side_effect=PermissionError):
            with self.assertRaises(OperationError):
                self.prepare(self.profile)
        self.assertEqual(self.preferences.read_bytes(), original)
        self.assertEqual(list(self.preferences.parent.iterdir()), [
            self.preferences
        ])

    def test_unrelated_profile_files_preserved(self):
        self.write_preferences('{}')
        marker = self.profile / "Default" / "synthetic-session-marker"
        marker.write_bytes(b"synthetic-session")
        self.prepare(self.profile)
        self.assertEqual(marker.read_bytes(), b"synthetic-session")

if __name__ == "__main__":
    unittest.main(verbosity=2)
