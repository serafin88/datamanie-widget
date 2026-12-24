"""Dependency-free tests for UI error labels; run with: py test_error_labels.py"""
import ast
import re
from pathlib import Path

source = ast.parse((Path(__file__).parent / 'app.py').read_text(encoding='utf-8'))
names = {'classify_error', 'safe_error_detail'}
functions = [node for node in source.body if isinstance(node, ast.FunctionDef) and node.name in names]
module = ast.Module(body=functions, type_ignores=[])
ns = {'re': re}
exec(compile(module, '<error-labels>', 'exec'), ns)
classify = ns['classify_error']
sanitize = ns['safe_error_detail']

samples = {
    'Číslo nenalezeno: balíček neexistuje': 'Číslo nenalezeno',
    'Datamanie nenalezena': 'Datamanie nenalezena',
    'Chybí přihlášení: nastav údaje': 'Chybí přihlášení',
    'Přihlášení odmítnuto': 'Chybné přihlášení',
    'HTTP 401: relace vypršela': 'Přihlášení vypršelo',
    'HTTP 403': 'Přístup zamítnut',
    'net::ERR_INTERNET_DISCONNECTED': 'Bez připojení',
    'HTTP 503: server O2 neodpovídá': 'O₂ nedostupné',
    'Timeout 45000 ms exceeded': 'Časový limit',
    'O₂ odpověď neobsahuje očekávaný datový balíček': 'Chyba dat O₂',
    'Nepodařilo se spustit Edge': 'Chyba prohlížeče',
    'Neznámá chyba xyz': 'Jiná chyba',
}
for message, label in samples.items():
    result, _ = classify(message)
    assert result == label, (message, result, label)
assert 'abc@example.com' not in sanitize('URL https://example.com/?token=SECRET email abc@example.com tel 777123456')
assert '777123456' not in sanitize('tel 777123456')
assert 'https://' not in sanitize('https://example.com/?cookie=test')
print(f'OK: {len(samples)} error categories and diagnostic sanitization checks passed')

# Unknown content must never be copied into diagnostics.
for message in ('Authorization: Bearer SECRET', 'password=secret with spaces',
                'ICCID=12345678901234567890', '', '\n', 'arbitrary SECRET'):
    assert sanitize(message) == 'other', message
assert sanitize('HTTP 401') == 'session_expired'
print('OK: 7 additional safe diagnostic checks passed')
