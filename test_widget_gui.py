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
        self.settings = {'dashboard_ref': 'auto', 'phone': '', 'language': 'cs', 'theme': 'light', 'paused': False, 'refresh_minutes': 10}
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
        self.assertEqual(widget.expiry.text(), chr(8212))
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
        app.write_json(self.cache, dict(self.data, total_gb=0))
        w = self.make_widget()
        self.check_empty(w)
        self.assertTrue(w.configured)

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
        self.assertEqual(w.values['remaining_gb'], 80.25)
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

if __name__ == '__main__':
    unittest.main(verbosity=2)
