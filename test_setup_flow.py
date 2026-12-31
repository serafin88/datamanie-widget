"""Offline setup model regression tests."""
import unittest
from dataclasses import asdict

from setup_flow import setup_action, preference_draft

ID = 'a' * 32
ACCOUNT = {'phone': '', 'dashboard_ref': 'auto', 'welcome_seen': True}


class SetupActionTests(unittest.TestCase):
    def test_clean(self):
        self.assertEqual(setup_action({}, 'missing', 'missing', False), 'initial')

    def test_existing_install(self):
        for data, credentials in (({}, 'missing'), (ACCOUNT, 'present')):
            with self.subTest(data=data):
                self.assertEqual(setup_action(data, 'ok', credentials, False,
                                              install_id=ID), 'choose')

    def test_acknowledged(self):
        self.assertEqual(setup_action(dict(ACCOUNT, setup_install_id=ID), 'ok',
                                      'present', False, install_id=ID), 'none')

    def test_reinstall(self):
        self.assertEqual(setup_action(dict(ACCOUNT, setup_install_id='b'*32), 'ok',
                                      'present', False, install_id=ID), 'choose')

    def test_normal_start(self):
        self.assertEqual(setup_action(ACCOUNT, 'ok', 'present', False), 'none')

    def test_menu(self):
        self.assertEqual(setup_action(ACCOUNT, 'ok', 'present', False,
                                      mode='menu'), 'preferences')

    def test_pending_menu(self):
        self.assertEqual(setup_action(ACCOUNT, 'ok', 'present', False,
                                      mode='menu', install_id=ID), 'choose')

    def test_noninteractive(self):
        for mode in ('demo', 'service', 'duplicate', 'autostart', 'handoff'):
            with self.subTest(mode=mode):
                self.assertEqual(setup_action(ACCOUNT, 'ok', 'present', False,
                                              mode=mode, install_id=ID), 'none')

    def test_recovery_precedes_setup(self):
        for data, status, creds, artifacts in (
            ({}, 'invalid', 'missing', False), ({}, 'missing', 'present', False),
            ({}, 'ok', 'present', False), ({}, 'ok', 'partial', False),
            ({}, 'ok', 'unavailable', False), ({}, 'ok', 'missing', True),
            (dict(ACCOUNT, session_reset_pending=True), 'ok', 'present', False),
        ):
            with self.subTest(status=status, creds=creds, data=data):
                self.assertEqual(setup_action(data, status, creds, artifacts,
                                              install_id=ID), 'recovery')

    def test_invalid_install_id(self):
        for value in (None, '', 'A'*32, 'a'*31, 'a'*33, True, [], ID+'\n'):
            with self.subTest(value=value):
                self.assertEqual(setup_action(ACCOUNT, 'ok', 'present', False,
                                              install_id=value), 'none')

    def test_unseen(self):
        self.assertEqual(setup_action({}, 'ok', 'missing', False), 'initial')

    def test_unknown_mode(self):
        with self.assertRaises(ValueError):
            setup_action({}, 'ok', 'missing', False, mode='other')


class PreferenceDraftTests(unittest.TestCase):
    def test_current(self):
        data = dict(ACCOUNT, language='en', theme='dark', x=-100, y=50,
                    widget_scale=125, refresh_minutes=30, hide_widget=True)
        before = data.copy()
        draft = preference_draft(data, actual_autostart=True)
        self.assertEqual(asdict(draft), dict(language='en', theme='dark',
            x=-100, y=50, widget_scale=125, refresh_minutes=30,
            hide_widget=True, autostart=True))
        self.assertEqual(data, before)

    def test_defaults(self):
        draft = preference_draft(dict(ACCOUNT, theme='dark', x=1, y=2),
                                 use_current=False, initial_language='en',
                                 actual_autostart=True)
        self.assertEqual(asdict(draft), dict(language='en', theme='light',
            x=None, y=None, widget_scale=100, refresh_minutes=15,
            hide_widget=False, autostart=False))

    def test_retained(self):
        self.assertIs(preference_draft({'retained_autostart': True},
                                      actual_autostart=False).autostart, True)

    def test_unknown_startup(self):
        for current in (True, False):
            self.assertIsNone(preference_draft({'retained_autostart': True},
                                               use_current=current).autostart)

    def test_invalid_startup(self):
        with self.assertRaises(ValueError):
            preference_draft({}, actual_autostart=1)

    def test_invalid_position(self):
        draft = preference_draft({'x': 1, 'y': True})
        self.assertEqual((draft.x, draft.y), (None, None))
