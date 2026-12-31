"""Optimistic setup transaction. No credential writes or network activity."""
from dataclasses import dataclass, replace
import json
import os
from pathlib import Path
import tempfile

from data_validation import (read_json_object, validate_session_settings,
                             validate_session_write, validate_settings,
                             valid_setup_install_id)
from setup_flow import PREFERENCE_KEYS, PreferenceDraft


class Conflict(RuntimeError):
    """The dialog no longer represents current state."""


class StartupFailure(RuntimeError):
    """The original registration is still intact."""


class PartialChange(RuntimeError):
    """Registration or configuration needs manual verification."""


@dataclass(frozen=True)
class Snapshot:
    """Compare exact profile bytes, account state and OS observations across the dialog."""
    raw: bytes | None
    status: str
    saved: dict
    credentials: str
    artifacts: bool
    installation: str | None
    startup: tuple | None  # None unavailable, () absent, otherwise exact managed entry


def raw_config(path):
    """Capture exact configuration bytes for optimistic conflict detection."""
    if path.is_symlink():
        raise Conflict()
    try:
        return path.read_bytes()
    except FileNotFoundError:
        return None


def snapshot(path, credentials, artifacts, installation, startup):
    """Capture an optimistic snapshot; reject observably invalid or changing configuration bytes."""
    # Reject observable changes while parsing the configuration snapshot.
    raw = raw_config(path)
    saved, status = read_json_object(path)
    if raw != raw_config(path) or status == 'invalid':
        raise Conflict()
    return Snapshot(raw, status, saved, credentials, artifacts, installation, startup)


def candidate(before, active, draft):
    """Merge validated preferences without replacing account or security state."""
    allowed, reason = validate_session_write(
        active, before.saved, before.status, before.credentials, before.artifacts)
    if not allowed:
        raise Conflict(reason)
    if not isinstance(draft, PreferenceDraft):
        raise ValueError('Missing draft')
    edits = {key: getattr(draft, key) for key in PREFERENCE_KEYS}
    checked = validate_settings(edits, 'ok')
    if any(type(value) is not type(checked[key]) or value != checked[key]
           for key, value in edits.items()):
        raise ValueError('Invalid draft')
    if draft.autostart is not None and (
            type(draft.autostart) is not bool or before.startup is None):
        raise ValueError('Unsafe startup change')
    result = validate_session_settings(before.saved, before.status,
                                       before.credentials, before.artifacts)
    result.update(edits, welcome_seen=True)
    if valid_setup_install_id(before.installation):
        result['setup_install_id'] = before.installation
    result.pop('retained_autostart', None)
    return result


def commit(path, before, active, draft, inspect, change):
    """Caller owns the instance lock. Recheck both resources before publication."""
    result = candidate(before, active, draft)
    payload = json.dumps(result, ensure_ascii=False, indent=2,
                         allow_nan=False).encode('utf-8')
    if inspect() != before:
        raise Conflict()
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(dir=path.parent, prefix='.setup-')
    temp = Path(name)
    changed = False
    published = False
    try:
        with os.fdopen(fd, 'wb') as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        if inspect() != before:
            raise Conflict()
        # Publish the OS registration first; acknowledge the installation only
        # after the configuration is successfully replaced. This is not a CAS.
        expected = before
        if draft.autostart is not None and draft.autostart != bool(before.startup):
            after = change(before.startup, draft.autostart)
            changed = True
            expected = replace(before, startup=after)
        if inspect() != expected:
            raise Conflict()
        temp.replace(path)
        published = True
        if raw_config(path) != payload:
            raise PartialChange()
        return result
    except Exception:
        # Roll back only while the original configuration remains observable.
        # A concurrent change or failed rollback requires manual verification.
        if changed and not published:
            try:
                if raw_config(path) != before.raw:
                    raise PartialChange()
                change(after, bool(before.startup), restore=before.startup)
            except Exception as error:
                raise PartialChange() from error
        raise
    finally:
        try:
            temp.unlink(missing_ok=True)
        except OSError as error:
            raise PartialChange() from error
