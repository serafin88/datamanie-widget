import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

import app


class WorkerLifecycleTests(unittest.TestCase):
    'Regression coverage for request ownership and terminal callbacks.'

    def setUp(self):
        self.worker = Mock()
        self.worker.generation = 7
        self.worker.transient_failure = None
        self.worker.wait.return_value = True
        self.widget = SimpleNamespace(
            demo=False, blocked=False, paused=False, configured=True,
            _closing=False, _fetch_generation=7, _refresh_pending=False,
            fetcher=self.worker, fetching=True,
            _transient_failures=0,
            sender=Mock(return_value=self.worker),
            got_result=Mock(), set_error=Mock(),
            check_session_before_refresh=Mock(return_value=True),
            update_status=Mock(), refresh=Mock(),
        )
        # Mirror production authentication state.
        self.widget._auth_protection_hold = None
        self.widget._credentials_edit_pending = False
        self.widget._credentials_edit_active = False
        for name in (
            '_next_fetch_generation', '_invalidate_fetch_generation',
            '_is_current_fetch', '_receive_fetch_result',
            '_receive_fetch_error', 'fetch_finished',
            '_restart_refresh_timer', '_reset_refresh_backoff',
        ):
            setattr(self.widget, name, getattr(app.Widget, name).__get__(self.widget))
        context = patch.object(app, 'diagnostic')
        context.start()
        self.addCleanup(context.stop)

    def test_setup_after_worker_release(self):
        w = self.widget
        w._setup_pending = True
        w._refresh_pending = True
        w.first_run_guide = Mock(side_effect=lambda **kw: self.assertIsNone(w.fetcher))
        w.fetch_finished()
        w.first_run_guide.assert_called_once_with(initial=False)
        self.assertTrue(w._setup_refresh)
        self.assertFalse(w._setup_pending)
        w.refresh.assert_not_called()

    def test_generation_allocation(self):
        self.assertEqual(self.widget._next_fetch_generation(), 8)
        self.assertEqual(self.widget._next_fetch_generation(), 9)

    def test_generation_invalidation(self):
        self.widget._invalidate_fetch_generation()
        self.assertFalse(self.widget._is_current_fetch(self.worker, 7))

    def test_current_result_accepted(self):
        data = dict(remaining_gb=50)
        self.widget._receive_fetch_result(data)
        self.widget.got_result.assert_called_once_with(data)
        self.assertEqual(self.widget._fetch_generation, 8)

    def test_current_error_accepted(self):
        self.widget._receive_fetch_error('failure')
        self.widget.set_error.assert_called_once_with('failure')
        self.assertEqual(self.widget._fetch_generation, 8)

    def test_invalidated_result_rejected(self):
        self.widget._invalidate_fetch_generation()
        self.widget._receive_fetch_result({})
        self.widget.got_result.assert_not_called()

    def test_invalidated_error_rejected(self):
        self.widget._invalidate_fetch_generation()
        self.widget._receive_fetch_error('late')
        self.widget.set_error.assert_not_called()

    def test_foreign_worker_rejected(self):
        foreign = Mock(generation=7)
        self.widget.sender.return_value = foreign
        self.widget._receive_fetch_result({})
        self.widget._receive_fetch_error('late')
        self.widget.got_result.assert_not_called()
        self.widget.set_error.assert_not_called()

    def test_missing_sender_rejected(self):
        self.widget.sender.return_value = None
        self.widget._receive_fetch_result({})
        self.widget._receive_fetch_error('late')
        self.widget.got_result.assert_not_called()
        self.widget.set_error.assert_not_called()

    def test_duplicate_terminal_signal_rejected(self):
        self.widget._receive_fetch_result({})
        self.widget._receive_fetch_result({})
        self.widget._receive_fetch_error('late')
        self.widget.got_result.assert_called_once()
        self.widget.set_error.assert_not_called()

    def test_session_revalidation_rejects_result(self):
        self.widget.check_session_before_refresh.return_value = False
        self.widget._receive_fetch_result({})
        self.widget.got_result.assert_not_called()
        self.assertEqual(self.widget._fetch_generation, 8)

    def test_session_revalidation_rejects_error(self):
        self.widget.check_session_before_refresh.return_value = False
        self.widget._receive_fetch_error('failure')
        self.widget.set_error.assert_not_called()

    def test_closing_rejects_callbacks(self):
        self.widget._closing = True
        self.widget._receive_fetch_result({})
        self.widget._receive_fetch_error('late')
        self.widget.got_result.assert_not_called()
        self.widget.set_error.assert_not_called()
        self.widget.check_session_before_refresh.assert_not_called()

    def test_completion_releases_worker(self):
        self.widget.fetch_finished()
        self.worker.wait.assert_called_once()
        self.worker.deleteLater.assert_called_once()
        self.assertIsNone(self.widget.fetcher)
        self.assertFalse(self.widget.fetching)
        self.widget.refresh.assert_not_called()

    def test_foreign_completion_ignored(self):
        self.widget.sender.return_value = Mock()
        self.widget.fetch_finished()
        self.assertIs(self.widget.fetcher, self.worker)
        self.worker.wait.assert_not_called()

    def test_pending_refresh_starts_after_release(self):
        self.widget._refresh_pending = True
        def verify_release():
            self.assertIsNone(self.widget.fetcher)
            self.worker.wait.assert_called_once()
            self.assertFalse(self.widget._refresh_pending)
        self.widget.refresh.side_effect = verify_release
        self.widget.fetch_finished()
        self.widget.refresh.assert_called_once()
        self.widget.fetch_finished()
        self.widget.refresh.assert_called_once()

    def test_paused_completion_does_not_restart(self):
        self.widget.paused = True
        self.widget._refresh_pending = True
        self.widget.fetch_finished()
        self.assertIsNone(self.widget.fetcher)
        self.assertFalse(self.widget._refresh_pending)
        self.widget.refresh.assert_not_called()


    def test_pause_invalidates_running_worker(self):
        w = self.widget
        w.settings = {}
        w.timer = Mock()
        w.persist_preferences = Mock()
        self.worker.isRunning.return_value = True
        app.Widget.toggle_pause(w)
        self.assertTrue(w.paused)
        self.assertEqual(w._fetch_generation, 8)
        self.assertFalse(w._refresh_pending)
        self.worker.requestInterruption.assert_called_once()
        w.timer.stop.assert_called_once()

    def test_resume_defers_until_worker_release(self):
        w = self.widget
        w.paused = True
        w.settings = {}
        w.timer = Mock()
        w.interval = 10
        w.persist_preferences = Mock()
        app.Widget.toggle_pause(w)
        self.assertFalse(w.paused)
        self.assertTrue(w._refresh_pending)
        w.refresh.assert_not_called()

    def test_resume_without_worker_refreshes(self):
        w = self.widget
        w.paused = True
        w.fetcher = None
        w.settings = {}
        w.timer = Mock()
        w.interval = 10
        w.persist_preferences = Mock()
        app.Widget.toggle_pause(w)
        self.assertFalse(w.paused)
        self.assertFalse(w._refresh_pending)
        w.refresh.assert_called_once()

    def test_finished_owned_worker_prevents_refresh(self):
        self.worker.isRunning.return_value = False
        app.Widget.refresh(self.widget)
        self.widget.check_session_before_refresh.assert_not_called()
        self.assertIs(self.widget.fetcher, self.worker)

    def test_closing_prevents_refresh(self):
        self.widget._closing = True
        self.widget.fetcher = None
        app.Widget.refresh(self.widget)
        self.widget.check_session_before_refresh.assert_not_called()

    def test_owned_worker_prevents_session_reset(self):
        with self.assertRaises(RuntimeError):
            app.Widget.begin_session_reset(self.widget)
        with self.assertRaises(RuntimeError):
            app.Widget.finish_session_reset(self.widget, 'present')
        self.assertEqual(self.widget._fetch_generation, 7)

    def test_close_without_worker(self):
        w = self.widget
        w.fetcher = None
        w._refresh_pending = True
        for name in ('timer', 'age_timer', '_dpi_timer', '_dpi_rebuild_timer'):
            setattr(w, name, Mock())
        event = Mock()
        with patch.object(app, 'QApplication') as application:
            app.Widget.closeEvent(w, event)
            application.instance.return_value.quit.assert_called_once()
        self.assertTrue(w._closing)
        self.assertFalse(w._refresh_pending)
        self.assertEqual(w._fetch_generation, 8)
        event.accept.assert_called_once()
        event.ignore.assert_not_called()
        for timer in (w.timer, w.age_timer, w._dpi_timer, w._dpi_rebuild_timer):
            timer.stop.assert_called_once()

    def test_close_retains_running_worker(self):
        w = self.widget
        w.hide = Mock()
        w._refresh_pending = True
        for name in ('timer', 'age_timer', '_dpi_timer', '_dpi_rebuild_timer'):
            setattr(w, name, Mock())
        self.worker.isRunning.return_value = True
        event = Mock()
        with patch.object(app, 'QApplication') as application:
            app.Widget.closeEvent(w, event)
            app.Widget.closeEvent(w, event)
            application.instance.return_value.quit.assert_not_called()
        self.assertTrue(w._closing)
        self.assertEqual(w._fetch_generation, 8)
        self.assertFalse(w._refresh_pending)
        self.assertIs(w.fetcher, self.worker)
        self.worker.requestInterruption.assert_called_once()
        self.worker.wait.assert_not_called()
        self.assertEqual(event.ignore.call_count, 2)
        for timer in (w.timer, w.age_timer, w._dpi_timer, w._dpi_rebuild_timer):
            timer.stop.assert_called_once()

    def test_shutdown_completion_quits_after_release(self):
        w = self.widget
        w._closing = True
        w._refresh_pending = True
        def verify_exit():
            self.assertIsNone(w.fetcher)
            self.assertFalse(w.fetching)
            self.worker.wait.assert_called_once()
            self.worker.deleteLater.assert_called_once()
        with patch.object(app, 'QApplication') as application:
            quit_app = application.instance.return_value.quit
            quit_app.side_effect = verify_exit
            w.fetch_finished()
            w.fetch_finished()
            quit_app.assert_called_once()
        w.refresh.assert_not_called()
        self.assertFalse(w._refresh_pending)

    def test_shutdown_during_resume_prevents_timer_restart(self):
        w = self.widget
        w.paused = True
        w.settings = {}
        w.timer = Mock()
        w.interval = 10
        def close_during_persistence():
            w._closing = True
        w.persist_preferences = Mock(side_effect=close_during_persistence)
        app.Widget.toggle_pause(w)
        w.timer.start.assert_not_called()
        w.refresh.assert_not_called()
        self.assertFalse(w._refresh_pending)

