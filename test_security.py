from types import SimpleNamespace
from o2_auth import require_login_origin
for url in ('https://login-a-moje.o2.cz/a', 'https://login-a-moje.o2.cz:443/'):
    require_login_origin(SimpleNamespace(url=url))
for url in ('http://login-a-moje.o2.cz/', 'https://login-a-moje.o2.cz.evil.example/', 'https://login-a-moje.o2.cz@evil.example/', 'https://login-a-moje.o2.cz:444/', 'https://pwsc-a-moje.o2.cz/', 'https://evil.example/?login-a-moje.o2.cz'):
    try:
        require_login_origin(SimpleNamespace(url=url))
    except RuntimeError:
        continue
    raise AssertionError(url)
print('OK: 8 origin checks passed')
