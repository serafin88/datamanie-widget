"""Regression tests for the native Linux uninstall frontend."""

import os
import subprocess
import sys
import unittest
from unittest.mock import Mock, patch

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication, QMessageBox

import uninstall_linux as module


# Retain a QApplication for the module's Qt tests.
# Dialog tests exercise real widgets; orchestration tests
# replace user actions with mocks.
def setUpModule():
    global qt
    if sys.platform == "linux":
        qt = QApplication.instance() or QApplication([])


@unittest.skipUnless(sys.platform == "linux", "Native Linux frontend")
class FrontendTests(unittest.TestCase):

    # Mock destructive workflow boundaries and collect calls
    # from separate mocks into a single ordered trace.
    # No real account cleanup or package removal is performed.
    def setUp(self):
        if os.getuid() == 0 or os.geteuid() != os.getuid():
            self.skipTest("Unprivileged Linux session required")

        self.cleanup = Mock(return_value=0)
        self.events = Mock()

        for name, value in (
            ("environment_supported", True),
            ("choose_preferences", None),
            ("launch_removal", None),
        ):
            context = patch.object(
                module, name, return_value=value
            )
            mocked = context.start()
            self.addCleanup(context.stop)
            setattr(self, name, mocked)

        context = patch.object(module, "show_uninstall_warning")
        self.warning = context.start()
        self.addCleanup(context.stop)

        self.events.attach_mock(
            self.environment_supported, "environment"
        )
        self.events.attach_mock(
            self.choose_preferences, "choose"
        )
        self.events.attach_mock(self.cleanup, "cleanup")
        self.events.attach_mock(self.launch_removal, "launch")

    # Exercise frontend orchestration using the mocked cleanup
    # callback and the selected dialog language.
    def execute(self, language="cs"):
        return module.run_uninstall(self.cleanup, language)

    # Cancellation at the application dialog must be side-effect
    # free, unlike cancellation after completed user-data cleanup.
    def test_cancel(self):
        self.assertEqual(self.execute(), 0)
        self.cleanup.assert_not_called()
        self.launch_removal.assert_not_called()
        self.warning.assert_not_called()

    def test_keep_preferences(self):
        self.choose_preferences.return_value = True
        self.assertEqual(self.execute(), 0)
        self.cleanup.assert_called_once_with(
            keep_preferences=True
        )
        self.launch_removal.assert_called_once_with(True)

    def test_remove_everything(self):
        self.choose_preferences.return_value = False
        self.assertEqual(self.execute(), 0)
        self.cleanup.assert_called_once_with(
            keep_preferences=False
        )
        self.launch_removal.assert_called_once_with(False)

    # Environment validation and explicit consent precede cleanup.
    # Successful cleanup must precede terminal launch.
    def test_operation_order(self):
        self.choose_preferences.return_value = True
        self.assertEqual(self.execute(), 0)
        self.assertEqual(
            [entry[0] for entry in self.events.mock_calls],
            ["environment", "choose", "cleanup", "launch"],
        )

    def test_unavailable_environment(self):
        self.environment_supported.return_value = False
        self.assertEqual(self.execute(), 1)
        self.choose_preferences.assert_not_called()
        self.cleanup.assert_not_called()
        self.launch_removal.assert_not_called()
        self.warning.assert_called_once_with(
            None,
            module.MESSAGES["cs"]["title"],
            module.MESSAGES["cs"]["unavailable"],
        )

    # Propagate a busy cleanup result without invoking APT.
    def test_busy_widget(self):
        self.choose_preferences.return_value = True
        self.cleanup.return_value = 2
        self.assertEqual(self.execute(), 2)
        self.launch_removal.assert_not_called()
        self.warning.assert_called_once_with(
            None,
            module.MESSAGES["cs"]["title"],
            module.MESSAGES["cs"]["busy"],
        )

    def test_cleanup_failure(self):
        self.choose_preferences.return_value = False
        self.cleanup.return_value = 1
        self.assertEqual(self.execute(), 1)
        self.launch_removal.assert_not_called()
        self.warning.assert_called_once_with(
            None,
            module.MESSAGES["cs"]["title"],
            module.MESSAGES["cs"]["cleanup_failed"],
        )

    # Terminal launch failure occurs after successful cleanup.
    # The recovery message must contain the selected command
    # and actual paragraph separators.
    def check_terminal_failure(self, keep):
        self.choose_preferences.return_value = keep
        self.launch_removal.side_effect = OSError(
            "Synthetic terminal failure"
        )
        self.assertEqual(self.execute(), 1)
        message = self.warning.call_args.args[2]
        self.assertIn(
            " ".join(module.removal_command(keep)),
            message,
        )
        self.assertIn("\n\n", message)
        self.assertNotIn(r"\n", message)

    def test_terminal_failure_remove(self):
        self.check_terminal_failure(True)

    def test_terminal_failure_purge(self):
        self.check_terminal_failure(False)

    def test_english_dialog(self):
        self.assertEqual(self.execute("en"), 0)
        self.choose_preferences.assert_called_once_with(
            module.MESSAGES["en"]
        )

    def test_unknown_language(self):
        self.assertEqual(self.execute("unknown"), 0)
        self.choose_preferences.assert_called_once_with(
            module.MESSAGES["cs"]
        )

    def test_unsupported_platform(self):
        with patch.object(module.sys, "platform", "win32"):
            self.assertEqual(self.execute(), 1)
        self.environment_supported.assert_not_called()
        self.cleanup.assert_not_called()
        self.launch_removal.assert_not_called()

    def test_root_rejected(self):
        with patch.object(module.os, "getuid", return_value=0):
            self.assertEqual(self.execute(), 1)
        self.environment_supported.assert_not_called()
        self.cleanup.assert_not_called()
        self.launch_removal.assert_not_called()

    def test_effective_uid_mismatch(self):
        with patch.object(
            module.os, "geteuid",
            return_value=os.getuid() + 1,
        ):
            self.assertEqual(self.execute(), 1)
        self.environment_supported.assert_not_called()
        self.cleanup.assert_not_called()
        self.launch_removal.assert_not_called()


