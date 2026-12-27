"""Validate persisted configuration and account data independently of the GUI."""

import json
import re
import math
from datetime import datetime
from pathlib import Path


def _unique_object(pairs):
    # Duplicate keys must not silently override security-sensitive settings.
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON key")
        result[key] = value
    return result


def _reject_constant(value):
    # NaN and Infinity are not valid JSON numbers.
    raise ValueError("Invalid JSON constant")


def read_json_object(path: Path) -> tuple[dict, str]:
    """Distinguish missing files from invalid or unreadable configuration."""
    try:
        data = json.loads(
            path.read_text(encoding="utf-8"),
            object_pairs_hook=_unique_object,
            parse_constant=_reject_constant,
        )
    except FileNotFoundError:
        return {}, "missing"
    except (OSError, ValueError, RecursionError):
        return {}, "invalid"
    if not isinstance(data, dict):
        return {}, "invalid"
    return data, "ok"



def validate_settings(data: dict, status: str, initial_language: str = "cs") -> dict:
    """Normalize settings without independently authorizing account access."""
    # Invalid account selectors or reset flags must never enable an old session.
    blocked = status not in ("ok", "missing") or not isinstance(data, dict)
    if not isinstance(data, dict):
        data = {}
    result = {}
    language = data.get("language", initial_language)
    result["language"] = language if language in ("cs", "en") else "cs"
    theme = data.get("theme", "light")
    result["theme"] = theme if theme in ("light", "dark") else "light"
    for key, allowed, default in (
        ("widget_scale", (50, 75, 100, 125, 150, 175, 200), 100),
        ("refresh_minutes", (5, 10, 15, 30, 60), 15),
    ):
        value = data.get(key, default)
        result[key] = value if type(value) is int and value in allowed else default
    for key, default, invalid in (
        ("paused", False, True),
        ("diagnostics_enabled", False, False),
        ("welcome_seen", False, False),
    ):
        value = data.get(key, default)
        result[key] = value if type(value) is bool else invalid
    # Restore coordinates only as a complete pair of signed Qt integers.
    x, y = data.get("x"), data.get("y")
    if all(type(v) is int and -(2**31) <= v < 2**31 for v in (x, y)):
        result.update(x=x, y=y)
    else:
        result.update(x=None, y=None)
    pending = data.get("session_reset_pending", False)
    blocked = blocked or type(pending) is not bool or pending is True
    ref = data.get("dashboard_ref", "auto")
    if not isinstance(ref, str) or not (ref == "auto" or re.fullmatch(r"O2PRP[.]TARIFF[.][0-9]+", ref)):
        blocked = True
        ref = "auto"
    phone = data.get("phone", "")
    if not isinstance(phone, str) or not (phone == "" or re.fullmatch(r"420[0-9]{9}", phone)):
        blocked = True
        phone = ""
    result.update(dashboard_ref=ref, phone=phone, session_reset_pending=blocked)
    return result



SESSION_BLOCK_REASONS = frozenset((
    "config_missing", "config_invalid", "config_incomplete",
    "selector_invalid", "credentials_partial", "credentials_unavailable",
    "orphaned_session", "reset_pending", "reset_flag_invalid",
    "config_write_failed", "selection_changed",
))


def validate_session_settings(data, status, credential_status, account_artifacts, initial_language="cs"):
    """Validate session eligibility and preserve a language-independent block reason."""
    result = validate_settings(data, status, initial_language)
    reason = None
    source = data if isinstance(data, dict) else {}
    pending = source.get("session_reset_pending", False)
    previous = source.get("session_block_reason")
    has_account = credential_status != "missing" or account_artifacts
    if status not in ("ok", "missing") or not isinstance(data, dict):
        reason = "config_invalid"
    elif type(pending) is not bool:
        reason = "reset_flag_invalid"
    elif pending:
        reason = previous if isinstance(previous, str) and previous in SESSION_BLOCK_REASONS else "reset_pending"
    elif status == "missing" and has_account:
        reason = "config_missing"
    elif result["session_reset_pending"]:
        reason = "selector_invalid"
    elif credential_status == "partial":
        reason = "credentials_partial"
    elif credential_status not in ("missing", "present"):
        reason = "credentials_unavailable"
    elif has_account and not all(k in source for k in ("dashboard_ref", "phone")):
        reason = "config_incomplete"
    elif credential_status == "missing" and account_artifacts:
        reason = "orphaned_session"
    result["session_reset_pending"] = reason is not None
    result["session_block_reason"] = reason or ""
    return result

