"""O2 login helpers. No passwords are written to widget settings or cache."""
from __future__ import annotations

import getpass
import sys
from typing import Optional

SERVICE = 'DatamanieWidget_O2'
ACCOUNT = 'login'
PASSWORD = 'password'


def get_credentials() -> Optional[tuple[str, str]]:
    """Read both credential fields from the operating system credential store."""
    try:
        import keyring
        email = keyring.get_password(SERVICE, ACCOUNT)
        secret = keyring.get_password(SERVICE, PASSWORD)
        if email and secret:
            return email, secret
    except Exception:
        pass
    return None


def save_credentials(email: str, password: str) -> None:
    """Save both fields in the OS credential store, never in settings.json."""
    import keyring
    if not email.strip() or not password:
        raise ValueError('E-mail a heslo nesmí být prázdné.')
    keyring.set_password(SERVICE, ACCOUNT, email.strip())
    keyring.set_password(SERVICE, PASSWORD, password)
    if (keyring.get_password(SERVICE, PASSWORD) != password or
            keyring.get_password(SERVICE, ACCOUNT) != email.strip()):
        raise RuntimeError('Systémové úložiště nepotvrdilo uložení hesla.')


def configure_credentials() -> None:
    """Prompt locally for credentials and store them securely."""
    try:
        import keyring
        from keyring.errors import KeyringError
    except ImportError as exc:
        raise RuntimeError('Nainstaluj požadavky: pip install -r requirements.txt') from exc
    print('Credentials are stored in the system credential store (Windows Credential Manager / Linux Secret Service).')
    print('Enter your email and password only in this local terminal. Do not send them anywhere.')
    email = input('My O2 email: ').strip()
    if not email:
        raise ValueError('E-mail nesmí být prázdný.')
    password = getpass.getpass('My O2 password (hidden): ')
    if not password:
        raise ValueError('Heslo nesmí být prázdné.')
    try:
        save_credentials(email, password)
    except Exception as exc:
        raise RuntimeError('Heslo se nepodařilo bezpečně uložit. Na Linuxu ověř funkční keyring. Nepoužívej plaintext fallback.') from exc
    print('Credentials saved in the system credential store.')


def clear_credentials() -> None:
    """Remove both credential fields and verify their absence."""
    import keyring
    for item in (ACCOUNT, PASSWORD):
        if keyring.get_password(SERVICE, item) is not None:
            keyring.delete_password(SERVICE, item)
    if any(keyring.get_password(SERVICE, item) is not None for item in (ACCOUNT, PASSWORD)):
        raise RuntimeError('Odstranění údajů nebylo potvrzeno.')
    print('Stored widget credentials were removed from the system credential store.')


def require_login_origin(page):
    """Reject credential entry outside the exact approved HTTPS login origin."""
    from urllib.parse import urlsplit
    u = urlsplit(page.url)
    if (u.scheme, u.hostname, u.port, u.username, u.password) not in (
        ('https', 'login-a-moje.o2.cz', None, None, None),
        ('https', 'login-a-moje.o2.cz', 443, None, None)):
        raise RuntimeError('Nepovolená přihlašovací doména')


def _visible(page, selector: str):
    """Return the first visible and enabled matching form control."""
    try:
        matches = page.locator(selector)
        for i in range(min(matches.count(), 5)):
            loc = matches.nth(i)
            if loc.is_visible() and loc.is_enabled():
                return loc
    except Exception:
        pass
    return None


def login_automatically(page, creds: tuple[str, str]) -> bool:
    """Best-effort flow; not tied to undocumented O2 DOM selectors.

    Returns False if O2 changes the form, or asks for an extra verification.
    Does not attempt to bypass CAPTCHA or MFA.
    """
    email, password = creds
    username_selectors = (
        'input[type="email"]',
        'input[autocomplete="username"]',
        'input[name="username"]',
        'input[name="email"]',
        'input[id*="email" i]',
        'input[id*="login" i]',
    )
    password_selectors = (
        'input[type="password"]',
        'input[autocomplete="current-password"]',
    )
    # O2 login defaults to contract services. Datamanie is a prepaid card,
    # and its e-mail login is a second choice on the prepaid screen.
    # Select both tabs before touching any credential fields.
    for tab_text in ('Mám předplacenou kartu', 'E-mailem'):
        try:
            tab = page.get_by_text(tab_text, exact=True)
            tab.first.wait_for(state='visible', timeout=8000)
            tab.first.click(timeout=5000)
            page.wait_for_timeout(350)
        except Exception:
            # A persisted login session or a changed O2 page may omit tabs.
            # The subsequent credential-field checks remain authoritative.
            pass

    filled_email = False
    filled_password = False
    for _ in range(12):
        if page.is_closed():
            return False
        try:
            page.wait_for_load_state('domcontentloaded', timeout=3500)
        except Exception:
            pass
        # Password-first screens and two-step e-mail -> password are both supported.
        if not filled_email:
            for sel in username_selectors:
                target = _visible(page, sel)
                if target:
                    require_login_origin(page)
                    target.fill(email, timeout=3000)
                    filled_email = True
                    break
        if not filled_password:
            for sel in password_selectors:
                target = _visible(page, sel)
                if target:
                    require_login_origin(page)
                    target.fill(password, timeout=3000)
                    filled_password = True
                    break
        if filled_email or filled_password:
            buttons = [
                'button[type="submit"]',
                'input[type="submit"]',
                'button:has-text("Přihlásit")',
                'button:has-text("Pokračovat")',
                'button:has-text("Continue")',
                'button:has-text("Sign in")',
                'button:has-text("Log in")',
            ]
            clicked = False
            for sel in buttons:
                target = _visible(page, sel)
                if target:
                    require_login_origin(page)
                    try:
                        target.click(timeout=3000)
                        clicked = True
                        break
                    except Exception:
                        pass
            if not clicked:
                # If a form exists but no submit button is found, Enter often works.
                target = _visible(page, password_selectors[0]) or _visible(page, username_selectors[0])
                if target:
                    require_login_origin(page)
                    target.press('Enter')
            # Don't resubmit credentials indefinitely if login fails.
            if filled_password:
                try:
                    page.wait_for_url('**/pwsc-a-moje.o2.cz/**', timeout=12000)
                except Exception:
                    pass
                return True  # Caller validates authentication via actual API result.
        try:
            page.wait_for_timeout(1500)
        except Exception:
            return False
    return False
