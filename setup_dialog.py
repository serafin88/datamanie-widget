"""Standalone setup dialog. Acceptance returns a draft, never writes settings."""
from dataclasses import replace
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QIcon, QPalette
from PySide6.QtWidgets import (QCheckBox, QComboBox, QDialog, QFormLayout,
                               QHBoxLayout, QLabel, QPushButton, QRadioButton,
                               QScrollArea, QStackedWidget, QVBoxLayout, QWidget,
                               QFrame, QStyle)

from data_validation import REFRESH_INTERVALS
from setup_flow import PreferenceDraft
from translations import translate

INTRO = 'Widget je určen pro předplacenou Datamanii 100 GB.\nPro načítání údajů nastavte e-mail a heslo účtu Moje O₂. Heslo se ukládá do systémového úložiště přihlašovacích údajů.'
NOTICE = 'Datamanie Widget je neoficiální aplikace využívající webové rozhraní Moje O₂. Nadměrný počet požadavků nebo opakované neúspěšné pokusy o přihlášení mohou vést k vyžádání ručního ověření (CAPTCHA) nebo dočasnému zablokování přístupu ke službě Moje O₂, a to i při použití běžného webového prohlížeče.'


class SetupDialog(QDialog):
    """Edit a private draft until the final page returns an explicit choice."""
    def __init__(self, current: PreferenceDraft, defaults: PreferenceDraft, *,
                 action='preferences', parent=None):
        super().__init__(parent)
        icon = QIcon(str(Path(__file__).resolve().with_name("DatamanieWidget.ico")))
        if not icon.isNull():
            self.setWindowIcon(icon)
        if action not in ('choose', 'initial', 'preferences'):
            raise ValueError('Invalid setup action')
        self.result_draft = None
        self._current = current
        self.actual_startup = current.autostart
        self._defaults = defaults
        self._base = defaults if action == 'initial' else current
        self._language = self._base.language
        self._texts = []
        self._combos = []
        self._action = action
        self._selected_current = True
        layout = QVBoxLayout(self)
        scroll = QScrollArea(self)
        scroll.setWidgetResizable(True)
        self.pages = QStackedWidget()
        scroll.setWidget(self.pages)
        layout.addWidget(scroll)
        choice = QWidget()
        cl = QVBoxLayout(choice)
        cl.addWidget(self._label('Bylo nalezeno předchozí nastavení'))
        self.keep = QRadioButton(choice)
        self.reset = QRadioButton(choice)
        self._texts.extend([(self.keep, 'Použít stávající nastavení'),
                            (self.reset, 'Nastavit widget znovu')])
        self.keep.setChecked(True)
        cl.addWidget(self.keep)
        cl.addWidget(self._label('V dalším kroku můžete své předvolby upravit.'))
        cl.addWidget(self.reset)
        cl.addWidget(self._label('Začnete s výchozími předvolbami.'))
        cl.addWidget(self._label('Přihlašovací údaje ani připojený účet se touto volbou nezmění.'))
        cl.addStretch()
        self.pages.addWidget(choice)
        prefs = QWidget()
        pl = QVBoxLayout(prefs)
        pl.addWidget(self._label('Nastavení widgetu'))
        form = QFormLayout()
        pl.addLayout(form)
        self.language = self._combo(form, 'Jazyk', [('Čeština', 'cs'), ('Angličtina', 'en')])
        self.theme = self._combo(form, 'Vzhled', [('Světlý', 'light'), ('Tmavý', 'dark')])
        self.scale = self._combo(form, 'Velikost widgetu', [(f'{n} %', n) for n in (50,75,100,125,150,175,200)])
        self.interval = self._combo(form, 'Interval aktualizace', [(f'{n} min', n) for n in REFRESH_INTERVALS])
        self.autostart = self._check(pl, 'Spouštět automaticky po přihlášení')
        self.unknown = self._label('Stav automatického spouštění nelze ověřit.')
        pl.addWidget(self.unknown)
        self.startup_notice = self._label('Uložením změníte nastavení automatického spouštění.')
        pl.addWidget(self.startup_notice)
        self.autostart.toggled.connect(self._startup_notice_changed)
        self.hide_widget = self._check(pl, 'Skrýt widget při spuštění')
        self.position = self._check(pl, 'Zachovat předchozí pozici')
        pl.addStretch()
        self.pages.addWidget(prefs)
        info = QWidget()
        il = QVBoxLayout(info)
        il.addWidget(self._label(INTRO))
        warning = QFrame(info)
        warning.setObjectName('firstRunNotice')
        dark = self.palette().color(QPalette.ColorRole.Window).lightness() < 128
        accent = '#E9B64E' if dark else '#855300'
        warning.setStyleSheet('QFrame#firstRunNotice { border: 1px solid '
                              + accent + '; border-radius: 6px; }')
        warning_layout = QVBoxLayout(warning)
        warning_layout.setContentsMargins(12, 12, 12, 12)
        warning_layout.setSpacing(8)
        header = QHBoxLayout()
        icon = QLabel()
        icon.setTextFormat(Qt.TextFormat.PlainText)
        icon.setPixmap(self.style().standardIcon(
            QStyle.StandardPixmap.SP_MessageBoxWarning).pixmap(24, 24))
        header.addWidget(icon)
        heading = self._label('Důležité upozornění')
        font = heading.font(); font.setBold(True); heading.setFont(font)
        palette = heading.palette()
        palette.setColor(QPalette.ColorRole.WindowText, QColor(accent))
        heading.setPalette(palette)
        header.addWidget(heading, 1)
        warning_layout.addLayout(header)
        warning_layout.addWidget(self._label(NOTICE))
        il.addWidget(warning)
        il.addStretch()
        self.pages.addWidget(info)
        buttons = QHBoxLayout()
        layout.addLayout(buttons)
        self.back = QPushButton(); self.cancel = QPushButton(); self.next = QPushButton()
        self._texts.extend([(self.back, 'Zpět'), (self.cancel, 'Zrušit')])
        for button in (self.back, self.cancel, self.next):
            button.setAutoDefault(False)
            buttons.addWidget(button)
        self.cancel.clicked.connect(self.reject)
        self.back.clicked.connect(self._back)
        self.next.clicked.connect(self._next)
        self.language.currentIndexChanged.connect(self._language_changed)
        self._load(self._base)
        self.pages.setCurrentIndex(0 if action == 'choose' else 1)
        self._retranslate()
        geometry = self.screen().availableGeometry()
        self.resize(min(540, max(200, geometry.width()-48)), min(480, max(200, geometry.height()-48)))

    def _label(self, text):
        """Create a plain-text, wrapping label registered for local translation."""
        label = QLabel()
        label.setTextFormat(Qt.TextFormat.PlainText)
        label.setWordWrap(True)
        self._texts.append((label, text))
        return label

    def _combo(self, form, title, items):
        """Keep stable item values while translating their display labels."""
        combo = QComboBox()
        for text, value in items:
            combo.addItem(text, value)
        label = self._label(title)
        label.setBuddy(combo)
        form.addRow(label, combo)
        self._combos.append((combo, items))
        return combo

    def _check(self, layout, text):
        """Register a checkbox label for local translation."""
        check = QCheckBox()
        self._texts.append((check, text))
        layout.addWidget(check)
        return check

    def _load(self, draft):
        """Load a chosen baseline without enabling an unavailable startup backend."""
        self._base = draft
        for combo, value in ((self.language,draft.language),(self.theme,draft.theme),
                             (self.scale,draft.widget_scale),(self.interval,draft.refresh_minutes)):
            combo.setCurrentIndex(combo.findData(value))
        self.autostart.setEnabled(draft.autostart is not None)
        self.autostart.setChecked(draft.autostart is True)
        self.unknown.setVisible(draft.autostart is None)
        self.hide_widget.setChecked(draft.hide_widget)
        has_position = draft.x is not None and draft.y is not None
        self.position.setEnabled(has_position)
        self.position.setChecked(has_position)
        self._language = draft.language
        self._startup_notice_changed()

    def _startup_notice_changed(self):
        """Compare against the real registration, including retained suggestions."""
        self.startup_notice.setVisible(self.actual_startup is not None
            and self.autostart.isChecked() != self.actual_startup)

    def _language_changed(self):
        # Preview language locally; global translation changes only after commit.
        self._language = self.language.currentData()
        self._retranslate()

    def _retranslate(self):
        """Refresh local labels and navigation without changing global language."""
        def t(text):
            return translate(text, self._language)
        self.setWindowTitle(t('Průvodce nastavením…') if self._language == 'cs' else 'Setup wizard…')
        for widget, text in self._texts:
            widget.setText(t(text))
        for combo, items in self._combos:
            for i, (text, _) in enumerate(items):
                combo.setItemText(i, t(text))
        self.back.setEnabled(self.pages.currentIndex() > (0 if self._action == 'choose' else 1))
        self.next.setText(t('Uložit nastavení' if self.pages.currentIndex() == 2 else 'Pokračovat'))

    def _back(self):
        """Return to the preceding page without publishing the draft."""
        self.pages.setCurrentIndex(self.pages.currentIndex()-1)
        self._retranslate()

    def _next(self):
        # Preserve edits on Back unless the user changes the retain/reset choice.
        page = self.pages.currentIndex()
        if page == 0:
            keep = self.keep.isChecked()
            if keep != self._selected_current:
                self._load(self._current if keep else self._defaults)
                self._selected_current = keep
        if page == 2:
            self.accept()
            return
        self.pages.setCurrentIndex(page+1)
        self._retranslate()

    def accept(self):
        """Return the final-page draft without persisting it."""
        # Only the final page returns a draft; persistence belongs to the caller.
        if self.pages.currentIndex() != 2:
            return
        self.result_draft = replace(self._base, language=self.language.currentData(),
            theme=self.theme.currentData(), widget_scale=self.scale.currentData(),
            refresh_minutes=self.interval.currentData(), hide_widget=self.hide_widget.isChecked(),
            autostart=self.autostart.isChecked() if self._base.autostart is not None else None,
            x=self._base.x if self.position.isChecked() else None,
            y=self._base.y if self.position.isChecked() else None)
        super().accept()

    def reject(self):
        """Discard the draft without publishing any preferences."""
        self.result_draft = None
        super().reject()
