"""Presentation-only translations; Czech is the source language."""
from translations_en import EN

_language = "cs"

def set_language(code):
    global _language
    _language = code if code in ("cs", "en") else "cs"

def tr(text):
    return EN.get(text, text) if _language == "en" else text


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
