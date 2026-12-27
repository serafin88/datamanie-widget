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

def parse_data(data: dict[str, Any]) -> dict:
    """Find a data balance in the traversed JSON containers."""
    if not isinstance(data, dict):
        raise InvalidDataError('API nevrátilo JSON objekt.')
    candidates = []
    billing = None
    for node in _walk_containers(data):
        if 'currentOpenBalance' in node and billing is None:
            billing = node.get('currentOpenBalance')
        if (node.get('balanceElementType') == 'data'
                and node.get('balanceElementUOM') == 'kB'
                and 'grantedAmount' in node and 'availableAmount' in node):
            candidates.append(node)
    if not candidates:
        raise InvalidDataError('O₂ odpověď neobsahuje očekávaný datový balíček.')
    # Prefer the approximately 100 GiB balance; otherwise use the first candidate.
    bal = next((v for v in candidates if abs(float(v['grantedAmount']) - 104857600) < 1), candidates[0])
    total = float(bal['grantedAmount']) / 1048576
    available = float(bal['availableAmount']) / 1048576
    if total <= 0 or not 0 <= available <= total:
        raise InvalidDataError('Neplatné hodnoty datového balíčku.')
    expiry = bal.get('validTo') or ''
    if expiry:
        try:
            expiry = datetime.fromisoformat(expiry).strftime('%d.%m.%Y')
        except ValueError:
            pass
    return {
        'total_gb': total,
        'remaining_gb': available,
        'credit': billing,
        'expiry': expiry or '—',
        'expiry_iso': bal.get('validTo', ''),
        'updated_at': datetime.now().astimezone().isoformat(timespec='seconds'),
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


def parse_candidate(payload: Any, ref: str, *, auto: bool, phone: str) -> dict | None:
    """Select and parse an O2 subscription response.

    payload: decoded, untrusted O2 response.
    ref: subscription reference supplied by the client.
    auto: require the Datamanie tariff when automatic selection is active.
    phone: normalized Czech number, or an empty string to disable filtering.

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
    values = parse_data(payload)
    values['dashboard_ref'] = ref
    if phone:
        values['phone'] = phone
    return values
