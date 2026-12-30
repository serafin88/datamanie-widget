"""Interpret O2 response data without browser or GUI dependencies."""
from __future__ import annotations

import re
from datetime import datetime
from typing import Any
from error_types import InvalidDataError

def _walk_containers(value, depth=0):
    """Walk JSON containers through depth 24 without logging or persistence."""
    if depth > 24:
        return
    if isinstance(value, dict):
        yield value
        for child in value.values():
            if isinstance(child, (dict, list)):
                yield from _walk_containers(child, depth + 1)
    elif isinstance(value, list):
        for child in value:
            if isinstance(child, (dict, list)):
                yield from _walk_containers(child, depth + 1)

def response_shape(data: Any) -> str:
    """Safe diagnostic: schema names and counts only; NEVER values or URLs."""
    if not isinstance(data, (dict, list)):
        return 'unexpected response type'
    nodes = list(_walk_containers(data))
    names = ('dashboardProducts', 'consumptionInfo',
             'coreProductConsumptionInfo', 'consumptionBalances',
             'balances', 'availableAmount', 'billingInfo')
    counts = {name: sum(name in node for node in nodes) for name in names}
    top = ','.join(name for name in names if name in data) if isinstance(data, dict) else 'list'
    return 'root keys=[' + top + '], occurrences=' + str(counts)

def parse_data(data: dict[str, Any], *, allow_empty: bool = False) -> dict:
    """Extract independently available values from a subscription response.

    Empty intermediate records are permitted only when explicitly
    requested for subsequent credit enrichment and final validation.
    """
    from math import isfinite

    if not isinstance(data, dict):
        raise InvalidDataError("Invalid API response object")

    def optional_number(value):
        """Reject invalid numbers while preserving valid zero values."""
        if type(value) not in (int, float, str):
            return None
        try:
            result = float(value)
            return result if isfinite(result) else None
        except (ValueError, TypeError, OverflowError):
            return None

    candidates = []
    billing = None

    for node in _walk_containers(data):
        if "currentOpenBalance" in node and billing is None:
            billing = optional_number(node.get("currentOpenBalance"))

        if (node.get("balanceElementType") == "data"
                and node.get("balanceElementUOM") == "kB"):
            candidates.append(node)

    total = available = None
    expiry = chr(8212)
    expiry_iso = ""

    if candidates:
        # Prefer the expected 100 GiB package without mixing balance records.
        preferred = []
        for candidate in candidates:
            granted = optional_number(candidate.get("grantedAmount"))
            if granted is not None and abs(granted - 104857600) < 1:
                preferred.append(candidate)

        bal = preferred[0] if preferred else candidates[0]
        granted = optional_number(bal.get("grantedAmount"))
        remaining = optional_number(bal.get("availableAmount"))

        if granted is not None and granted > 0:
            total = granted / 1048576
        if remaining is not None and remaining >= 0:
            available = remaining / 1048576

        # Do not present inconsistent allowance values as reliable data.
        if total is not None and available is not None and available > total:
            total = available = None

        raw_expiry = bal.get("validTo")
        if isinstance(raw_expiry, str) and "T" in raw_expiry:
            try:
                stamp = datetime.fromisoformat(raw_expiry)
                stamp.astimezone()
                expiry = stamp.strftime("%d.%m.%Y")
                expiry_iso = raw_expiry
            except (ValueError, TypeError, OverflowError, OSError):
                pass

    # Strict callers must reject records without usable account values.
    # Enrichment callers must validate the completed record before use.
    if (not allow_empty
            and all(value is None for value in (total, available, billing))
            and not expiry_iso):
        raise InvalidDataError("No usable account values")

    return {
        "total_gb": total,
        "remaining_gb": available,
        "credit": billing,
        "expiry": expiry,
        "expiry_iso": expiry_iso,
        "updated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
    }


def discover_refs(payload: Any) -> list[str]:
    """Find service refs in O2's dashboard listing (no raw values are logged)."""
    refs = []
    for node in _walk_containers(payload):
        for field in ('dashboardProductRefNo', 'productRefNo'):
            ref = node.get(field)
            if (isinstance(ref, str)
                    and re.fullmatch(r'O2PRP\.TARIFF\.[0-9]+', ref)
                    and ref not in refs):
                refs.append(ref)
    return refs

def normalize_phone(value: str) -> str:
    """Normalize digits and require nine digits or a 420-prefixed twelve-digit number."""
    digits = re.sub(r'\D', '', value or '')
    if len(digits) == 9:
        digits = '420' + digits
    if len(digits) != 12 or not digits.startswith('420'):
        raise ValueError('Zadej české telefonní číslo (9 číslic nebo +420…).')
    return digits

def phone_numbers(payload: Any) -> set[str]:
    """Search the API response for subscriber phone identifiers."""
    found = set()
    for node in _walk_containers(payload):
        for field in ('displayIdentifier', 'mainIdentifier', 'msisdn'):
            raw = node.get(field)
            if not isinstance(raw, str):
                continue
            try:
                found.add(normalize_phone(raw))
            except ValueError:
                pass
    return found

def is_datamanie(payload: Any) -> bool:
    """Look for a recognized Datamanie marker in the traversed objects.

    Balance selection is handled separately by parse_data.
    """
    return any(str(node.get('productCode', '')) == '-1900182'
               or node.get('displayName') == 'Balíček 100 GB dat'
               for node in _walk_containers(payload))


