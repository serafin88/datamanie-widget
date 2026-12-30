"""Portable regression tests for Windows foreground tracking."""

import unittest
from unittest.mock import Mock, patch

import tray_windows as tray


class ForegroundTrackerTests(unittest.TestCase):
    def setUp(self):
        # Exercise logical foreground transitions with synthetic HWNDs.
        # Native callback delivery and shell behavior require Windows tests.
        self.backend = Mock()
        self.backend.callback_type.side_effect = lambda callback: callback
        self.backend.install.return_value = 100
        self.backend.remove.return_value = True
        self.backend.foreground.return_value = 10

        categories = {
            10: "widget",
            20: "shell",
            30: "other",
            0: "unknown",
        }

        self.backend.classify.side_effect = (
            lambda hwnd, widget: categories.get(hwnd, "unknown")
        )

        self.tracker = tray.ForegroundTracker(self.backend, 10)
        self.tracker.start()
        self.addCleanup(self.tracker.close)

    def transition(self, hwnd):
        self.backend.foreground.return_value = hwnd
        self.tracker._on_foreground(
            100, tray.EVENT_SYSTEM_FOREGROUND, hwnd, 0, 0, 1, 0
        )

    def test_initial_active_widget(self):
        self.assertIs(self.tracker.is_active(), True)

    def test_shell_preserves_active_widget(self):
        self.transition(20)
        self.assertIs(self.tracker.is_active(), True)

    def test_other_application_clears_state(self):
        self.transition(30)
        self.assertIs(self.tracker.is_active(), False)

    def test_shell_does_not_restore_stale_activity(self):
        self.transition(20)
        self.transition(30)
        self.transition(20)
        self.assertIs(self.tracker.is_active(), False)

    def test_widget_reactivation(self):
        self.transition(30)
        self.transition(10)
        self.transition(20)
        self.assertIs(self.tracker.is_active(), True)

    def test_unknown_window_clears_state(self):
        self.transition(0)
        self.assertIs(self.tracker.is_active(), False)

    def test_reset_clears_shell_activity(self):
        self.transition(20)
        self.tracker.reset()
        self.assertIs(self.tracker.is_active(), False)

    def test_current_foreground_is_rechecked(self):
        self.backend.foreground.return_value = 30
        self.assertIs(self.tracker.is_active(), False)

    def test_callback_failure_disables_tracking(self):
        self.backend.classify.side_effect = OSError("Synthetic failure")
        self.transition(20)
        self.assertIsNone(self.tracker.is_active())

    def test_foreground_failure_disables_tracking(self):
        self.backend.foreground.side_effect = OSError("Synthetic failure")
        self.assertIsNone(self.tracker.is_active())

    def test_repeated_cleanup(self):
        self.assertTrue(self.tracker.close())
        self.assertTrue(self.tracker.close())
        self.backend.remove.assert_called_once_with(100)
        self.assertIsNone(self.tracker.is_active())

    def test_failed_cleanup_retains_callback(self):
        self.backend.remove.return_value = False
        try:
            self.assertFalse(self.tracker.close())
            self.assertIn(self.tracker, tray._retained_hooks)
            self.assertIsNone(self.tracker.is_active())
        finally:
            self.backend.remove.return_value = True
            self.assertTrue(self.tracker.close())

        self.assertNotIn(self.tracker, tray._retained_hooks)

    def test_wrong_thread_activity_unavailable(self):
        with patch.object(tray.threading, "get_ident", return_value=-1):
            self.assertIsNone(self.tracker.is_active())


class ShellClassificationTests(unittest.TestCase):
    def setUp(self):
        self.backend = object.__new__(tray.WindowsBackend)
        self.backend.is_window = Mock(return_value=True)
        self.backend.class_name = Mock(return_value="Shell_TrayWnd")
        self.backend.find_window = Mock(return_value=100)
        self.backend.process_id = Mock(return_value=200)

    def test_valid_widget(self):
        self.assertEqual(self.backend.classify(10, 10), "widget")

    def test_null_window(self):
        self.assertEqual(self.backend.classify(0, 10), "unknown")

    def test_invalid_window(self):
        self.backend.is_window.return_value = False
        self.assertEqual(self.backend.classify(20, 10), "unknown")

    def test_verified_shell_owner(self):
        self.assertEqual(self.backend.classify(20, 10), "shell")

    def test_unrelated_window(self):
        self.backend.class_name.return_value = "OtherWindow"
        self.assertEqual(self.backend.classify(20, 10), "other")

    def test_spoofed_window_class(self):
        self.backend.process_id.side_effect = [200, 201]
        self.assertEqual(self.backend.classify(20, 10), "other")

    def test_missing_shell_owner(self):
        self.backend.find_window.return_value = 0
        self.assertEqual(self.backend.classify(20, 10), "unknown")

    def test_missing_process_identity(self):
        self.backend.process_id.return_value = None
        self.assertEqual(self.backend.classify(20, 10), "unknown")

    def test_non_windows_does_not_load_native_api(self):
        with patch.object(tray.sys, "platform", "linux"):
            with patch.object(tray, "WindowsBackend") as backend:
                self.assertIsNone(tray.create_tracker(10))
                backend.assert_not_called()


if __name__ == "__main__":
    unittest.main()