class QtWorkerLifecycleTests(unittest.TestCase):
    'Exercise real queued Qt signals without network access.'

    @classmethod
    def setUpClass(cls):
        cls.qt = app.QApplication.instance() or app.QApplication([])

    def setUp(self):
        from datetime import datetime, timedelta, timezone
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from threading import Event
        from PySide6.QtCore import QThread, Signal, QTimer
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        root = Path(directory.name)
        now = datetime.now(timezone.utc)
        self.previous = dict(total_gb=100, remaining_gb=60, credit=200,
            expiry_iso=(now+timedelta(days=15)).isoformat(),
            updated_at=now.isoformat(), dashboard_ref='O2PRP.TARIFF.123', phone='')
        self.workers = []
        self.worker_actions = []
        owner = self
        class ProbeWorker(QThread):
            result = Signal(dict)
            error = Signal(str)
            def __init__(self, ref, show_browser=False, phone='', parent=None, *, generation):
                super().__init__(parent)
                self.generation = generation
                self.transient_failure = None
                self.number = len(owner.workers)
                self.entered = Event()
                self.release = Event()
                self.exited = Event()
                self.interrupted = False
                owner.workers.append(self)
            def run(self):
                self.entered.set()
                try:
                    if self.release.wait(10):
                        self.interrupted = self.isInterruptionRequested()
                        if self.number < len(owner.worker_actions):
                            owner.worker_actions[self.number](self)
                            return
                        self.result.emit(dict(owner.previous, remaining_gb=50 if self.number==0 else 40))
                        if self.number==0:
                            self.error.emit('Late failure')
                finally:
                    self.exited.set()
        context = patch.multiple(app, ROOT=root, CONFIG=root/'settings.json', CACHE=root/'last_data.json')
        context.start()
        self.addCleanup(context.stop)
        for name, value in (('credential_state', 'present'), ('get_credentials', ('test@example.invalid', 'test-only')), ('initial_language', 'cs')):
            context = patch.object(app, name, return_value=value)
            context.start()
            self.addCleanup(context.stop)
        for name in ('diagnostic', 'show_warning'):
            context = patch.object(app, name)
            context.start()
            self.addCleanup(context.stop)
        context = patch.object(app, 'FetchThread', ProbeWorker)
        context.start()
        self.addCleanup(context.stop)
        previous_quit = self.qt.quitOnLastWindowClosed()
        self.qt.setQuitOnLastWindowClosed(False)
        self.addCleanup(self.qt.setQuitOnLastWindowClosed, previous_quit)
        app.write_json(app.CONFIG, dict(dashboard_ref='auto', phone='', language='cs', theme='light', paused=False, refresh_minutes=15, welcome_seen=True))
        app.write_json(app.CACHE, self.previous)
        with patch.object(QTimer, 'singleShot'):
            self.widget = app.Widget(demo=False)
        self.addCleanup(self.dispose)
        self.widget.timer.stop()
        self.assertEqual(self.widget.values.get('remaining_gb'), 60)

    def until(self, predicate):
        import time
        deadline = time.monotonic()+5
        while not predicate():
            self.qt.processEvents()
            if time.monotonic()>deadline:
                self.fail('Qt integration timeout')
            time.sleep(0.005)
        self.qt.processEvents()

    def dispose(self):
        w = self.widget
        w._closing = True
        w._refresh_pending = False
        for timer in (w.timer, w.age_timer, w._dpi_timer, w._dpi_rebuild_timer):
            timer.stop()
        for worker in self.workers:
            worker.release.set()
        if w.fetcher is not None:
            self.assertTrue(w.fetcher.wait(12000))
        self.qt.processEvents()
        w.close()
        w.deleteLater()
        self.qt.processEvents()

    def test_real_pause_resume(self):
        w = self.widget
        w.refresh()
        self.until(lambda: len(self.workers)==1 and self.workers[0].entered.is_set())
        w.toggle_pause()
        self.assertTrue(self.workers[0].isInterruptionRequested())
        w.toggle_pause()
        w.timer.stop()
        self.assertTrue(w._refresh_pending)
        self.assertEqual(len(self.workers), 1)
        self.workers[0].release.set()
        self.until(lambda: len(self.workers)==2 and self.workers[1].entered.is_set())
        self.assertTrue(self.workers[0].interrupted)
        self.assertIs(w.fetcher, self.workers[1])
        self.assertEqual(w.values.get('remaining_gb'), 60)
        cached, status = app.read_json_object(app.CACHE)
        self.assertEqual((status, cached.get('remaining_gb')), ('ok', 60))
        self.assertFalse(w.last_error)
        self.workers[1].release.set()
        self.until(lambda: w.fetcher is None)
        self.assertEqual(w.values.get('remaining_gb'), 40)
        cached, status = app.read_json_object(app.CACHE)
        self.assertEqual((status, cached.get('remaining_gb')), ('ok', 40))
        self.assertFalse(w.fetching)
        self.assertFalse(w._refresh_pending)

    def test_real_shutdown(self):
        from PySide6.QtCore import QTimer
        w = self.widget
        w.show()
        w.refresh()
        self.until(lambda: len(self.workers)==1 and self.workers[0].entered.is_set())
        worker = self.workers[0]
        w.close()
        self.assertTrue(w._closing)
        self.assertTrue(worker.isInterruptionRequested())
        self.assertIs(w.fetcher, worker)
        self.assertFalse(w.isVisible())
        self.assertFalse(any(t.isActive() for t in (w.timer, w.age_timer, w._dpi_timer, w._dpi_rebuild_timer)))
        w.refresh()
        watchdog = QTimer()
        watchdog.setSingleShot(True)
        watchdog.timeout.connect(lambda: self.qt.exit(1))
        watchdog.start(5000)
        QTimer.singleShot(0, worker.release.set)
        try:
            rc = self.qt.exec()
        finally:
            watchdog.stop()
        self.assertEqual(rc, 0)
        self.assertTrue(worker.exited.is_set())
        self.assertIsNone(w.fetcher)
        self.assertFalse(w.fetching)
        self.assertFalse(w.last_error)
        self.assertEqual(w.values.get('remaining_gb'), 60)
        cached, status = app.read_json_object(app.CACHE)
        self.assertEqual((status, cached.get('remaining_gb')), ('ok', 60))
        self.assertEqual(len(self.workers), 1)


    def run_backoff_worker(self, kind=None, result=None):
        w = self.widget
        def action(worker):
            worker.transient_failure = kind
            if result is None:
                worker.error.emit("Synthetic request failure")
            else:
                worker.result.emit(result)
        self.worker_actions.append(action)
        w.refresh()
        self.until(lambda: w.fetcher is not None and w.fetcher.entered.is_set())
        w.fetcher.release.set()
        self.until(lambda: w.fetcher is None)
        self.assertFalse(w.fetching)

    def assert_backoff(self, count, minutes):
        w = self.widget
        self.assertEqual(w._transient_failures, count)
        self.assertEqual(w.timer.interval(), minutes * 60000)
        self.assertTrue(w.timer.isActive())
        self.assertEqual(w.settings["refresh_minutes"], 15)

    def test_real_typed_backoff_saturates(self):
        kinds = app.TransientFailureKind
        for kind, count, minutes in ((kinds.SERVER, 1, 30), (kinds.NETWORK, 2, 60), (kinds.DEADLINE, 3, 60), (kinds.SERVER, 3, 60)):
            self.run_backoff_worker(kind)
            self.assert_backoff(count, minutes)
        saved, status = app.read_json_object(app.CONFIG)
        self.assertEqual((status, saved["refresh_minutes"]), ("ok", 15))

    def test_real_untyped_error_preserves_backoff(self):
        self.run_backoff_worker(app.TransientFailureKind.SERVER)
        self.run_backoff_worker()
        self.assert_backoff(1, 30)

    def test_real_valid_result_resets_backoff(self):
        self.run_backoff_worker(app.TransientFailureKind.NETWORK)
        self.run_backoff_worker(result=dict(self.previous, remaining_gb=45))
        self.assert_backoff(0, 15)
        cached, status = app.read_json_object(app.CACHE)
        self.assertEqual((status, cached["remaining_gb"]), ("ok", 45))

    def test_real_cache_failure_preserves_backoff(self):
        self.run_backoff_worker(app.TransientFailureKind.SERVER)
        with patch.object(app, "write_json", side_effect=OSError("Synthetic cache failure")):
            self.run_backoff_worker(result=dict(self.previous, remaining_gb=45))
        self.assert_backoff(1, 30)
        cached, status = app.read_json_object(app.CACHE)
        self.assertEqual((status, cached["remaining_gb"]), ("ok", 60))
        self.assertTrue(self.widget.last_error)

    def test_real_pause_rejects_stale_typed_error(self):
        w = self.widget
        self.run_backoff_worker(app.TransientFailureKind.SERVER)
        def stale(worker):
            worker.transient_failure = app.TransientFailureKind.NETWORK
            worker.error.emit("Stale typed failure")
        self.worker_actions.append(stale)
        self.worker_actions.append(lambda worker: None)
        w.refresh()
        self.until(lambda: w.fetcher is not None and w.fetcher.entered.is_set())
        worker = w.fetcher
        w.toggle_pause()
        self.assertFalse(w.timer.isActive())
        self.assertEqual(w._transient_failures, 1)
        w.toggle_pause()
        self.assert_backoff(1, 30)
        worker.release.set()
        self.until(lambda: len(self.workers) == 3 and self.workers[2].entered.is_set())
        self.assert_backoff(1, 30)
        self.workers[2].release.set()
        self.until(lambda: w.fetcher is None)

    def test_real_session_block_resets_backoff(self):
        self.run_backoff_worker(app.TransientFailureKind.SERVER)
        w = self.widget
        w.activate_session_block("config_invalid", "invalid")
        self.assertTrue(w.blocked)
        self.assertFalse(w.configured)
        self.assertFalse(w.timer.isActive())
        self.assertEqual(w._transient_failures, 0)
        self.assertEqual(w.values, {})

    def test_real_session_reset_clears_backoff(self):
        self.run_backoff_worker(app.TransientFailureKind.SERVER)
        w = self.widget
        w.begin_session_reset()
        self.assertTrue(w.blocked)
        self.assertFalse(w.timer.isActive())
        self.assertEqual(w._transient_failures, 0)
        self.assertFalse(app.CACHE.exists())
        w.finish_session_reset("present")
        self.assertFalse(w.blocked)
        self.assertTrue(w.configured)
        self.assertEqual(w._transient_failures, 0)
        self.assertFalse(w.timer.isActive())

    def test_real_account_selection_resets_backoff(self):
        self.run_backoff_worker(app.TransientFailureKind.SERVER)
        w = self.widget
        self.assertTrue(w.commit_account_selection("O2PRP.TARIFF.456", ""))
        self.assert_backoff(0, 15)
        self.assertFalse(app.CACHE.exists())
        self.assertEqual(w.values, {})
        saved, status = app.read_json_object(app.CONFIG)
        self.assertEqual((status, saved["dashboard_ref"]), ("ok", "O2PRP.TARIFF.456"))


