"""Regression coverage for exclusive credential editing."""

import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

import app


class CredentialLifecycleTests(unittest.TestCase):
    # Exercise production lifecycle methods with controlled worker
    # ownership and mocked side effects, without a live account.
    def setUp(self):
        self.worker = Mock()
        self.worker.isRunning.return_value = True
        self.worker.wait.return_value = True
        self.events = []

        self.w = SimpleNamespace(
            demo=False,
            blocked=False,
            configured=True,
            paused=False,
            fetching=False,
            fetcher=None,
            _closing=False,
            _fetch_generation=7,
            _refresh_pending=False,
            _credentials_edit_pending=False,
            _credentials_edit_active=False,
            _auth_protection_hold=None,
            sender=Mock(return_value=self.worker),
            update_status=Mock(),
            _restart_refresh_timer=Mock(),
            check_session_before_refresh=Mock(return_value=False),
            refresh=Mock(),
        )

        for name in (
            'edit_credentials',
            'fetch_finished',
            '_invalidate_fetch_generation',
        ):
            setattr(
                self.w,
                name,
                getattr(app.Widget, name).__get__(self.w),
            )

        self.w._edit_credentials_dialog = Mock(
            side_effect=self.dialog
        )

        context = patch.object(app, 'diagnostic')
        context.start()
        self.addCleanup(context.stop)

        self.application = Mock()
        context = patch.object(app, 'QApplication', self.application)
        context.start()
        self.addCleanup(context.stop)

    def dialog(self):
        self.assertIsNone(self.w.fetcher)
        self.assertTrue(self.w._credentials_edit_active)
        self.events.append('dialog')
        return False

    def own_worker(self):
        self.w.fetcher = self.worker
        self.w.fetching = True

    def request_edit(self):
        self.own_worker()
        self.w.edit_credentials()
        self.assertTrue(self.w._credentials_edit_pending)
        self.w._edit_credentials_dialog.assert_not_called()

    def finish(self):
        self.w.fetch_finished()

    def assert_no_change(self):
        self.w.refresh.assert_not_called()
        self.w._restart_refresh_timer.assert_not_called()

    def test_idle_cancel(self):
        self.assertFalse(self.w.edit_credentials())
        self.w._edit_credentials_dialog.assert_called_once()
        self.assertFalse(self.w._credentials_edit_active)
        self.assert_no_change()

    def test_idle_save(self):
        self.w._edit_credentials_dialog.side_effect = None
        self.w._edit_credentials_dialog.return_value = True
        self.assertTrue(self.w.edit_credentials())
        self.w._restart_refresh_timer.assert_called_once()
        self.w.refresh.assert_called_once_with(explicit=True)
        self.assertFalse(self.w._credentials_edit_active)

    def test_active_request_interrupts_worker(self):
        self.request_edit()
        self.worker.requestInterruption.assert_called_once()
        self.assertIs(self.w.fetcher, self.worker)
        self.assert_no_change()

    def test_duplicate_requests(self):
        self.request_edit()
        self.w.edit_credentials()
        self.w.edit_credentials()
        self.worker.requestInterruption.assert_called_once()
        self.finish()
        self.w._edit_credentials_dialog.assert_called_once()

    def test_worker_released_before_dialog(self):
        self.request_edit()

        def wait():
            self.events.append('wait')
            return True

        self.worker.wait.side_effect = wait
        self.worker.deleteLater.side_effect = (
            lambda: self.events.append('delete')
        )

        self.finish()
        self.assertEqual(self.events, ['wait', 'delete', 'dialog'])
        self.assertIsNone(self.w.fetcher)
        self.assertFalse(self.w.fetching)
        self.assertFalse(self.w._credentials_edit_pending)

    def test_finished_but_still_owned_worker(self):
        self.worker.isRunning.return_value = False
        self.request_edit()
        self.worker.requestInterruption.assert_not_called()
        self.finish()
        self.w._edit_credentials_dialog.assert_called_once()

    def test_duplicate_finished_signal(self):
        self.request_edit()
        self.finish()
        self.finish()
        self.w._edit_credentials_dialog.assert_called_once()

    def test_foreign_finished_signal(self):
        self.request_edit()
        self.w.sender.return_value = Mock()
        self.finish()
        self.assertIs(self.w.fetcher, self.worker)
        self.assertTrue(self.w._credentials_edit_pending)
        self.w._edit_credentials_dialog.assert_not_called()
        self.worker.wait.assert_not_called()

    def test_shutdown_prevents_dialog(self):
        self.request_edit()
        self.w._closing = True
        self.finish()
        self.w._edit_credentials_dialog.assert_not_called()
        self.assertFalse(self.w._credentials_edit_pending)
        self.assert_no_change()

    def test_session_block_prevents_dialog(self):
        self.request_edit()
        self.w.blocked = True
        self.finish()
        self.w._edit_credentials_dialog.assert_not_called()
        self.assertFalse(self.w._credentials_edit_pending)
        self.assert_no_change()

    def test_cancel_preserves_deferred_refresh(self):
        self.request_edit()
        self.w._refresh_pending = True
        self.finish()
        self.w._edit_credentials_dialog.assert_called_once()
        self.w.refresh.assert_called_once_with()
        self.assertFalse(self.w._refresh_pending)

    def test_save_replaces_deferred_refresh(self):
        self.request_edit()
        self.w._refresh_pending = True
        self.w._edit_credentials_dialog.side_effect = None
        self.w._edit_credentials_dialog.return_value = True
        self.finish()
        self.w.refresh.assert_called_once_with(explicit=True)
        self.assertFalse(self.w._refresh_pending)

    def test_cancel_preserves_auth_hold(self):
        self.request_edit()
        hold = object()
        self.w._auth_protection_hold = hold
        self.w._refresh_pending = True
        self.finish()
        self.assertIs(self.w._auth_protection_hold, hold)
        self.w._edit_credentials_dialog.assert_called_once()
        self.assert_no_change()

    def test_cancel_preserves_pause(self):
        self.request_edit()
        self.w.paused = True
        self.w._refresh_pending = True
        self.finish()
        self.assertTrue(self.w.paused)
        self.w._edit_credentials_dialog.assert_called_once()
        self.assert_no_change()

    def test_modal_reentry_is_ignored(self):
        def nested_dialog():
            self.assertTrue(self.w._credentials_edit_active)
            self.w.edit_credentials()
            return False

        self.w._edit_credentials_dialog.side_effect = nested_dialog
        self.w.edit_credentials()
        self.w._edit_credentials_dialog.assert_called_once()
        self.assertFalse(self.w._credentials_edit_active)

    # Both automatic and explicit refreshes must respect edit guards.
    def assert_refresh_guard(self, field):
        setattr(self.w, field, True)
        with patch.object(app, 'FetchThread') as factory:
            app.Widget.refresh(self.w)
            app.Widget.refresh(self.w, explicit=True)
            factory.assert_not_called()
        self.w.check_session_before_refresh.assert_not_called()
        self.assertIsNone(self.w.fetcher)

    def test_pending_refresh_guard(self):
        self.assert_refresh_guard('_credentials_edit_pending')

    def test_active_refresh_guard(self):
        self.assert_refresh_guard('_credentials_edit_active')

    def test_refresh_guard_released_after_cancel(self):
        self.w.edit_credentials()
        self.assertFalse(self.w._credentials_edit_active)
        app.Widget.refresh(self.w)
        self.w.check_session_before_refresh.assert_called_once()

    def test_exception_releases_modal_guard(self):
        self.w._edit_credentials_dialog.side_effect = RuntimeError(
            'Synthetic dialog failure'
        )
        with self.assertRaises(RuntimeError):
            self.w.edit_credentials()
        self.assertFalse(self.w._credentials_edit_active)
        self.assert_no_change()

    def test_demo_prevents_credential_edit(self):
        self.w.demo = True
        self.w.edit_credentials()
        self.w._edit_credentials_dialog.assert_not_called()
        self.assert_no_change()

    def test_explicit_save_during_auth_hold(self):
        hold = object()
        self.w._auth_protection_hold = hold
        self.w._edit_credentials_dialog.side_effect = None
        self.w._edit_credentials_dialog.return_value = True
        self.assertTrue(self.w.edit_credentials())
        self.w.refresh.assert_called_once_with(explicit=True)
        self.assertIs(self.w._auth_protection_hold, hold)



class QtCredentialLifecycleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from PySide6.QtWidgets import QApplication
        cls.qt = QApplication.instance() or QApplication([])

    # Use real Qt dialogs, timers and worker threads while replacing
    # credential storage, session resets and production worker creation.
    def setUp(self):
        import time
        from threading import Event
        from PySide6.QtCore import QThread, QTimer, Qt
        from PySide6.QtWidgets import QWidget

        self.events = []
        self.refresh_calls = []
        self.errors = []
        self.dialog_count = 0
        self.workers = []
        self.save = Mock()
        self.warning = Mock()
        self.owner = self

        owner = self

        # Model cooperative cancellation with a bounded worker lifetime.
        # Record actual thread exit before allowing dialog interaction.
        class ProbeWorker(QThread):
            def __init__(self):
                super().__init__()
                self.entered = Event()
                self.exited = Event()

            def run(self):
                self.entered.set()
                deadline = time.monotonic() + 3
                while not self.isInterruptionRequested():
                    if time.monotonic() >= deadline:
                        owner.errors.append('Worker interruption timeout')
                        break
                    self.msleep(5)
                self.msleep(20)
                owner.events.append('worker-exited')
                self.exited.set()

        class Harness(QWidget):
            edit_credentials = app.Widget.edit_credentials
            _edit_credentials_dialog = app.Widget._edit_credentials_dialog
            fetch_finished = app.Widget.fetch_finished
            _invalidate_fetch_generation = app.Widget._invalidate_fetch_generation

            def refresh(self, explicit=False):
                owner.refresh_calls.append(explicit)
                return app.Widget.refresh(self, explicit=explicit)

        self.worker_type = ProbeWorker
        self.w = Harness()
        self.w.demo = False
        self.w.blocked = False
        self.w.configured = True
        self.w.paused = False
        self.w.fetching = False
        self.w.fetcher = None
        self.w._closing = False
        self.w._fetch_generation = 7
        self.w._refresh_pending = False
        self.w._credentials_edit_pending = False
        self.w._credentials_edit_active = False
        self.w._auth_protection_hold = None
        self.w.update_status = Mock()
        self.w._restart_refresh_timer = Mock()
        self.w.check_session_before_refresh = Mock(return_value=False)
        self.w.begin_session_reset = Mock()
        self.w.finish_session_reset = Mock()

        for name, value in (
            ('get_credentials', Mock(return_value=(
                'original@example.invalid', 'synthetic'
            ))),
            ('save_credentials', self.save),
            ('show_warning', self.warning),
            ('show_information', Mock()),
            ('show_critical', Mock()),
            ('diagnostic', Mock()),
            ('FetchThread', Mock(side_effect=AssertionError(
                'Unexpected production worker'
            ))),
        ):
            context = patch.object(app, name, value)
            context.start()
            self.addCleanup(context.stop)

        previous_quit = self.qt.quitOnLastWindowClosed()
        self.qt.setQuitOnLastWindowClosed(False)
        self.addCleanup(
            self.qt.setQuitOnLastWindowClosed, previous_quit
        )

        self.monitor = QTimer()
        # Bound the nested modal event loop if a regression prevents
        # the expected dialog interaction.
        self.watchdog = QTimer()
        self.watchdog.setSingleShot(True)
        self.watchdog.timeout.connect(self.timeout)
        self.addCleanup(self.dispose)

    def until(self, predicate):
        import time
        deadline = time.monotonic() + 5
        while not predicate():
            self.qt.processEvents()
            if time.monotonic() >= deadline:
                self.fail('Qt integration timeout')
            time.sleep(0.005)

    def timeout(self):
        self.errors.append('Dialog watchdog timeout')
        dialog = self.qt.activeModalWidget()
        if isinstance(dialog, app.QDialog):
            dialog.reject()

    # Stop timers and release any remaining worker before cleanup.
    def dispose(self):
        self.monitor.stop()
        self.watchdog.stop()
        self.w._closing = True
        self.w._credentials_edit_pending = False
        self.w._refresh_pending = False

        worker = self.w.fetcher
        if worker is not None:
            worker.requestInterruption()
            self.assertTrue(worker.wait(5000))

        self.qt.processEvents()
        self.w.deleteLater()
        self.qt.processEvents()

    def start_worker(self):
        from PySide6.QtCore import Qt
        worker = self.worker_type()
        self.workers.append(worker)
        self.w.fetcher = worker
        self.w.fetching = True
        worker.finished.connect(
            self.w.fetch_finished,
            Qt.ConnectionType.QueuedConnection,
        )
        worker.start()
        self.until(worker.entered.is_set)
        return worker

    def interact(self, action):
        dialog = self.qt.activeModalWidget()

        if not isinstance(dialog, app.QDialog):
            return

        self.monitor.stop()

        try:
            self.dialog_count += 1
            self.events.append('dialog')
            self.assertIsNone(self.w.fetcher)
            self.assertFalse(self.w.fetching)
            self.assertTrue(self.w._credentials_edit_active)
            self.assertFalse(self.w._credentials_edit_pending)

            for worker in self.workers:
                self.assertTrue(worker.exited.is_set())

            fields = dialog.findChildren(app.QLineEdit)
            self.assertEqual(len(fields), 2)
            email_input, password_input = fields
            buttons = dialog.findChild(app.QDialogButtonBox)

            if action == 'timer':
                self.w.refresh()
                self.w.refresh(explicit=True)
                self.w.check_session_before_refresh.assert_not_called()
                self.assertIsNone(self.w.fetcher)
                self.refresh_calls.clear()

            if action == 'generation':
                self.w._fetch_generation += 1

            if action == 'shutdown':
                self.w._closing = True

            if action in ('save', 'generation', 'shutdown'):
                email_input.setText('updated@example.invalid')
                password_input.setText('synthetic-password')
                buttons.button(app.QDialogButtonBox.Save).click()
            else:
                buttons.button(app.QDialogButtonBox.Cancel).click()

        except Exception:
            import traceback
            self.errors.append(traceback.format_exc())
            dialog.reject()

    def exercise(self, action='cancel', *, active=False, duplicate=False):
        self.monitor.timeout.connect(lambda: self.interact(action))
        self.monitor.start(10)
        self.watchdog.start(4000)

        try:
            if active:
                worker = self.start_worker()
                self.w.edit_credentials()
                self.assertTrue(self.w._credentials_edit_pending)
                self.assertIs(self.w.fetcher, worker)
                self.assertEqual(self.dialog_count, 0)
                self.assertTrue(worker.isInterruptionRequested())

                if duplicate:
                    self.w.edit_credentials()
                    self.w.edit_credentials()

                self.until(
                    lambda: self.w.fetcher is None
                    and not self.w._credentials_edit_active
                    and self.dialog_count == 1
                )
            else:
                self.w.edit_credentials()

            self.qt.processEvents()

        finally:
            self.monitor.stop()
            self.watchdog.stop()

        self.assertFalse(self.errors, '\\n'.join(self.errors))
        self.assertEqual(self.dialog_count, 1)
        self.assertFalse(self.w._credentials_edit_active)
        self.assertFalse(self.w._credentials_edit_pending)
        self.assertIsNone(self.w.fetcher)

        if active:
            self.assertEqual(
                self.events, ['worker-exited', 'dialog']
            )

        if action == 'save':
            self.save.assert_called_once_with(
                'updated@example.invalid', 'synthetic-password'
            )
            self.w.begin_session_reset.assert_called_once_with()
            self.w.finish_session_reset.assert_called_once_with('present')
            self.w._restart_refresh_timer.assert_called_once_with()
            self.assertEqual(self.refresh_calls, [True])
        else:
            self.save.assert_not_called()
            self.w.begin_session_reset.assert_not_called()
            self.w.finish_session_reset.assert_not_called()
            self.w._restart_refresh_timer.assert_not_called()

    def test_idle_cancel(self):
        self.exercise()
        self.assertEqual(self.refresh_calls, [])

    def test_idle_save(self):
        self.exercise('save')

    def test_real_worker_release_before_dialog(self):
        self.exercise(active=True)
        self.assertEqual(self.refresh_calls, [])

    def test_duplicate_requests_open_one_dialog(self):
        self.exercise(active=True, duplicate=True)
        self.assertEqual(self.refresh_calls, [])

    def test_modal_timer_refresh_guard(self):
        self.exercise('timer')
        self.assertEqual(self.refresh_calls, [])

    def test_active_worker_save(self):
        self.exercise('save', active=True)

    def test_auth_hold_cancel(self):
        hold = object()
        self.w._auth_protection_hold = hold
        self.w._refresh_pending = True
        self.exercise(active=True)
        self.assertIs(self.w._auth_protection_hold, hold)
        self.assertEqual(self.refresh_calls, [])

    def test_generation_change_prevents_save(self):
        self.exercise('generation')
        self.assertEqual(self.refresh_calls, [])

    def test_deferred_refresh_after_cancel(self):
        self.w._refresh_pending = True
        self.exercise(active=True)
        self.assertEqual(self.refresh_calls, [False])
        self.assertFalse(self.w._refresh_pending)

    def test_shutdown_during_dialog_prevents_save(self):
        self.exercise('shutdown')
        self.assertEqual(self.refresh_calls, [])



class CredentialValidationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from PySide6.QtWidgets import QApplication
        cls.qt = QApplication.instance() or QApplication([])

    # Use the production dialog with synthetic credentials and
    # mocked storage and session-reset operations.
    def setUp(self):
        from PySide6.QtCore import QTimer
        from PySide6.QtWidgets import QWidget

        self.warning = Mock()
        self.save = Mock()
        self.errors = []
        self.completed = []

        class Harness(QWidget):
            edit_credentials = app.Widget.edit_credentials
            _edit_credentials_dialog = app.Widget._edit_credentials_dialog

        self.w = Harness()
        self.w.demo = False
        self.w._closing = False
        self.w._fetch_generation = 7
        self.w._credentials_edit_pending = False
        self.w._credentials_edit_active = False
        self.w.fetcher = None
        self.w.begin_session_reset = Mock()
        self.w.finish_session_reset = Mock()
        self.w._restart_refresh_timer = Mock()
        self.w.refresh = Mock()

        for name, value in (
            ('get_credentials', Mock(return_value=(
                'original@example.invalid', 'synthetic'
            ))),
            ('save_credentials', self.save),
            ('show_warning', self.warning),
            ('show_information', Mock()),
            ('show_critical', Mock()),
            ('diagnostic', Mock()),
        ):
            context = patch.object(app, name, value)
            context.start()
            self.addCleanup(context.stop)

        previous_quit = self.qt.quitOnLastWindowClosed()
        self.qt.setQuitOnLastWindowClosed(False)
        self.addCleanup(
            self.qt.setQuitOnLastWindowClosed, previous_quit
        )

        self.monitor = QTimer()
        # Prevent an unexpected modal state from hanging the test suite.
        self.watchdog = QTimer()
        self.watchdog.setSingleShot(True)
        self.watchdog.timeout.connect(self.timeout)
        self.addCleanup(self.dispose)

    def timeout(self):
        self.errors.append('Dialog watchdog timeout')
        dialog = self.qt.activeModalWidget()
        if isinstance(dialog, app.QDialog):
            dialog.reject()

    def dispose(self):
        self.monitor.stop()
        self.watchdog.stop()
        self.w.deleteLater()
        self.qt.processEvents()

    def interact(self, email, password, action):
        dialog = self.qt.activeModalWidget()

        if not isinstance(dialog, app.QDialog):
            return

        self.monitor.stop()

        try:
            fields = dialog.findChildren(app.QLineEdit)
            self.assertEqual(len(fields), 2)
            email_input, password_input = fields

            buttons = dialog.findChild(app.QDialogButtonBox)
            save_button = buttons.button(app.QDialogButtonBox.Save)
            cancel_button = buttons.button(app.QDialogButtonBox.Cancel)

            self.assertTrue(self.w._credentials_edit_active)

            email_input.setText(email)
            password_input.setText(password)
            # Exercise the actual Save signal rather than accepting the
            # dialog programmatically, which would bypass input validation.
            save_button.click()

            # Invalid input must retain the original dialog and its fields
            # without initiating storage, reset or refresh operations.
            self.warning.assert_called_once()
            self.assertIs(self.warning.call_args.args[0], dialog)
            self.assertTrue(dialog.isVisible())
            self.assertIs(self.qt.activeModalWidget(), dialog)
            self.assertEqual(email_input.text(), email)
            self.assertEqual(password_input.text(), password)
            self.assertTrue(self.w._credentials_edit_active)

            self.save.assert_not_called()
            self.w.begin_session_reset.assert_not_called()
            self.w.finish_session_reset.assert_not_called()
            self.w._restart_refresh_timer.assert_not_called()
            self.w.refresh.assert_not_called()

            if action == 'generation':
                self.w._fetch_generation += 1

            if action == 'closing':
                self.w._closing = True

            if action in ('save', 'generation', 'closing'):
                email_input.setText('updated@example.invalid')
                password_input.setText('synthetic-password')
                save_button.click()
            else:
                cancel_button.click()

            self.completed.append(True)

        except Exception:
            import traceback
            self.errors.append(traceback.format_exc())
            dialog.reject()

    def exercise(self, email, password, action='cancel'):
        self.monitor.timeout.connect(
            lambda: self.interact(email, password, action)
        )
        self.monitor.start(10)
        self.watchdog.start(3000)

        try:
            result = self.w.edit_credentials()
        finally:
            self.monitor.stop()
            self.watchdog.stop()

        self.assertFalse(self.errors, chr(10).join(self.errors))
        self.assertEqual(self.completed, [True])
        self.assertFalse(self.w._credentials_edit_active)
        self.assertFalse(self.w._credentials_edit_pending)

        if action == 'save':
            self.assertTrue(result)
            self.save.assert_called_once_with(
                'updated@example.invalid',
                'synthetic-password',
            )
            self.w.begin_session_reset.assert_called_once_with()
            self.w.finish_session_reset.assert_called_once_with('present')
            self.w._restart_refresh_timer.assert_called_once_with()
            self.w.refresh.assert_called_once_with(explicit=True)
        else:
            self.assertFalse(result)
            self.save.assert_not_called()
            self.w.begin_session_reset.assert_not_called()
            self.w.finish_session_reset.assert_not_called()
            self.w._restart_refresh_timer.assert_not_called()
            self.w.refresh.assert_not_called()

    def test_empty_fields(self):
        self.exercise('', '')

    def test_missing_email(self):
        self.exercise('', 'synthetic-password')

    def test_missing_password(self):
        self.exercise('updated@example.invalid', '')

    def test_whitespace_email(self):
        self.exercise('   ', 'synthetic-password')

    def test_corrected_input_saved(self):
        self.exercise('', '', action='save')

    def test_generation_change_rejects_save(self):
        self.exercise('', '', action='generation')

    def test_shutdown_rejects_save(self):
        self.exercise('', '', action='closing')
