"""Pure setup decisions and preference drafts; no GUI or system writes."""

from dataclasses import dataclass

from data_validation import (valid_setup_install_id, validate_session_settings,
                             validate_settings)

PREFERENCE_KEYS = ('language', 'theme', 'widget_scale', 'refresh_minutes',
                   'hide_widget', 'x', 'y')


def setup_action(data, status, credential_status, account_artifacts, *,
                 install_id=None, mode='manual', initial_language='cs'):
    """Return the next setup action without acknowledging an installation.

    The caller supplies an installation ID only for a verified installed copy.
    Recovery takes precedence over setup; service modes never open a wizard.
    """
    if mode in ('demo', 'service', 'duplicate'):
        return 'none'
    if mode not in ('manual', 'menu', 'autostart', 'handoff'):
        raise ValueError('Unknown setup mode')
    settings = validate_session_settings(data, status, credential_status,
                                         account_artifacts, initial_language)
    if settings['session_reset_pending']:
        return 'recovery'
    if mode in ('autostart', 'handoff'):
        return 'none'
    pending = (valid_setup_install_id(install_id)
               and install_id != settings.get('setup_install_id'))
    if pending and status == 'ok':
        return 'choose'
    if status == 'missing':
        return 'initial'
    if mode == 'menu':
        return 'preferences'
    if credential_status == 'missing' and not settings['welcome_seen']:
        return 'initial'
    return 'none'


@dataclass(frozen=True)
class PreferenceDraft:
    """Editable preferences only; never carries account or session fields."""

    language: str
    theme: str
    widget_scale: int
    refresh_minutes: int
    hide_widget: bool
    x: int | None
    y: int | None
    autostart: bool | None


def preference_draft(data, *, use_current=True, initial_language='cs',
                     actual_autostart=None):
    """Build a draft; None represents an unknown or unsafe OS state.

    A retained recommendation applies only when the caller has verified that
    no registration exists (False). An unknown state is never treated as off.
    """
    if actual_autostart is not None and type(actual_autostart) is not bool:
        raise ValueError('Invalid startup state')
    settings = validate_settings(data if use_current else {}, 'ok', initial_language)
    startup = actual_autostart
    if not use_current and startup is not None:
        startup = False
    elif use_current and startup is False:
        startup = settings.get('retained_autostart', False)
    return PreferenceDraft(**{key: settings[key] for key in PREFERENCE_KEYS},
                           autostart=startup)
