"""Regression tests for the native Linux uninstall dialog icon."""

import hashlib
import sys
import unittest
from pathlib import Path
from unittest.mock import patch


@unittest.skipUnless(
    sys.platform == "linux",
    "Native Linux uninstall dialog",
)
class UninstallIconTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        from PySide6.QtWidgets import QApplication

        # Retain the application throughout the real Qt dialog tests.
        cls.qt = QApplication.instance() or QApplication([])

    @staticmethod
    def image_digest(icon, width, height):
        pixmap = icon.pixmap(width, height)

        if pixmap.isNull():
            raise AssertionError("Icon pixmap is null")

        if (pixmap.width(), pixmap.height()) != (width, height):
            raise AssertionError("Unexpected icon dimensions")

        image = pixmap.toImage()

        return hashlib.sha256(
            bytes(image.constBits())
        ).hexdigest()

    def assert_dialog_icon(self, language):
        from PySide6.QtCore import QTimer
        from PySide6.QtGui import QIcon
        from PySide6.QtWidgets import QMessageBox

        import uninstall_linux as frontend

        messages = frontend.MESSAGES[language]

        icon_path = Path(frontend.__file__).resolve().with_name(
            "DatamanieWidget.ico"
        )

        reference = QIcon(str(icon_path))

        self.assertFalse(reference.isNull())

        expected_sizes = {
            (16, 16),
            (24, 24),
            (32, 32),
            (48, 48),
            (64, 64),
            (128, 128),
            (256, 256),
        }

        self.assertEqual(
            {
                (size.width(), size.height())
                for size in reference.availableSizes()
            },
            expected_sizes,
        )

        expected_images = {
            size: self.image_digest(reference, *size)
            for size in expected_sizes
        }

        errors = []
        completed = []

        def inspect_dialog():
            try:
                dialog = self.qt.activeModalWidget()

                self.assertIsInstance(dialog, QMessageBox)
                self.assertTrue(dialog.isVisible())
                self.assertEqual(
                    dialog.windowTitle(),
                    messages["title"],
                )

                # Compare decoded image data rather than relying
                # solely on a non-null QIcon or its source filename.
                icon = dialog.windowIcon()

                self.assertFalse(icon.isNull())

                self.assertEqual(
                    {
                        (size.width(), size.height())
                        for size in icon.availableSizes()
                    },
                    expected_sizes,
                )

                for size in sorted(expected_sizes):
                    self.assertEqual(
                        self.image_digest(icon, *size),
                        expected_images[size],
                        size,
                    )

                buttons = dialog.buttons()

                self.assertEqual(len(buttons), 3)

                cancel = [
                    button for button in buttons
                    if button.text() == messages["cancel"]
                ]

                self.assertEqual(len(cancel), 1)
                cancel = cancel[0]

                # Icon initialization must not alter safe defaults
                # or the existing cancellation semantics.
                self.assertEqual(dialog.defaultButton(), cancel)
                self.assertEqual(dialog.escapeButton(), cancel)

                completed.append(True)
                cancel.click()

            except BaseException as exc:
                errors.append(exc)

                dialog = self.qt.activeModalWidget()

                if dialog is not None:
                    dialog.reject()

        def watchdog():
            errors.append(
                RuntimeError("Uninstall dialog test timeout")
            )

            dialog = self.qt.activeModalWidget()

            if dialog is not None:
                dialog.reject()

        # Bound the nested Qt event loop and stop the timer before
        # returning to the surrounding regression suite.
        timer = QTimer()
        timer.setSingleShot(True)
        timer.timeout.connect(watchdog)

        with patch.object(
            frontend,
            "launch_removal",
            side_effect=AssertionError(
                "Unexpected package removal"
            ),
        ) as launch:
            timer.start(3000)

            try:
                QTimer.singleShot(0, inspect_dialog)

                result = frontend.choose_preferences(messages)
            finally:
                timer.stop()

            launch.assert_not_called()

        if errors:
            raise errors[0]

        self.assertEqual(completed, [True])
        self.assertIsNone(result)

    def assert_warning_icon(self, language, scenario):
        """Exercise actual warning dialogs without destructive operations."""
        from unittest.mock import Mock
        from PySide6.QtCore import QTimer
        from PySide6.QtGui import QIcon
        from PySide6.QtWidgets import QMessageBox

        import uninstall_linux as frontend

        messages = frontend.MESSAGES[language]
        reference = QIcon(str(
            Path(frontend.__file__).resolve().with_name(
                "DatamanieWidget.ico"
            )
        ))
        self.assertFalse(reference.isNull())

        sizes = {
            (16, 16), (24, 24), (32, 32),
            (48, 48), (64, 64), (128, 128),
            (256, 256),
        }

        expected_images = {
            size: self.image_digest(reference, *size)
            for size in sizes
        }

        global_icon = self.qt.windowIcon().cacheKey()
        errors = []
        completed = []
        cleanup = Mock(return_value=0)
        choice = True
        available = True
        expected_result = 1
        launch_error = None

        if scenario == "unavailable":
            available = False
            expected_text = messages["unavailable"]
        elif scenario == "busy":
            cleanup.return_value = 2
            expected_result = 2
            expected_text = messages["busy"]
        elif scenario == "cleanup_failed":
            cleanup.return_value = 1
            expected_text = messages["cleanup_failed"]
        elif scenario in ("launch_remove", "launch_purge"):
            choice = scenario == "launch_remove"
            launch_error = OSError("Synthetic launch failure")
            expected_text = (
                messages["launch_failed"]
                + "\n\n"
                + " ".join(frontend.removal_command(choice))
            )
        else:
            raise AssertionError("Unknown warning scenario")

        def inspect_dialog():
            dialog = self.qt.activeModalWidget()
            try:
                self.assertIsInstance(dialog, QMessageBox)
                self.assertTrue(dialog.isVisible())
                self.assertEqual(
                    dialog.icon(), QMessageBox.Icon.Warning
                )
                self.assertEqual(
                    dialog.windowTitle(), messages["title"]
                )
                self.assertEqual(dialog.text(), expected_text)
                self.assertEqual(
                    dialog.standardButtons(),
                    QMessageBox.StandardButton.Ok,
                )

                icon = dialog.windowIcon()
                self.assertFalse(icon.isNull())
                self.assertEqual(
                    {
                        (size.width(), size.height())
                        for size in icon.availableSizes()
                    },
                    sizes,
                )

                for size in sorted(sizes):
                    self.assertEqual(
                        self.image_digest(icon, *size),
                        expected_images[size],
                        size,
                    )

                self.assertEqual(
                    self.qt.windowIcon().cacheKey(),
                    global_icon,
                )

                completed.append(True)
                dialog.button(
                    QMessageBox.StandardButton.Ok
                ).click()

            except BaseException as exc:
                errors.append(exc)
                if dialog is not None:
                    dialog.reject()

        def watchdog():
            errors.append(RuntimeError("Warning dialog timeout"))
            dialog = self.qt.activeModalWidget()
            if dialog is not None:
                dialog.reject()

        timer = QTimer()
        timer.setSingleShot(True)
        timer.timeout.connect(watchdog)

        with (
            patch.object(
                frontend, "environment_supported",
                return_value=available,
            ),
            patch.object(
                frontend, "choose_preferences",
                return_value=choice,
            ) as choose,
            patch.object(
                frontend, "launch_removal",
                side_effect=launch_error,
            ) as launch,
        ):
            timer.start(3000)
            try:
                QTimer.singleShot(0, inspect_dialog)
                result = frontend.run_uninstall(
                    cleanup, language
                )
            finally:
                timer.stop()

            if errors:
                raise errors[0]

            self.assertEqual(completed, [True])
            self.assertEqual(result, expected_result)

            if not available:
                choose.assert_not_called()
                cleanup.assert_not_called()
            else:
                cleanup.assert_called_once_with(
                    keep_preferences=choice
                )

            if launch_error is None:
                launch.assert_not_called()
            else:
                launch.assert_called_once_with(choice)

        self.assertEqual(
            self.qt.windowIcon().cacheKey(), global_icon
        )

    def test_czech_warning_icons(self):
        for scenario in (
            "unavailable", "busy", "cleanup_failed",
            "launch_remove", "launch_purge",
        ):
            with self.subTest(scenario=scenario):
                self.assert_warning_icon("cs", scenario)

    def test_english_warning_icons(self):
        for scenario in (
            "unavailable", "busy", "cleanup_failed",
            "launch_remove", "launch_purge",
        ):
            with self.subTest(scenario=scenario):
                self.assert_warning_icon("en", scenario)

    def test_czech_dialog_icon(self):
        self.assert_dialog_icon("cs")

    def test_english_dialog_icon(self):
        self.assert_dialog_icon("en")


if __name__ == "__main__":
    unittest.main()
