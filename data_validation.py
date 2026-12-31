"""Validate persisted configuration and account data independently of the GUI."""

import json
import re
import math
from datetime import datetime
from pathlib import Path


# Limit automatic refresh frequency to reduce service request volume.
REFRESH_INTERVALS = (15, 30, 60)
DEFAULT_REFRESH_MINUTES = REFRESH_INTERVALS[0]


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



def valid_setup_install_id(value):
    """Accept only the canonical installation identifier format."""
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{32}", value) is not None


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
        ("refresh_minutes", REFRESH_INTERVALS, DEFAULT_REFRESH_MINUTES),
    ):
        value = data.get(key, default)
        result[key] = value if type(value) is int and value in allowed else default
    for key, default, invalid in (
        ("paused", False, True),
        ("diagnostics_enabled", False, False),
        ("welcome_seen", False, False),
        ("hide_widget", False, False),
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
    # Setup metadata is advisory and cannot authorize account access.
    if valid_setup_install_id(data.get("setup_install_id")):
        result["setup_install_id"] = data["setup_install_id"]
    if type(data.get("retained_autostart")) is bool:
        result["retained_autostart"] = data["retained_autostart"]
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
    """Validate account identity and independently available account values."""
    if not isinstance(data, dict):
        return {}

    # Identity and update metadata remain mandatory.
    try:
        updated = data["updated_at"]
        _parse_timestamp(updated)
        ref = data["dashboard_ref"]
        if not isinstance(ref, str) or not re.fullmatch(r"O2PRP[.]TARIFF[.][0-9]+", ref):
            raise ValueError("Invalid subscription reference")
        phone = data.get("phone", "")
        if not isinstance(phone, str) or not (phone == "" or re.fullmatch(r"420[0-9]{9}", phone)):
            raise ValueError("Invalid phone filter")
    except (KeyError, ValueError, TypeError, OverflowError, OSError):
        return {}

    def optional_number(key, allow_string=False):
        """Keep valid zero values distinct from unavailable values."""
        try:
            return _finite_number(data.get(key), allow_string=allow_string)
        except (ValueError, TypeError, OverflowError):
            return None

    def optional_timestamp(value):
        """Discard invalid optional timestamps without rejecting other fields."""
        try:
            return _parse_timestamp(value)
        except (ValueError, TypeError, OverflowError, OSError):
            return None

    total = optional_number("total_gb")
    remaining = optional_number("remaining_gb")
    credit = optional_number("credit", allow_string=True)

    # Monetary balances may be positive, zero or negative.
    # Missing legacy cache fields remain unknown rather than zero.
    bonus_credit = optional_number("bonus_credit", allow_string=True)

    # Preserve the independently reported tile amount without assuming
    # that it represents either standard credit or a combined balance.
    credit_reported = optional_number("credit_reported", allow_string=True)

    if not any(key in data for key in (
            "credit_reported", "bonus_credit", "bonus_credit_expiry_iso")):
        credit_reported = credit
        credit = None

    if total is not None and total <= 0:
        total = None
    if remaining is not None and remaining < 0:
        remaining = None

    # Conflicting allowance values cannot establish a reliable ratio.
    if total is not None and remaining is not None and remaining > total:
        total = remaining = None

    expiry_iso = data.get("expiry_iso")
    expiry = chr(8212)

    if expiry_iso not in (None, ""):
        end = optional_timestamp(expiry_iso)
        if end is not None:
            expiry = end.strftime("%d.%m.%Y")
        else:
            expiry_iso = ""
    else:
        expiry_iso = ""
        # Preserve compatibility with caches containing only a legacy date.
        legacy = data.get("expiry")
        if isinstance(legacy, str):
            try:
                expiry = datetime.strptime(
                    legacy.replace(" ", ""), "%d.%m.%Y"
                ).strftime("%d.%m.%Y")
            except ValueError:
                pass

    credit_expiry_iso = data.get("credit_expiry_iso")
    if optional_timestamp(credit_expiry_iso) is None:
        credit_expiry_iso = None

    # Standard and bonus credit may expire at different times.
    bonus_credit_expiry_iso = data.get("bonus_credit_expiry_iso")
    if optional_timestamp(bonus_credit_expiry_iso) is None:
        bonus_credit_expiry_iso = None

    # Metadata alone does not constitute a successful account update.
    if (all(value is None for value in (
            total, remaining, credit, credit_expiry_iso,
            bonus_credit, bonus_credit_expiry_iso, credit_reported))
            and expiry == chr(8212)):
        return {}

    result = dict(
        total_gb=total,
        remaining_gb=remaining,
        credit=credit,
        expiry=expiry,
        expiry_iso=expiry_iso,
        credit_expiry_iso=credit_expiry_iso,
        credit_reported=credit_reported,
        bonus_credit=bonus_credit,
        bonus_credit_expiry_iso=bonus_credit_expiry_iso,
        updated_at=updated,
        dashboard_ref=ref,
    )
    if phone:
        result["phone"] = phone
    return result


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