def parse_candidate(payload: Any, ref: str, *, auto: bool, phone: str,
                    allow_empty: bool = False) -> dict | None:
    """Select and parse an O2 subscription response.

    payload: decoded, untrusted O2 response.
    ref: subscription reference supplied by the client.
    auto: require the Datamanie tariff when automatic selection is active.
    phone: normalized Czech number, or an empty string to disable filtering.
    allow_empty: permit an intermediate record for credit enrichment only.
    This option never bypasses tariff or phone identity checks.

    Return None only for an evidenced tariff or phone mismatch.
    Missing or malformed selection evidence raises InvalidDataError.
    Otherwise return parse_data
    fields plus dashboard_ref and, when requested, phone. Parsing exceptions
    propagate unchanged. The result remains subject to validate_account_data
    before application use or persistence. No network or storage access.
    """
    if auto and not is_datamanie(payload):
        # Absence of the target marker alone does not establish a mismatch.
        if not isinstance(payload, dict):
            raise InvalidDataError("Invalid subscription response")
        codes = [node.get("productCode") for node in _walk_containers(payload) if "productCode" in node]
        if not codes or any(not (type(code) is int or (type(code) is str and re.fullmatch(r"-?[0-9]+", code))) for code in codes):
            raise InvalidDataError("Missing or invalid product identity")
        if phone and not phone_numbers(payload):
            raise InvalidDataError("Missing or invalid phone identity")
        return None
    if phone:
        numbers = phone_numbers(payload)
        # A matched number is required: don't silently pick another SIM.
        if not numbers:
            raise InvalidDataError("Missing or invalid phone identity")
        if phone not in numbers:
            return None
    # Preserve the default parser call for existing strict callers.
    values = (parse_data(payload, allow_empty=True)
              if allow_empty else parse_data(payload))
    values['dashboard_ref'] = ref
    if phone:
        values['phone'] = phone
    return values

def _account_rows(payload, key):
    """Read only the expected API collection, never unrelated nested objects."""
    if not isinstance(payload, dict):
        return []
    rows = payload.get(key)
    return rows if isinstance(rows, list) else []


def resolve_credit_account(customers, products, dashboard_ref):
    """Resolve the selected subscription to one verified prepaid account.

    Account identifiers are temporary association metadata. Callers must
    not persist them or include them in diagnostic output.
    """
    keys = ("cuRefNo", "caRefNo", "suRefNo")
    known_customers = set()

    for payload in customers:
        for row in _account_rows(payload, "customerList"):
            if not isinstance(row, dict):
                continue
            ref = row.get("cuRefNo")
            if (row.get("customerMasterSource") == "O2PRP"
                    and isinstance(ref, str) and ref.strip()):
                known_customers.add(ref)

    matches = set()

    for payload in products:
        for row in _account_rows(payload, "dashboardProductList"):
            if not isinstance(row, dict):
                continue
            if row.get("dashboardProductRefNo") != dashboard_ref:
                continue
            if row.get("customerMasterSource") != "O2PRP":
                return None

            identity = tuple(row.get(key) for key in keys)
            if not all(isinstance(value, str) and value.strip()
                       for value in identity):
                return None
            matches.add(identity)

    # Repeated identical responses are harmless. Conflicting identities
    # must never be resolved by selecting the first available record.
    if len(matches) != 1:
        return None

    identity = next(iter(matches))
    if identity[0] not in known_customers:
        return None

    return identity


def parse_credit_balances(payload, identity):
    """Extract standard and bonus credit from one verified prepaid account.

    Validate each balance and expiry independently. Missing or ambiguous
    values remain unknown; a genuine zero balance remains valid.
    Never return account association identifiers.
    """
    from math import isfinite

    result = {
        "credit": None,
        "credit_expiry_iso": None,
        "bonus_credit": None,
        "bonus_credit_expiry_iso": None,
    }

    if not isinstance(payload, list) or identity is None:
        return result

    keys = ("cuRefNo", "caRefNo", "suRefNo")
    matches = [
        row for row in payload
        if isinstance(row, dict)
        and row.get("customerMasterSource") == "O2PRP"
        and tuple(row.get(key) for key in keys) == identity
    ]

    # Never combine balances from different or ambiguous subscriptions.
    if len(matches) != 1:
        return result

    balances = matches[0].get("monetaryBalances")
    if not isinstance(balances, list):
        return result

    def read_balance(kind):
        """Read one unambiguous monetary balance in Czech crowns."""
        rows = [
            row for row in balances
            if isinstance(row, dict)
            and row.get("monetaryBalanceType") == kind
        ]
        if len(rows) != 1 or rows[0].get("currency") != "CZK":
            return None, None

        row = rows[0]
        amount = row.get("balance")
        expiry = row.get("expiryDate")

        # Validate amounts independently of their expiry timestamps.
        if type(amount) in (int, float, str):
            try:
                amount = float(amount)
                if not isfinite(amount):
                    amount = None
            except (ValueError, TypeError, OverflowError):
                amount = None
        else:
            amount = None

        # Preserve the API timezone and reject ambiguous local timestamps.
        if isinstance(expiry, str) and "T" in expiry:
            try:
                stamp = datetime.fromisoformat(expiry)
                if stamp.utcoffset() is None:
                    expiry = None
                else:
                    stamp.astimezone()
            except (ValueError, TypeError, OverflowError, OSError):
                expiry = None
        else:
            expiry = None

        return amount, expiry

    result["credit"], result["credit_expiry_iso"] = read_balance(
        "PRP_STANDARD"
    )
    result["bonus_credit"], result["bonus_credit_expiry_iso"] = read_balance(
        "PRP_BONUS"
    )

    return result


def parse_credit_expiry(payload, identity):
    """Preserve the standard credit expiry interface for existing callers."""
    return parse_credit_balances(payload, identity)["credit_expiry_iso"]