def _finite_number(value, allow_string=False):
    # Reject booleans, non-numeric containers and floating-point overflow.
    if type(value) not in (int, float) and not (allow_string and isinstance(value, str)):
        raise ValueError("Invalid numeric type")
    try:
        result = float(value)
    except (ValueError, OverflowError) as exc:
        raise ValueError("Invalid numeric value") from exc
    if not math.isfinite(result):
        raise ValueError("Non-finite numeric value")
    return result


def _parse_timestamp(value):
    if not isinstance(value, str) or "T" not in value:
        raise ValueError("Invalid timestamp")
    stamp = datetime.fromisoformat(value)
    # Verify that conversion to local time is representable on the host.
    stamp.astimezone()
    return stamp


def validate_account_data(data):
    """Validate a complete account record independently of session eligibility."""
    # Reject the complete record rather than displaying partially trusted account data.
    if not isinstance(data, dict):
        return {}
    try:
        total = _finite_number(data["total_gb"])
        remaining = _finite_number(data["remaining_gb"])
        if not total > 0 or not 0 <= remaining <= total:
            raise ValueError("Invalid allowance")
        credit = data.get("credit")
        if credit is not None:
            credit = _finite_number(credit, allow_string=True)
        updated = data["updated_at"]
        _parse_timestamp(updated)
        ref = data["dashboard_ref"]
        if not isinstance(ref, str) or not re.fullmatch(r"O2PRP[.]TARIFF[.][0-9]+", ref):
            raise ValueError("Invalid subscription reference")
        phone = data.get("phone", "")
        if not isinstance(phone, str) or not (phone == "" or re.fullmatch(r"420[0-9]{9}", phone)):
            raise ValueError("Invalid phone filter")
        expiry_iso = data.get("expiry_iso")
        expiry = data.get("expiry")
        if expiry_iso not in (None, ""):
            end = _parse_timestamp(expiry_iso)
            expiry = end.strftime("%d.%m.%Y")
        elif expiry in (None, "", chr(8212)):
            expiry_iso = ""
            expiry = chr(8212)
        else:
            if not isinstance(expiry, str):
                raise ValueError("Invalid expiry date")
            expiry = datetime.strptime(expiry.replace(" ", ""), "%d.%m.%Y").strftime("%d.%m.%Y")
            expiry_iso = ""
        result = dict(total_gb=total, remaining_gb=remaining, credit=credit,
                      expiry=expiry, expiry_iso=expiry_iso, updated_at=updated, dashboard_ref=ref)
        if phone:
            result["phone"] = phone
        return result
    except (KeyError, ValueError, TypeError, OverflowError, OSError):
        return {}

def validate_refresh_session(active, saved, status, credential_status, account_artifacts):
    'Evaluate refresh eligibility without adopting externally modified account settings.'
    # An existing in-memory barrier must never be cleared by a disk read.
    if active.get('session_reset_pending', False) is not False:
        reason = active.get('session_block_reason')
        return 'blocked', reason if isinstance(reason, str) and reason in SESSION_BLOCK_REASONS else 'reset_pending'
    checked = validate_session_settings(saved, status, credential_status, account_artifacts)
    if checked['session_reset_pending']:
        return 'blocked', checked['session_block_reason']
    # A refresh must retain the account selection established by the application.
    for key in ('dashboard_ref', 'phone'):
        if checked[key] != active.get(key):
            return 'blocked', 'selection_changed'
    if credential_status == 'missing':
        return 'unconfigured', ''
    return 'ready', ''

def validate_session_write(active, saved, status, credential_status, account_artifacts):
    'Authorize ordinary settings writes without bypassing account validation.'
    # Refresh and persistence must enforce the same account identity and barrier.
    state, reason = validate_refresh_session(active, saved, status, credential_status, account_artifacts)
    # A clean unconfigured account may still persist ordinary preferences.
    return state in ('ready', 'unconfigured'), reason
