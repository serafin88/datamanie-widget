import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import app
import translations


class WidgetGuiTests(unittest.TestCase):
    'Exercise real Qt widgets with isolated settings and simulated account access.'

    @classmethod
    def setUpClass(cls):
        cls.qt = app.QApplication.instance() or app.QApplication([])

    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.config = self.root / 'settings.json'
        self.cache = self.root / 'last_data.json'
        context = patch.multiple(app, ROOT=self.root, CONFIG=self.config, CACHE=self.cache)
        context.start()
        self.addCleanup(context.stop)
        context = patch.object(translations, '_language', 'cs')
        context.start()
        self.addCleanup(context.stop)
        self.credentials = self.start_patch(app, 'credential_state', return_value='present')
        self.login = self.start_patch(app, 'get_credentials', return_value=('test@example.invalid', 'dummy'))
        self.worker = self.start_patch(app, 'FetchThread', side_effect=AssertionError('Unexpected worker'))
        self.start_patch(app, 'initial_language', return_value='cs')
        self.start_patch(app, 'diagnostic')
        self.warning = self.start_patch(app, 'show_warning')
        self.start_patch(app.QTimer, 'singleShot')
        self.settings = {'dashboard_ref': 'auto', 'phone': '', 'language': 'cs', 'theme': 'light', 'paused': False, 'refresh_minutes': 15}
        app.write_json(self.config, self.settings)
        now = datetime.now(timezone.utc)
        self.data = dict(total_gb=100, remaining_gb=75, credit=200, dashboard_ref='O2PRP.TARIFF.123', updated_at=now.isoformat(), expiry_iso=(now+timedelta(days=15)).isoformat())

    def start_patch(self, obj, name, **kwargs):
        context = patch.object(obj, name, **kwargs)
        result = context.start()
        self.addCleanup(context.stop)
        return result

    def make_widget(self, demo=False):
        widget = app.Widget(demo)
        self.addCleanup(self.dispose, widget)
        return widget

    def dispose(self, widget):
        for name in ('timer', 'age_timer', '_dpi_timer', '_dpi_rebuild_timer'):
            getattr(widget, name).stop()
        widget.close()
        widget.deleteLater()
        self.qt.processEvents()
        self.worker.assert_not_called()

    def check_empty(self, widget):
        self.assertEqual(widget.values, {})
        self.assertEqual(widget.remaining.text(), chr(8212)+ ' GB')
        self.assertEqual(widget.total.text(), '/ '+chr(8212)+' GB')
        self.assertEqual(widget.remaining.toolTip(), str())
        self.assertEqual(widget.total.toolTip(), str())
        self.assertEqual(widget.expiry.text(), 'Obnova: ' + chr(8212))
        self.assertEqual(widget.spent.text(), str())
        self.assertEqual(widget.percent.text(), str())
        self.assertEqual(widget.fill.width(), 0)
        self.assertEqual(widget.footer_info.toolTip(), str())

    def test_valid_cached_data(self):
        app.write_json(self.cache, self.data)
        w = self.make_widget()
        self.assertTrue(w.configured)
        self.assertFalse(w.blocked)
        self.assertTrue(w.timer.isActive())
        self.assertEqual(w.values['remaining_gb'], 75)
        self.assertEqual(w.remaining.text(), app.number(75)+' GB')

    def test_invalid_cache(self):
        app.write_json(self.cache, dict(
            self.data,
            total_gb=0,
            remaining_gb=-1,
            credit=None,
            expiry_iso=None,
        ))
        w = self.make_widget()
        self.check_empty(w)
        self.assertTrue(w.configured)

    def test_partial_cache_preserves_valid_values(self):
        # An invalid total must not discard independent valid values.
        app.write_json(self.cache, dict(self.data, total_gb=0))
        w = self.make_widget()
        self.assertTrue(w.configured)
        self.assertFalse(w.blocked)
        self.assertIsNone(w.values['total_gb'])
        self.assertEqual(w.values['remaining_gb'], 75)
        self.assertEqual(w.values['credit_reported'], 200)
        self.assertEqual(w.values['dashboard_ref'],
                         self.data['dashboard_ref'])
        self.assertEqual(w.values['expiry_iso'],
                         self.data['expiry_iso'])
        self.assertEqual(w.remaining.text(), app.number(75)+' GB')
        self.assertEqual(w.total.text(), '/ '+chr(8212)+' GB')
        self.assertEqual(w.fill.width(), 0)

        # An unknown ratio must never be presented as zero percent.
        self.assertEqual(w.percent.text(),
                         chr(8212) + ' % zb\u00fdv\u00e1')

    def test_cache_reference_mismatch(self):
        app.write_json(self.config, dict(self.settings, dashboard_ref='O2PRP.TARIFF.456'))
        app.write_json(self.cache, self.data)
        w = self.make_widget()
        self.check_empty(w)

    def test_cache_phone_mismatch(self):
        app.write_json(self.config, dict(self.settings, phone='420123456789'))
        app.write_json(self.cache, self.data)
        w = self.make_widget()
        self.check_empty(w)

    def test_unconfigured_widget(self):
        self.credentials.return_value = 'missing'
        self.login.return_value = None
        w = self.make_widget()
        self.assertFalse(w.configured)
        self.assertFalse(w.blocked)
        self.assertFalse(w.timer.isActive())
        self.check_empty(w)

    def check_protection_footer_geometry(self, language, scale):
        """Verify both protection footer paths using real Qt geometry."""
        expected = {
            'cs': 'Autoaktualizace pozastaveny.',
            'en': 'Automatic updates are suspended.',
        }[language]

        app.write_json(
            self.config,
            dict(self.settings, language=language, widget_scale=scale),
        )
        app.write_json(self.cache, self.data)

        with patch.object(app, 'initial_language', return_value=language):
            with patch.object(translations, '_language', language):
                w = self.make_widget()
                try:
                    w.timer.stop()
                    self.assertEqual(w.scale, scale)
                    self.assertTrue(w.configured)
                    self.assertFalse(w.demo)
                    self.assertFalse(w.blocked)
                    self.assertFalse(w.paused)

                    hold = app.ErrorKind.CAPTCHA_REQUIRED.value
                    w._auth_protection_hold = hold

                    w.show()
                    self.qt.processEvents()

                    # Exercise both independent production rendering paths.
                    for method in ('update_values', 'set_error'):
                        with self.subTest(method=method):
                            w.footer_info.setText('')
                            if method == 'update_values':
                                w.update_values()
                            else:
                                w.set_error(hold)

                            w.layout().activate()
                            self.qt.processEvents()

                            label = w.footer_info
                            self.assertEqual(label.text(), expected)
                            self.assertTrue(label.isVisible())

                            metrics = label.fontMetrics()
                            required = max(
                                metrics.horizontalAdvance(expected),
                                metrics.boundingRect(expected).width(),
                            )
                            available = (
                                label.contentsRect().width()
                                - 2 * label.margin()
                            )

                            print(
                                f'{language} {scale}% {method}: '
                                f'{required}px / {available}px',
                                flush=True,
                            )

                            self.assertLessEqual(required, available)
                            self.assertTrue(label.toolTip())

                            tooltip = self.tooltip_text(w.status.toolTip())
                            full = {
                                'cs': 'Automatické aktualizace jsou pozastaveny.',
                                'en': 'Automatic updates are suspended.',
                            }[language]
                            self.assertIn(full, tooltip)
                            self.assertEqual(w._auth_protection_hold, hold)
                            self.assertFalse(w.timer.isActive())

                finally:
                    w.hide()
                    w.timer.stop()

    def test_protection_footer_cs_all_scales(self):
        for scale in range(50, 201, 25):
            with self.subTest(scale=scale):
                self.check_protection_footer_geometry('cs', scale)

    def test_protection_footer_en_all_scales(self):
        for scale in range(50, 201, 25):
            with self.subTest(scale=scale):
                self.check_protection_footer_geometry('en', scale)

    def test_paused_widget(self):
        app.write_json(self.config, dict(self.settings, paused=True))
        app.write_json(self.cache, self.data)
        w = self.make_widget()
        self.assertTrue(w.paused)
        self.assertFalse(w.timer.isActive())
        self.assertEqual(w.values['remaining_gb'], 75)

    def test_persistent_barrier_hides_cache(self):
        app.write_json(self.config, dict(self.settings, session_reset_pending=True, session_block_reason='reset_pending'))
        app.write_json(self.cache, self.data)
        w = self.make_widget()
        self.assertTrue(w.blocked)
        self.assertFalse(w.configured)
        self.assertFalse(w.timer.isActive())
        self.login.assert_not_called()
        self.check_empty(w)

    def test_runtime_barrier_clears_display(self):
        app.write_json(self.cache, self.data)
        w = self.make_widget()
        self.assertTrue(w.values)
        w.activate_session_block('selection_changed', 'ok')
        self.check_empty(w)
        self.assertTrue(w.blocked)
        self.assertFalse(w.timer.isActive())
        self.warning.assert_called_once()

    def test_localized_block_details(self):
        for language in ('cs', 'en'):
            with self.subTest(language=language):
                app.write_json(self.config, dict(self.settings, language=language, session_reset_pending=True, session_block_reason='credentials_partial'))
                w = self.make_widget()
                label, hint = translations.session_block_message('credentials_partial')
                self.assertEqual(w.updated.text(), label)
                self.assertIn(label, self.tooltip_text(w.updated.toolTip()))
                self.assertIn(hint, self.tooltip_text(w.updated.toolTip()))
                self.assertIn(label, self.tooltip_text(w.status.toolTip()))
                self.assertIn(hint, self.tooltip_text(w.status.toolTip()))

    def test_localized_warning(self):
        app.write_json(self.config, dict(self.settings, session_reset_pending=True, session_block_reason='credentials_unavailable'))
        w = self.make_widget()
        w.show_session_block_warning()
        label, hint = w.block_details()
        self.warning.assert_called_once()
        args = self.warning.call_args.args
        self.assertIs(args[0], w)
        self.assertEqual(args[2], label+chr(10)*2+hint)

    def test_demo_isolation(self):
        w = self.make_widget(True)
        self.assertEqual(w.values, dict(remaining_gb=33.3, total_gb=100, credit=333, bonus_credit=33, expiry="3.3.3333", updated_at=None, phone="999 333 333"))
        self.assertFalse(w.timer.isActive())
        self.credentials.assert_not_called()
        self.login.assert_not_called()
        w.show_session_block_warning()
        self.warning.assert_not_called()

    def test_progress_geometry(self):
        app.write_json(self.cache, self.data)
        w = self.make_widget()
        w.progress.resize(200, 8)
        w.update_bar()
        self.assertEqual(w.fill.width(), 150)
        self.assertEqual(w.fill.height(), w.progress.height())

    def test_zero_and_full_allowance(self):
        w = self.make_widget()
        w.progress.resize(200, 8)
        for remaining, width in ((0,0),(100,200)):
            with self.subTest(remaining=remaining):
                w.values = dict(self.data, remaining_gb=remaining)
                w.update_values()
                self.assertEqual(w.fill.width(), width)

    def test_maximum_finite_allowance(self):
        w = self.make_widget()
        w.values = dict(self.data, total_gb=sys.float_info.max, remaining_gb=sys.float_info.max)
        w.update_values()
        self.assertEqual(w.percent.text(), app.display_percent(100)+app.tr(chr(32)+chr(122)+chr(98)+chr(253)+chr(118)+chr(225)))
        self.assertEqual(w.fill.width(), w.progress.width())

    def test_average_tooltip_cleared(self):
        app.write_json(self.cache, self.data)
        w = self.make_widget()
        self.assertTrue(w.footer_info.toolTip())
        w.values = dict(w.values)
        w.values.pop('expiry_iso', None)
        w.update_values()
        self.assertEqual(w.footer_info.toolTip(), str())

    def test_block_tooltip_cleared_after_reset(self):
        app.write_json(self.config, dict(self.settings, session_reset_pending=True, session_block_reason='reset_pending'))
        w = self.make_widget()
        self.assertTrue(w.updated.toolTip())
        w.begin_session_reset()
        self.credentials.return_value = 'missing'
        w.finish_session_reset('missing')
        self.assertFalse(w.blocked)
        self.assertEqual(w.updated.toolTip(), str())
        self.check_empty(w)


    def test_dynamic_total_allowance(self):
        w = self.make_widget()
        for total in (100,150,200):
            with self.subTest(total=total):
                w.values = dict(self.data, total_gb=total, remaining_gb=total-25)
                w.update_values()
                self.assertEqual(w.total.text(), '/ '+app.number(total)+' GB')
                self.assertEqual(w.remaining.text(), app.number(total-25)+' GB')
                self.assertEqual(w.total.toolTip(), str())
                self.assertEqual(w.remaining.toolTip(), str())

    def test_fractional_allowance(self):
        w = self.make_widget()
        w.values = dict(self.data, total_gb=150.5, remaining_gb=125.25)
        w.update_values()
        self.assertEqual(w.total.text(), '/ '+app.number(150.5)+' GB')
        self.assertEqual(w.remaining.text(), app.number(125.25)+' GB')

    def test_allowance_elision(self):
        w = self.make_widget()
        w.values = dict(self.data, total_gb=sys.float_info.max, remaining_gb=sys.float_info.max)
        w.update_values()
        w.show()
        self.qt.processEvents()
        w.layout().activate()
        for label in (w.remaining,w.total):
            self.assertTrue(label.text().endswith(chr(8230)))
            self.assertLessEqual(label.fontMetrics().horizontalAdvance(label.text()), label.contentsRect().width())
        self.assertLessEqual(w.total.geometry().right(), w.width()-w.px(14))
        self.assertLess(w.remaining.geometry().right(), w.total.geometry().left())

    def test_allowance_full_tooltips(self):
        w = self.make_widget()
        w.values = dict(self.data, total_gb=sys.float_info.max, remaining_gb=sys.float_info.max)
        w.update_values()
        full = app.number(sys.float_info.max)+' GB'
        self.assertEqual(self.tooltip_text(w.remaining.toolTip()), full)
        self.assertEqual(self.tooltip_text(w.total.toolTip()), '/ '+full)

    def test_allowance_tooltips_cleared_on_normal_data(self):
        w = self.make_widget()
        w.values = dict(self.data, total_gb=sys.float_info.max, remaining_gb=sys.float_info.max)
        w.update_values()
        self.assertTrue(w.remaining.toolTip())
        self.assertTrue(w.total.toolTip())
        w.values = dict(self.data)
        w.update_values()
        self.assertEqual(w.remaining.toolTip(), str())
        self.assertEqual(w.total.toolTip(), str())

    def test_allowance_tooltips_cleared_on_block(self):
        w = self.make_widget()
        w.values = dict(self.data, total_gb=sys.float_info.max, remaining_gb=sys.float_info.max)
        w.update_values()
        self.assertTrue(w.remaining.toolTip())
        self.assertTrue(w.total.toolTip())
        w.activate_session_block('selection_changed', 'ok')
        self.check_empty(w)

    def test_allowance_scale_rebuild(self):
        w = self.make_widget()
        w.values = dict(self.data, total_gb=sys.float_info.max, remaining_gb=sys.float_info.max)
        for scale in (50,75,100,125,150,175,200):
            with self.subTest(scale=scale):
                w.set_scale(scale, force=True)
                w.show()
                self.qt.processEvents()
                w.layout().activate()
                for label in (w.remaining,w.total):
                    self.assertTrue(label.text().endswith(chr(8230)))
                    self.assertTrue(label.toolTip())
                    self.assertLessEqual(label.fontMetrics().horizontalAdvance(label.text()), label.contentsRect().width())
                self.assertLess(w.remaining.geometry().right(), w.total.geometry().left())
                self.assertLessEqual(w.total.geometry().right(), w.width()-w.px(14))

    def test_allowance_localization(self):
        w = self.make_widget()
        w.values = dict(self.data, total_gb=150.5, remaining_gb=125.25)
        for language in ('en','cs'):
            with self.subTest(language=language):
                w.change_language(language)
                self.assertEqual(w.remaining.text(), app.number(125.25)+' GB')
                self.assertEqual(w.total.text(), '/ '+app.number(150.5)+' GB')
                self.assertIn(chr(44) if language=='cs' else chr(46), w.remaining.text())



    def test_dep01_widget_labels_plain_text(self):
        w = self.make_widget()
        self.assertTrue(w._labels)
        for label in w._labels:
            self.assertEqual(label.textFormat(), app.Qt.TextFormat.PlainText)
        literal = '<b>Literal</b>'
        label = w.label(literal)
        self.assertEqual(label.text(), literal)
        self.assertEqual(label.textFormat(), app.Qt.TextFormat.PlainText)

    def test_dep01_message_box_plain_text(self):
        literal = '<b>Literal</b>'

        def inspect_box(box):
            self.assertEqual(box.text(), literal)
            self.assertEqual(box.textFormat(), app.Qt.TextFormat.PlainText)
            return app.QMessageBox.Ok

        with patch.object(app.QMessageBox, 'exec', inspect_box):
            app.message_box(
                None, 'Test', literal, app.QMessageBox.Information
            )

    def test_message_box_window_icon(self):
        expected = app.QIcon(str(Path(app.__file__).resolve().with_name('DatamanieWidget.ico')))
        self.assertFalse(expected.isNull())

        def inspect_box(box):
            self.assertEqual(box.windowIcon().pixmap(32, 32).toImage(),
                             expected.pixmap(32, 32).toImage())
            self.assertEqual(box.icon(), app.QMessageBox.Warning)
            return app.QMessageBox.Ok

        with patch.object(app.QMessageBox, 'exec', inspect_box):
            app.show_warning(None, 'Test', 'Synthetic warning')

    def test_dep01_tooltip_literal_content(self):
        from PySide6.QtGui import QTextDocument, QTextFormat

        class TrackingDocument(QTextDocument):
            def __init__(self):
                super().__init__()
                self.requests = []

            def loadResource(self, resource_type, name):
                self.requests.append(name.toString())
                return None

        cases = (
            'Datamanie Widget',
            'P\u0159\u00edli\u0161 \u017elu\u0165ou\u010dk\u00fd k\u016f\u0148',
            '\u25cf \u2699 \u27f3 \u2082',
            'A & B',
            'A < B > C',
            '"double" \'single\'',
            '&lt; &amp; &#65;',
            '<b>Literal</b>',
            '<img src="blocked.png">',
            '<font face="Untrusted">Text</font>',
            '<a href="https://example.invalid">Link</a>',
            '</qt><b>Text</b>',
            '<style>p { color: red; }</style>',
        )

        for literal in cases:
            with self.subTest(literal=literal):
                document = TrackingDocument()
                document.setHtml(app.safe_tooltip(literal))
                document.adjustSize()
                self.assertEqual(document.toPlainText(), literal)
                self.assertEqual(document.requests, [])

                block = document.begin()
                while block.isValid():
                    iterator = block.begin()
                    while not iterator.atEnd():
                        fragment = iterator.fragment()
                        if fragment.isValid():
                            fmt = fragment.charFormat()
                            self.assertFalse(fmt.isImageFormat())
                            self.assertFalse(fmt.isAnchor())
                            self.assertFalse(fmt.hasProperty(
                                QTextFormat.Property.FontFamilies
                            ))
                        iterator += 1
                    block = block.next()

    def test_dep01_tooltip_line_breaks(self):
        for value, expected in (
            ('First\nSecond', 'First\nSecond'),
            ('First\r\nSecond', 'First\nSecond'),
            ('First\rSecond', 'First\nSecond'),
            ('First\n\nThird', 'First\n\nThird'),
        ):
            with self.subTest(value=value):
                self.assertEqual(
                    self.tooltip_text(app.safe_tooltip(value)), expected
                )

    def test_dep01_tooltip_empty(self):
        self.assertEqual(app.safe_tooltip(''), '')
        w = self.make_widget()
        w.updated.setToolTip(app.safe_tooltip('Example'))
        self.assertTrue(w.updated.toolTip())
        w.updated.setToolTip(app.safe_tooltip(''))
        self.assertEqual(w.updated.toolTip(), '')

    @staticmethod
    def tooltip_text(value):
        from PySide6.QtGui import QTextDocument
        document = QTextDocument()
        document.setHtml(value)
        return document.toPlainText()


    def capture_startup_menu(self, widget, trigger=False):
        """Inspect real Qt actions during the lifetime of the menu."""
        captured = []
        original_menu = app.QMenu
        startup_labels = {
            "Spouštět automaticky po přihlášení",
            "Start automatically at login",
            "Spouštět automaticky s Windows",
        }

        class CaptureMenu(original_menu):
            def exec(self, *args):
                def walk(menu):
                    for action in menu.actions():
                        if not action.isSeparator():
                            captured.append((
                                action.text(),
                                action.isCheckable(),
                                action.isChecked(),
                                action.isEnabled(),
                                action.toolTip(),
                            ))

                            if (
                                trigger
                                and action.text() in startup_labels
                                and action.isEnabled()
                            ):
                                action.trigger()

                        submenu = action.menu()

                        if submenu is not None:
                            walk(submenu)

                walk(self)

        with patch.object(app, "QMenu", CaptureMenu):
            widget.open_menu()

        return captured

    def startup_actions(self, widget, trigger=False):
        labels = {
            "Spouštět automaticky po přihlášení",
            "Start automatically at login",
            "Spouštět automaticky s Windows",
        }

        return [
            action
            for action in self.capture_startup_menu(widget, trigger)
            if action[0] in labels
        ]

    def test_startup_shared_label(self):
        widget = self.make_widget()

        with patch.object(app, "startup_supported", return_value=True):
            with patch.object(app, "startup_enabled", return_value=False):
                for platform in ("win32", "linux"):
                    for language, label in (
                        ("cs", "Spouštět automaticky po přihlášení"),
                        ("en", "Start automatically at login"),
                    ):
                        with self.subTest(
                            platform=platform, language=language
                        ):
                            with patch.object(app.sys, "platform", platform):
                                with patch.object(
                                    translations, "_language", language
                                ):
                                    actions = self.startup_actions(widget)

                            self.assertEqual(len(actions), 1)
                            self.assertEqual(actions[0][:4], (
                                label, True, False, True
                            ))

    def test_startup_checked_state(self):
        widget = self.make_widget()

        with patch.object(app, "startup_supported", return_value=True):
            for enabled in (True, False):
                with self.subTest(enabled=enabled):
                    with patch.object(
                        app, "startup_enabled", return_value=enabled
                    ) as query:
                        actions = self.startup_actions(widget)

                    self.assertEqual(len(actions), 1)
                    self.assertEqual(actions[0][1:4], (
                        True, enabled, True
                    ))
                    query.assert_called_once_with()

    def test_startup_query_error(self):
        widget = self.make_widget()

        with patch.object(app, "startup_supported", return_value=True):
            for error in (OSError, RuntimeError):
                for language, tooltip in (
                    ("cs", "Stav automatického spouštění nelze ověřit."),
                    ("en", "Unable to verify automatic startup status."),
                ):
                    with self.subTest(error=error, language=language):
                        with patch.object(
                            translations, "_language", language
                        ):
                            with patch.object(
                                app, "startup_enabled",
                                side_effect=error("Synthetic error"),
                            ):
                                actions = self.startup_actions(widget)

                        self.assertEqual(len(actions), 1)
                        self.assertTrue(actions[0][1])
                        self.assertFalse(actions[0][3])
                        self.assertEqual(actions[0][4], "<qt>" + tooltip + "</qt>")

    def test_startup_unsupported_hidden(self):
        widget = self.make_widget()

        with patch.object(app, "startup_supported", return_value=False):
            with patch.object(
                app, "startup_enabled",
                side_effect=AssertionError("Unexpected query"),
            ) as query:
                self.assertEqual(self.startup_actions(widget), [])
                query.assert_not_called()

    def test_startup_demo_hidden(self):
        widget = self.make_widget(True)

        with patch.object(
            app, "startup_supported",
            side_effect=AssertionError("Unexpected availability query"),
        ) as supported:
            with patch.object(
                app, "startup_enabled",
                side_effect=AssertionError("Unexpected startup query"),
            ) as query:
                self.assertEqual(self.startup_actions(widget), [])
                supported.assert_not_called()
                query.assert_not_called()

    def test_startup_toggle_enable(self):
        widget = self.make_widget()

        with patch.object(app, "set_startup") as setter:
            widget.toggle_startup(True)
            setter.assert_called_once_with(True)

        self.warning.assert_not_called()

    def test_startup_toggle_disable(self):
        widget = self.make_widget()

        with patch.object(app, "set_startup") as setter:
            widget.toggle_startup(False)
            setter.assert_called_once_with(False)

        self.warning.assert_not_called()

    def test_startup_toggle_error(self):
        widget = self.make_widget()

        for error in (OSError, RuntimeError):
            for language in ("cs", "en"):
                with self.subTest(error=error, language=language):
                    self.warning.reset_mock()

                    with patch.object(
                        translations, "_language", language
                    ):
                        with patch.object(
                            app, "set_startup",
                            side_effect=error("Synthetic error"),
                        ) as setter:
                            widget.toggle_startup(True)
                            setter.assert_called_once_with(True)

                        self.warning.assert_called_once_with(
                            widget,
                            app.tr("Automatické spouštění"),
                            app.tr(
                                "Nastavení automatického spouštění se nezdařilo."
                            ),
                        )

    def test_startup_toggle_demo_isolation(self):
        widget = self.make_widget(True)

        with patch.object(
            app, "set_startup",
            side_effect=AssertionError("Unexpected startup change"),
        ) as setter:
            widget.toggle_startup(True)
            widget.toggle_startup(False)
            setter.assert_not_called()

        self.warning.assert_not_called()

    def test_startup_action_signal(self):
        widget = self.make_widget()

        with patch.object(app, "startup_supported", return_value=True):
            for enabled in (False, True):
                with self.subTest(enabled=enabled):
                    with patch.object(
                        app, "startup_enabled", return_value=enabled
                    ):
                        with patch.object(app, "set_startup") as setter:
                            actions = self.startup_actions(
                                widget, trigger=True
                            )

                        self.assertEqual(len(actions), 1)
                        self.assertEqual(actions[0][1:4], (
                            True, enabled, True
                        ))
                        setter.assert_called_once_with(not enabled)

        self.warning.assert_not_called()



    # HELP-01: use actual Qt URLs, but never launch a real browser.
    def test_help_localized_local_url(self):
        from PySide6.QtGui import QDesktopServices

        for demo in (False, True):
            w = self.make_widget(demo)
            for language in ("cs", "en"):
                with self.subTest(demo=demo, language=language):
                    w.change_language(language)
                    expected = (
                        Path(app.__file__).resolve().parent
                        / "help" / (language + ".html")
                    )
                    self.assertTrue(expected.is_file())
                    self.warning.reset_mock()

                    with patch.object(
                        QDesktopServices, "openUrl", return_value=True
                    ) as opener:
                        w.open_help()

                    opener.assert_called_once()
                    url = opener.call_args.args[0]
                    self.assertTrue(url.isLocalFile())
                    self.assertEqual(
                        Path(url.toLocalFile()), expected
                    )
                    self.warning.assert_not_called()

    def test_help_open_failure(self):
        from PySide6.QtGui import QDesktopServices

        w = self.make_widget()
        for language in ("cs", "en"):
            w.change_language(language)
            for failure in (False, OSError, RuntimeError):
                with self.subTest(language=language, failure=failure):
                    self.warning.reset_mock()
                    options = (
                        {"return_value": False}
                        if failure is False
                        else {"side_effect": failure("Synthetic failure")}
                    )
                    with patch.object(
                        QDesktopServices, "openUrl", **options
                    ) as opener:
                        w.open_help()

                    opener.assert_called_once()
                    self.warning.assert_called_once_with(
                        w, app.tr("Nápověda"),
                        app.tr("Nápovědu nelze otevřít.")
                    )

    def test_help_missing_file(self):
        from PySide6.QtGui import QDesktopServices

        w = self.make_widget()
        with patch.object(app, "__file__", str(self.root / "app.py")):
            with patch.object(QDesktopServices, "openUrl") as opener:
                w.open_help()

        opener.assert_not_called()
        self.warning.assert_called_once_with(
            w, app.tr("Nápověda"),
            app.tr("Nápovědu nelze otevřít.")
        )

    def test_help_shutdown_guard(self):
        from PySide6.QtGui import QDesktopServices

        w = self.make_widget()
        with patch.object(w, "_closing", True):
            with patch.object(QDesktopServices, "openUrl") as opener:
                w.open_help()

        opener.assert_not_called()
        self.warning.assert_not_called()

    def test_setup_guide_dialog_contract(self):
        from setup_dialog import SetupDialog
        w = self.make_widget()
        for language in ('cs', 'en'):
            w.change_language(language)
            for accepted in (False, True):
                before = self.config.read_bytes()

                def interact(dialog):
                    self.assertTrue(w._setup_active)
                    self.assertEqual(self.config.read_bytes(), before)
                    self.assertEqual(dialog.language.currentData(), language)
                    dialog.interval.setCurrentIndex(dialog.interval.findData(30))
                    dialog.next.click()
                    self.assertIn('CAPTCHA', ' '.join(
                        label.text() for label in dialog.pages.currentWidget().findChildren(app.QLabel)))
                    w.refresh()
                    self.worker.assert_not_called()
                    (dialog.next if accepted else dialog.cancel).click()
                    return dialog.result()

                with patch.object(SetupDialog, 'exec', interact), \
                        patch.object(app, 'setup_registration', return_value=()), \
                        patch.object(w, 'refresh', wraps=w.refresh) as refresh, \
                        patch.object(w, 'edit_credentials') as edit:
                    # Hold suppresses the deferred automatic refresh as well.
                    w._auth_protection_hold = 'test'
                    w.first_run_guide(initial=False)
                    self.assertFalse(w._setup_active)
                    edit.assert_not_called()
                    self.assertTrue(refresh.called)
                if accepted:
                    self.assertEqual(w.interval, 30)
                    self.assertTrue(w.settings['welcome_seen'])
                else:
                    self.assertEqual(self.config.read_bytes(), before)
        self.warning.assert_not_called()

    def test_setup_waits_for_worker(self):
        w = self.make_widget()
        with patch.object(w, 'fetcher', object()), patch.object(app, 'edit_setup') as edit:
            w.first_run_guide(initial=False)
            edit.assert_not_called()
            self.assertTrue(w._setup_pending)

    def test_setup_install_event_lifecycle(self):
        '''Keep the event pending through autostart and cancellation, then save once.'''
        from types import SimpleNamespace
        from setup_dialog import SetupDialog
        args = SimpleNamespace(autostart=True, demo=False, handoff_from=None)
        event = self.start_patch(app, 'setup_install_id', return_value='a' * 32)
        self.start_patch(app, 'setup_registration', return_value=())
        change = self.start_patch(app, 'change_registration')
        original = self.config.read_bytes()
        with patch.object(SetupDialog, 'exec', return_value=0) as cancel:
            self.assertEqual(app.startup_setup(args), (False, False, False))
            event.assert_not_called()
            args.autostart = False
            self.assertEqual(app.startup_setup(args), (False, False, True))
            cancel.assert_called_once()
        self.assertEqual(self.config.read_bytes(), original)

        def save(dialog):
            self.assertTrue(dialog.keep.isChecked())
            self.assertEqual(dialog.pages.currentIndex(), 0)
            for _ in range(3):
                dialog.next.click()
            return dialog.result()

        with patch.object(SetupDialog, 'exec', save):
            self.assertEqual(app.startup_setup(args), (False, False, False))
        saved = app.read_json_object(self.config)[0]
        self.assertEqual(saved['setup_install_id'], event.return_value)
        self.assertEqual(saved['dashboard_ref'], self.settings['dashboard_ref'])
        with patch.object(SetupDialog, 'exec', return_value=0) as again:
            self.assertEqual(app.startup_setup(args), (False, False, False))
            again.assert_not_called()
            event.return_value = 'b' * 32
            self.assertEqual(app.startup_setup(args), (False, False, True))
            again.assert_called_once()
        self.assertEqual(app.read_json_object(self.config)[0], saved)
        change.assert_not_called()
        self.worker.assert_not_called()
        self.warning.assert_not_called()

    def test_setup_clean_cancel_and_save(self):
        from types import SimpleNamespace
        from setup_dialog import SetupDialog
        self.config.unlink()
        self.credentials.return_value = 'missing'
        args = SimpleNamespace(autostart=False, demo=False, handoff_from=None)
        with patch.object(app, 'setup_registration', return_value=()), \
                patch.object(SetupDialog, 'exec', return_value=0):
            self.assertEqual(app.startup_setup(args), (True, False, True))
        self.assertFalse(self.config.exists())

        def accept(dialog):
            dialog.next.click()
            dialog.next.click()
            return dialog.result()

        with patch.object(app, 'setup_registration', return_value=()), \
                patch.object(SetupDialog, 'exec', accept):
            self.assertEqual(app.startup_setup(args), (False, True, False))
            self.assertEqual(app.startup_setup(args), (False, False, False))
        self.assertTrue(app.read_json_object(self.config)[0]['welcome_seen'])

    def test_setup_guide_demo_and_shutdown_guards(self):
        from PySide6.QtWidgets import QDialog

        for demo, closing in ((True, False), (False, True)):
            w = self.make_widget(demo)
            with self.subTest(demo=demo, closing=closing):
                before = dict(w.settings)
                with patch.object(w, "_closing", closing):
                    with patch.object(QDialog, "exec") as dialog:
                        with patch.object(
                            w, "persist_preferences"
                        ) as persist:
                            with patch.object(
                                w, "edit_credentials"
                            ) as edit:
                                w.first_run_guide()
                                w.first_run_guide(initial=False)

                dialog.assert_not_called()
                persist.assert_not_called()
                edit.assert_not_called()
                self.assertEqual(w.settings, before)

    def test_help_setup_menu_contract(self):
        original_menu = app.QMenu
        for demo in (False, True):
            w = self.make_widget(demo)

            for language, labels in (
                ("cs", (
                    "Nápověda", "O aplikaci", "Nastavení aplikace",
                    "Průvodce nastavením…", "Diagnostika",
                    "Otevřít diagnostický protokol…",
                    "Otevřít havarijní protokol…",
                )),
                ("en", (
                    "Help", "About", "Application settings",
                    "Setup guide…", "Diagnostics",
                    "Open diagnostic log…", "Open crash log…",
                )),
            ):
                with self.subTest(demo=demo, language=language):
                    w.change_language(language)
                    help_label, about, settings, guide, diagnostics, log, crash = labels
                    captured = []

                    class CaptureMenu(original_menu):
                        def exec(self, *args):
                            def walk(menu, parents=()):
                                for action in menu.actions():
                                    if action.isSeparator():
                                        continue
                                    label = action.text()
                                    captured.append((parents, label))
                                    if label in (help_label, guide):
                                        action.trigger()
                                    submenu = action.menu()
                                    if submenu is not None:
                                        walk(submenu, parents + (label,))
                            walk(self)

                    with patch.object(w, "open_help") as help_call:
                        with patch.object(w, "first_run_guide") as setup:
                            with patch.object(
                                app, "startup_supported",
                                return_value=False
                            ):
                                with patch.object(app, "QMenu", CaptureMenu):
                                    w.open_menu()

                    self.assertEqual(
                        captured.count(((), help_label)), 1
                    )
                    root_labels = [
                        label for parents, label in captured
                        if not parents
                    ]
                    self.assertEqual(
                        root_labels[root_labels.index(help_label) + 1],
                        about
                    )
                    self.assertIn(((diagnostics,), log), captured)
                    self.assertIn(((diagnostics,), crash), captured)
                    help_call.assert_called_once()

                    if demo:
                        self.assertFalse(any(
                            label == guide for _, label in captured
                        ))
                        setup.assert_not_called()
                    else:
                        self.assertEqual(
                            captured.count(((settings,), guide)), 1
                        )
                        setup.assert_called_once_with(initial=False)




class SetupDialogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.qt = app.QApplication.instance() or app.QApplication([])

    def make_dialog(self, action='choose', startup=True):
        from setup_dialog import SetupDialog
        from setup_flow import preference_draft
        current = preference_draft({'theme': 'dark', 'x': -100, 'y': 20}, actual_autostart=startup)
        defaults = preference_draft({}, use_current=False, actual_autostart=startup)
        dialog = SetupDialog(current, defaults, action=action)
        self.addCleanup(dialog.deleteLater)
        return dialog

    def test_setup_current(self):
        d = self.make_dialog()
        d.next.click(); d.next.click(); d.next.click()
        self.assertEqual(d.result_draft.theme, 'dark')
        self.assertEqual(d.result_draft.x, -100)
        self.assertTrue(d.result_draft.autostart)

    def test_setup_reset(self):
        d = self.make_dialog()
        d.reset.setChecked(True)
        d.next.click(); d.next.click(); d.next.click()
        self.assertEqual(d.result_draft.theme, 'light')
        self.assertIsNone(d.result_draft.x)
        self.assertFalse(d.result_draft.autostart)

    def test_setup_back_preserves_edits(self):
        d = self.make_dialog()
        d.next.click()
        d.scale.setCurrentIndex(d.scale.findData(150))
        d.back.click(); d.next.click(); d.next.click(); d.next.click()
        self.assertEqual(d.result_draft.widget_scale, 150)

    def test_setup_cancel(self):
        for page in range(3):
            d = self.make_dialog()
            for _ in range(page):
                d.next.click()
            d.cancel.click()
            self.assertIsNone(d.result_draft)

    def test_setup_unknown_startup(self):
        d = self.make_dialog('preferences', None)
        self.assertFalse(d.autostart.isEnabled())
        d.next.click(); d.next.click()
        self.assertIsNone(d.result_draft.autostart)

    def test_setup_local_language(self):
        d = self.make_dialog('preferences')
        with patch.object(translations, '_language', 'cs'):
            d.language.setCurrentIndex(d.language.findData('en'))
            self.assertEqual(d.next.text(), 'Next')
            self.assertEqual(translations.tr('Motiv'), 'Motiv')
            d.next.click(); d.next.click()
            self.assertEqual(d.result_draft.language, 'en')

    def test_setup_warning_presentation(self):
        from PySide6.QtCore import Qt
        from PySide6.QtWidgets import QFrame, QLabel
        from setup_dialog import NOTICE
        d = self.make_dialog('preferences')
        warning = d.findChild(QFrame, 'firstRunNotice')
        self.assertIsNotNone(warning)
        self.assertIn('border: 1px solid', warning.styleSheet())
        labels = warning.findChildren(QLabel)
        self.assertTrue(all(label.textFormat() == Qt.TextFormat.PlainText for label in labels))
        heading = next(label for label in labels if label.text() == 'Důležité upozornění')
        self.assertTrue(heading.font().bold())
        self.assertTrue(any(label.text() == NOTICE for label in labels))
        self.assertTrue(any(label.pixmap() is not None and not label.pixmap().isNull()
                            for label in labels))

    def test_setup_window_icon(self):
        from PySide6.QtGui import QIcon
        import setup_dialog
        path = Path(setup_dialog.__file__).resolve().with_name('DatamanieWidget.ico')
        expected = QIcon(str(path))
        self.assertFalse(expected.isNull(), 'Application icon missing')
        d = self.make_dialog()
        self.assertFalse(d.windowIcon().isNull())
        self.assertEqual(d.windowIcon().pixmap(32, 32).toImage(),
                         expected.pixmap(32, 32).toImage())

    def test_setup_no_early_accept(self):
        d = self.make_dialog()
        d.accept()
        self.assertIsNone(d.result_draft)


if __name__ == '__main__':
    unittest.main(verbosity=2)
