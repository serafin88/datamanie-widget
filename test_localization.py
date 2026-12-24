"""Dependency-free checks for presentation formats and language switching."""
from datetime import datetime
from translations import set_language, display_number, display_date, display_credit, display_percent, tr
stamp = datetime(2027, 1, 19, 0, 17)
for lang, expected in [('cs', ('98,59', '19.01.2027', '19. 01. 2027 00:17', '760 Kč', '— Kč', '98,59 %', 'Motiv')), ('en', ('98.59', '2027-01-19', '2027-01-19 00:17', '760 CZK', '— CZK', '98.59%', 'Theme')), ('cs', ('98,59', '19.01.2027', '19. 01. 2027 00:17', '760 Kč', '— Kč', '98,59 %', 'Motiv'))]:
    set_language(lang)
    assert (display_number(98.59), display_date(stamp), display_date(stamp, True), display_credit(760), display_credit(None), display_percent(98.59), tr('Motiv')) == expected
print('OK: 21 localization checks passed')