class WidgetBackoffTests(unittest.TestCase):
    def setUp(self):
        import ast
        import types
        from pathlib import Path
        from enum import Enum
        from unittest.mock import Mock
        from PySide6.QtCore import Slot
        source = Path(__file__).with_name('app.py').read_text(encoding='utf-8-sig')
        tree = ast.parse(source)
        widget, = [node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == 'Widget']
        helper_names = {'TransientFailureKind', 'effective_refresh_minutes'}
        client = ast.parse(Path(__file__).with_name("o2_client.py").read_text(encoding="utf-8-sig"))
        helpers = [node for node in client.body+tree.body if isinstance(node, (ast.ClassDef, ast.FunctionDef)) and node.name in helper_names]
        names = {'_restart_refresh_timer', '_reset_refresh_backoff', '_next_fetch_generation', '_invalidate_fetch_generation', '_is_current_fetch', '_receive_fetch_error', '_receive_fetch_result', 'got_result', 'toggle_pause', 'set_interval'}
        methods = [node for node in widget.body if isinstance(node, ast.FunctionDef) and node.name in names]
        self.assertEqual({node.name for node in helpers}, helper_names)
        self.assertEqual({node.name for node in methods}, names)
        self.valid = dict(dashboard_ref='O2PRP.TARIFF.123', phone='', remaining_gb=60, total_gb=100)
        self.namespace = dict(Enum=Enum, Slot=Slot, diagnostic=Mock(), CACHE=Path('synthetic-unused-cache.json'), write_json=Mock(), validate_account_data=Mock(side_effect=lambda value: dict(value) if value == self.valid else None))
        from data_validation import REFRESH_INTERVALS
        self.namespace['REFRESH_INTERVALS'] = REFRESH_INTERVALS
        from error_types import ErrorKind
        self.namespace['ErrorKind'] = ErrorKind
        from log_manager import LogEvent
        self.namespace['LogEvent'] = LogEvent
        self.namespace['safe_tooltip'] = app.safe_tooltip
        exec(compile(ast.Module(body=helpers+methods, type_ignores=[]), '<production-widget-backoff>', 'exec'), self.namespace)
        self.kind = self.namespace['TransientFailureKind']
        self.p = types.SimpleNamespace(demo=False, blocked=False, paused=False, configured=True, _closing=False, _fetch_generation=7, _refresh_pending=False, fetcher=None, fetching=True, interval=10, _transient_failures=0, timer=Mock(), settings=dict(refresh_minutes=10, paused=False, dashboard_ref='auto', phone=''), sender=Mock(return_value=None), set_error=Mock(), check_session_before_refresh=Mock(return_value=True), persist_preferences=Mock(), update_status=Mock(), update_values=Mock(), refresh=Mock(), updated=Mock(), values={}, last_error=False, error_label='')
        self.p._auth_protection_hold = None
        self.p._credentials_edit_pending = False
        self.p._credentials_edit_active = False
        for name in names:
            setattr(self.p, name, types.MethodType(self.namespace[name], self.p))

    def worker(self, kind=None):
        from unittest.mock import Mock
        worker = Mock()
        worker.generation = self.p._next_fetch_generation()
        worker.transient_failure = kind
        self.p.fetcher = worker
        self.p.sender.return_value = worker
        return worker

    def error(self, kind):
        self.worker(kind)
        self.p._receive_fetch_error('synthetic-error')

    def intervals(self):
        return [call.args[0] // 60000 for call in self.p.timer.start.call_args_list]

    def test_typed_failures_increase_and_saturate_backoff(self):
        for kind in (self.kind.SERVER, self.kind.NETWORK, self.kind.DEADLINE, self.kind.SERVER):
            self.error(kind)
        self.assertEqual(self.intervals(), [20, 40, 60, 60])
        self.assertEqual(self.p._transient_failures, 3)
        self.assertEqual(self.p.settings['refresh_minutes'], 10)

    def test_untyped_error_preserves_backoff(self):
        self.error(self.kind.SERVER)
        self.error(None)
        self.error('server')
        self.assertEqual(self.intervals(), [20])
        self.assertEqual(self.p._transient_failures, 1)
        self.assertEqual(self.p.set_error.call_count, 3)

    def test_duplicate_terminal_error_is_ignored(self):
        self.error(self.kind.SERVER)
        self.p._receive_fetch_error('duplicate')
        self.assertEqual(self.p._transient_failures, 1)
        self.assertEqual(self.intervals(), [20])
        self.p.set_error.assert_called_once()

    def test_stale_worker_error_is_ignored(self):
        self.worker(self.kind.SERVER)
        self.p._invalidate_fetch_generation()
        self.p._receive_fetch_error('stale')
        self.assertEqual(self.p._transient_failures, 0)
        self.p.timer.start.assert_not_called()
        self.p.set_error.assert_not_called()

    def test_foreign_worker_error_is_ignored(self):
        from unittest.mock import Mock
        self.worker(self.kind.SERVER)
        foreign = Mock()
        foreign.generation = self.p._fetch_generation
        foreign.transient_failure = self.kind.SERVER
        self.p.sender.return_value = foreign
        self.p._receive_fetch_error('foreign')
        self.assertEqual(self.p._transient_failures, 0)
        self.p.timer.start.assert_not_called()
        self.p.set_error.assert_not_called()

    def test_rejected_session_preserves_backoff(self):
        self.p._transient_failures = 2
        self.p.check_session_before_refresh.return_value = False
        self.error(self.kind.SERVER)
        self.assertEqual(self.p._transient_failures, 2)
        self.p.timer.start.assert_not_called()
        self.p.set_error.assert_not_called()

    def test_inactive_widget_cannot_restart_timer(self):
        for name, value in (('paused', True), ('demo', True), ('blocked', True), ('configured', False), ('_closing', True)):
            with self.subTest(state=name):
                original = getattr(self.p, name)
                setattr(self.p, name, value)
                try:
                    self.p._restart_refresh_timer()
                    self.p.timer.start.assert_not_called()
                finally:
                    setattr(self.p, name, original)

    def test_valid_current_result_resets_backoff(self):
        self.error(self.kind.SERVER)
        self.worker()
        self.p._receive_fetch_result(dict(self.valid))
        self.assertEqual(self.p._transient_failures, 0)
        self.assertEqual(self.intervals(), [20, 10])
        self.assertEqual(self.p.values, self.valid)
        self.namespace['write_json'].assert_called_once()

    def test_invalid_result_preserves_backoff(self):
        self.error(self.kind.SERVER)
        self.worker()
        self.p._receive_fetch_result({})
        self.assertEqual(self.p._transient_failures, 1)
        self.assertEqual(self.intervals(), [20])
        self.namespace['write_json'].assert_not_called()

    def test_cache_write_failure_preserves_backoff(self):
        self.error(self.kind.SERVER)
        self.namespace['write_json'].side_effect = OSError('synthetic cache failure')
        self.worker()
        self.p._receive_fetch_result(dict(self.valid))
        self.assertEqual(self.p._transient_failures, 1)
        self.assertEqual(self.intervals(), [20])
        self.p.set_error.assert_called_with('other')

    def test_pause_resume_preserves_backoff(self):
        self.error(self.kind.SERVER)
        self.p.fetcher = None
        self.p.toggle_pause()
        self.assertTrue(self.p.paused)
        self.p.timer.stop.assert_called_once()
        self.p.toggle_pause()
        self.assertFalse(self.p.paused)
        self.assertEqual(self.p._transient_failures, 1)
        self.assertEqual(self.intervals(), [20, 20])
        self.p.refresh.assert_called_once()

    def test_interval_change_recalculates_backoff(self):
        self.error(self.kind.SERVER)
        self.p.set_interval(15)
        self.assertEqual(self.p._transient_failures, 1)
        self.assertEqual(self.p.settings['refresh_minutes'], 15)
        self.assertEqual(self.intervals(), [20, 30])


if __name__ == '__main__':
    unittest.main()