@unittest.skipUnless(sys.platform == "linux", "Native Linux frontend")
class CommandTests(unittest.TestCase):

    # Assert the complete fixed command, including absolute paths,
    # package identity and disabled automatic dependency removal.
    def test_remove_arguments(self):
        self.assertEqual(
            module.removal_command(True),
            [
                "/usr/bin/sudo",
                "/usr/bin/apt-get",
                "--no-auto-remove",
                "remove",
                "datamanie-widget",
            ],
        )

    def test_purge_arguments(self):
        self.assertEqual(
            module.removal_command(False),
            [
                "/usr/bin/sudo",
                "/usr/bin/apt-get",
                "--no-auto-remove",
                "purge",
                "datamanie-widget",
            ],
        )

    # Verify the exact subprocess argument vector without spawning
    # a real terminal, sudo or APT process.
    def check_terminal(self, keep):
        with patch.object(module.subprocess, "Popen") as popen:
            module.launch_removal(keep)
            popen.assert_called_once_with(
                [
                    "/usr/bin/x-terminal-emulator",
                    "-e",
                    *module.removal_command(keep),
                ],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                start_new_session=True,
            )

    def test_terminal_remove(self):
        self.check_terminal(True)

    def test_terminal_purge(self):
        self.check_terminal(False)

    def test_development_environment_rejected(self):
        self.assertFalse(module.environment_supported())

    # Check message-key parity and paragraph formatting.
    # This does not establish visual layout or translation quality.
    def test_localization_parity(self):
        self.assertEqual(
            set(module.MESSAGES["cs"]),
            set(module.MESSAGES["en"]),
        )
        for messages in module.MESSAGES.values():
            self.assertTrue(all(messages.values()))
            self.assertIn("\n\n", messages["details"])
            self.assertNotIn(r"\n", messages["details"])
            self.assertEqual(
                messages["details"].count("\n\n"), 1
            )


@unittest.skipUnless(sys.platform == "linux", "Native Linux frontend")
class DialogTests(unittest.TestCase):

    # Exercise the real modal QMessageBox through Qt callbacks.
    # Verify localized content, available choices and safe defaults.
    def check_dialog(self, language, key, expected):
        messages = module.MESSAGES[language]
        observations = {}

        def interact():
            dialog = QApplication.activeModalWidget()

            if not isinstance(dialog, QMessageBox):
                observations["error"] = "Dialog unavailable"
                if dialog is not None:
                    dialog.reject()
                return

            try:
                observations["title"] = dialog.windowTitle()
                observations["question"] = dialog.text()
                observations["details"] = dialog.informativeText()
                observations["default"] = (
                    dialog.defaultButton().text()
                )
                observations["escape"] = (
                    dialog.escapeButton().text()
                )
                observations["buttons"] = {
                    button.text() for button in dialog.buttons()
                }

                for button in dialog.buttons():
                    if button.text() == messages[key]:
                        button.click()
                        return

                observations["error"] = "Button unavailable"
            except Exception as exc:
                observations["error"] = repr(exc)

            dialog.reject()

        watchdog = QTimer()
        watchdog.setSingleShot(True)

        # Reject the dialog and record failure if the watchdog expires.
        def abort():
            observations["error"] = "Dialog test timeout"
            dialog = QApplication.activeModalWidget()
            if dialog is not None:
                dialog.reject()

        watchdog.timeout.connect(abort)
        watchdog.start(3000)

        QTimer.singleShot(0, interact)

        try:
            result = module.choose_preferences(messages)
        finally:
            watchdog.stop()

        self.assertNotIn("error", observations)
        self.assertIs(result, expected)
        self.assertEqual(
            observations["title"], messages["title"]
        )
        self.assertEqual(
            observations["question"], messages["question"]
        )
        self.assertEqual(
            observations["details"], messages["details"]
        )
        self.assertEqual(
            observations["default"], messages["cancel"]
        )
        self.assertEqual(
            observations["escape"], messages["cancel"]
        )
        self.assertEqual(
            observations["buttons"],
            {
                messages["keep"],
                messages["remove"],
                messages["cancel"],
            },
        )

    def test_czech_keep(self):
        self.check_dialog("cs", "keep", True)

    def test_czech_remove(self):
        self.check_dialog("cs", "remove", False)

    def test_czech_cancel(self):
        self.check_dialog("cs", "cancel", None)

    def test_english_keep(self):
        self.check_dialog("en", "keep", True)

    def test_english_remove(self):
        self.check_dialog("en", "remove", False)

    def test_english_cancel(self):
        self.check_dialog("en", "cancel", None)


if __name__ == "__main__":
    unittest.main()
