"""Presentation-only translations; Czech is the source language."""
from translations_en import EN

_language = "cs"

def set_language(code):
    global _language
    _language = code if code in ("cs", "en") else "cs"

def translate(text, language):
    """Translate locally without changing the active application language."""
    return EN.get(text, text) if language == "en" else text


def tr(text):
    return translate(text, _language)


def display_number(value, decimals=2):
    """Use a decimal point in English and a comma in Czech."""
    result = f"{value:.{decimals}f}"
    return result if _language == "en" else result.replace(".", ",")

def display_date(value, timestamp=False):
    """Use unambiguous ISO dates in English; preserve Czech presentation."""
    if _language == "en":
        return value.strftime("%Y-%m-%d %H:%M" if timestamp else "%Y-%m-%d")
    return value.strftime("%d. %m. %Y %H:%M" if timestamp else "%d.%m.%Y")

def display_credit(value):
    """Keep the currency in Czech crowns; only localize its notation."""
    amount = "—" if value is None else display_number(float(value), 0)
    return f"{amount} CZK" if _language == "en" else f"{amount} Kč"

def display_percent(value):
    """Apply language-specific spacing before the percent sign."""
    return display_number(value) + ("%" if _language == "en" else " %")

_SESSION_BLOCK_MESSAGES = {
    'config_missing': ('Chybí nastavení účtu', 'Znovu nastavte přihlášení nebo se odhlaste.'),
    'config_invalid': ('Poškozené nastavení', 'Soubor nastavení je poškozený nebo nečitelný. Znovu nastavte přihlášení nebo se odhlaste.'),
    'config_incomplete': ('Neúplné nastavení', 'Znovu nastavte přihlášení nebo se odhlaste.'),
    'selector_invalid': ('Neplatný výběr služby', 'Znovu nastavte přihlášení a výběr služby.'),
    'credentials_partial': ('Neúplné přihlašovací údaje', 'Zkuste nastavit přihlašovací údaje znovu.'),
    'credentials_unavailable': ('Nedostupné úložiště hesel', 'Obnovte dostupnost systémového úložiště hesel. Poté znovu nastavte přihlášení nebo se odhlaste.'),
    'orphaned_session': ('Pozůstatky předchozí relace', 'Dokončete odhlášení.'),
    'reset_pending': ('Nedokončený reset relace', 'Opakujte změnu přihlášení nebo odhlášení.'),
    'reset_flag_invalid': ('Neplatný stav relace', 'Znovu nastavte přihlášení nebo se odhlaste.'),
    'config_write_failed': ('Nelze uložit nastavení', 'Ověřte oprávnění k zápisu a dostupnost úložiště. Pokud je relace blokována, znovu nastavte přihlášení nebo se odhlaste.'),
    'selection_changed': ('Změněný výběr služby', 'Nastavení služby bylo změněno mimo widget. Znovu nastavte přihlášení.'),
    'fallback': ('Relace blokována', 'Znovu nastavte přihlášení nebo se odhlaste.'),
}


def session_block_message(reason):
    """Return a localized block reason and recovery hint."""
    key = reason if isinstance(reason, str) else None
    label, hint = _SESSION_BLOCK_MESSAGES.get(key, _SESSION_BLOCK_MESSAGES["fallback"])
    return tr(label), tr(hint)


def display_credit_balances(credit=None, bonus=None, reported=None):
    """Format independently verified balances and mark fallback amounts."""
    def amount(value):
        if value is None:
            return "\u2014"
        return display_number(float(value), 0).replace("-", "\u2212")

    fallback = credit is None and bonus is None and reported is not None

    if fallback:
        text = amount(reported)
    elif bonus == 0 or (credit is None and bonus is None):
        text = amount(credit)
    else:
        text = amount(credit) + " | " + amount(bonus)

    text = f"CZK {text}" if _language == "en" else f"{text} K\u010d"
    return text + ("*" if fallback else "")
