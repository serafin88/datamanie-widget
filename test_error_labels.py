"""Dependency-free tests for UI error labels; run with: py test_error_labels.py"""
import ast
import re
from error_types import ErrorKind, OperationError, error_kind
from request_budget import RequestDeadlineExceeded
from o2_client import TransientRequestError
from pathlib import Path

source = ast.parse((Path(__file__).parent / 'app.py').read_text(encoding='utf-8'))
names = {'classify_error', 'safe_error_detail'}
functions = [node for node in source.body if isinstance(node, ast.FunctionDef) and node.name in names]
module = ast.Module(body=functions, type_ignores=[])
ns = dict(re=re, ErrorKind=ErrorKind, error_kind=error_kind, RequestDeadlineExceeded=RequestDeadlineExceeded, TransientRequestError=TransientRequestError)
exec(compile(module, '<error-labels>', 'exec'), ns)
classify = ns['classify_error']
sanitize = ns['safe_error_detail']

samples = {
    'phone_not_found': '\u010c\xedslo nenalezeno',
    'product_not_found': 'Datamanie nenalezena',
    'missing_credentials': 'Chyb\xed p\u0159ihl\xe1\u0161en\xed',
    'login_rejected': 'P\u0159ihl\xe1\u0161en\xed odm\xedtnuto',
    'captcha_required': 'Vy\u017eadov\xe1no ov\u011b\u0159en\xed',
    'request_blocked': 'P\u0159\xedstup zablokov\xe1n',
    'session_expired': 'P\u0159ihl\xe1\u0161en\xed vypr\u0161elo',
    'access_denied': 'P\u0159\xedstup zam\xedtnut',
    'network_offline': 'Bez p\u0159ipojen\xed',
    'server_unavailable': 'O\u2082 nedostupn\xe9',
    'timeout': '\u010casov\xfd limit',
    'invalid_data': 'Chyba dat O\u2082',
    'browser_error': 'Chyba prohl\xed\u017ee\u010de',
    'other': 'Jin\xe1 chyba',
}
for message, label in samples.items():
    result, category = classify(message)
    assert category == message, (message, category)
    assert result == label, (message, result, label)
assert 'abc@example.com' not in sanitize('URL https://example.com/?token=SECRET email abc@example.com tel 777123456')
assert '777123456' not in sanitize('tel 777123456')
assert 'https://' not in sanitize('https://example.com/?cookie=test')
print(f'OK: {len(samples)} error categories and diagnostic sanitization checks passed')

# Unknown content must never be copied into diagnostics.
for message in ('Authorization: Bearer SECRET', 'password=secret with spaces',
                'ICCID=12345678901234567890', '', '\n', 'arbitrary SECRET'):
    assert sanitize(message) == 'other', message
assert sanitize(OperationError(ErrorKind.SESSION_EXPIRED, 'HTTP 401')) == 'session_expired'
assert sanitize(RuntimeError('HTTP 401')) == 'other'
print('OK: 7 additional safe diagnostic checks passed')
