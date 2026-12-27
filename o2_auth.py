"""O2 login helpers. No passwords are written to widget settings or cache."""
from __future__ import annotations

import getpass
import sys
from typing import Optional
from request_budget import RequestBudget, RequestCancelled, RequestDeadlineExceeded
from error_types import ErrorKind, OperationError

SERVICE = 'DatamanieWidget_O2'
ACCOUNT = 'login'
PASSWORD = 'password'


def credential_state() -> str:
    """Distinguish present, missing, partial and unavailable credential states."""
    try:
        import keyring
        email = keyring.get_password(SERVICE, ACCOUNT)
        secret = keyring.get_password(SERVICE, PASSWORD)
    except Exception:
        return "unavailable"
    if email is None and secret is None:
        return "missing"
    if isinstance(email, str) and email.strip() and isinstance(secret, str) and secret:
        return "present"
    return "partial"

def get_credentials() -> Optional[tuple[str, str]]:
    """Return both stored credential fields, or None if retrieval fails or either is empty."""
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
    """Write and read back both credential fields in the OS credential store.

    A failure does not guarantee rollback of an earlier successful write.
    """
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


def is_trusted_origin(url: str, host: str) -> bool:
    """Accept only an exact approved HTTPS origin without userinfo."""
    from urllib.parse import urlsplit
    if host not in ("login-a-moje.o2.cz", "pwsc-a-moje.o2.cz", "api-a-moje.o2.cz"):
        return False
    if not isinstance(url, str) or not url:
        return False
    if any(ord(ch) <= 32 or ord(ch) == 127 for ch in url) or chr(92) in url:
        return False
    try:
        parsed = urlsplit(url)
        return (
            parsed.scheme == "https"
            and parsed.hostname == host
            and parsed.port in (None, 443)
            and parsed.username is None
            and parsed.password is None
            and parsed.netloc.lower() in (host, host + ":443")
        )
    except (ValueError, UnicodeError):
        return False


def require_login_origin(page):
    """Reject credential entry outside the exact approved HTTPS login origin."""
    if not is_trusted_origin(page.url, 'login-a-moje.o2.cz'):
        raise OperationError(ErrorKind.LOGIN_ORIGIN_BLOCKED, 'Nepovolená přihlašovací doména')


def _visible(page, selector: str, budget: RequestBudget):
    """Return the first visible and enabled matching form control."""
    budget.checkpoint()
    try:
        matches = page.locator(selector)
        budget.checkpoint()
        for i in range(min(matches.count(), 5)):
            budget.checkpoint()
            loc = matches.nth(i)
            visible = loc.is_visible()
            budget.checkpoint()
            if visible and loc.is_enabled(timeout=budget.timeout_ms(3000)):
                budget.checkpoint()
                return loc
            budget.checkpoint()
    except (RequestCancelled, RequestDeadlineExceeded):
        raise
    except Exception:
        budget.checkpoint()
        pass
    budget.checkpoint()
    return None


def login_automatically(page, creds: tuple[str, str], *, budget: RequestBudget) -> bool:
    """Attempt the supported O2 form flow using visible controls.

    True means the password field was filled, not that sign-in succeeded.
    The caller must verify the session. Origin checks, cancellation and
    deadline failures may raise. CAPTCHA and MFA are not automated.
    """
    budget.checkpoint()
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
    # Attempt to select both tabs before touching credential fields.
    for tab_text in ('Mám předplacenou kartu', 'E-mailem'):
        try:
            budget.checkpoint()
            tab = page.get_by_text(tab_text, exact=True)
            tab.first.wait_for(state='visible', timeout=budget.timeout_ms(8000))
            budget.checkpoint()
            tab.first.click(timeout=budget.timeout_ms(5000))
            budget.checkpoint()
            budget.wait_ms(350, page.wait_for_timeout)
        except (RequestCancelled, RequestDeadlineExceeded):
            raise
        except Exception:
            budget.checkpoint()
            # A persisted login session or a changed O2 page may omit tabs.
            # The subsequent credential-field checks remain authoritative.
            pass

    filled_email = False
    filled_password = False
    for _ in range(12):
        budget.checkpoint()
        if page.is_closed():
            budget.checkpoint()
            return False
        try:
            page.wait_for_load_state('domcontentloaded', timeout=budget.timeout_ms(3500))
            budget.checkpoint()
        except (RequestCancelled, RequestDeadlineExceeded):
            raise
        except Exception:
            budget.checkpoint()
            pass
        # Password-first screens and two-step e-mail -> password are both supported.
        if not filled_email:
            for sel in username_selectors:
                target = _visible(page, sel, budget)
                if target:
                    budget.checkpoint()
                    require_login_origin(page)
                    target.fill(email, timeout=budget.timeout_ms(3000))
                    budget.checkpoint()
                    filled_email = True
                    break
        if not filled_password:
            for sel in password_selectors:
                target = _visible(page, sel, budget)
                if target:
                    budget.checkpoint()
                    require_login_origin(page)
                    target.fill(password, timeout=budget.timeout_ms(3000))
                    budget.checkpoint()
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
                target = _visible(page, sel, budget)
                if target:
                    budget.checkpoint()
                    require_login_origin(page)
                    try:
                        target.click(timeout=budget.timeout_ms(3000))
                        budget.checkpoint()
                        clicked = True
                        break
                    except (RequestCancelled, RequestDeadlineExceeded):
                        raise
                    except Exception:
                        budget.checkpoint()
                        pass
            if not clicked:
                # If a form exists but no submit button is found, Enter often works.
                target = _visible(page, password_selectors[0], budget) or _visible(page, username_selectors[0], budget)
                if target:
                    budget.checkpoint()
                    require_login_origin(page)
                    target.press('Enter', timeout=budget.timeout_ms(3000))
                    budget.checkpoint()
            # Don't resubmit credentials indefinitely if login fails.
            if filled_password:
                try:
                    page.wait_for_url('**/pwsc-a-moje.o2.cz/**', timeout=budget.timeout_ms(12000))
                    budget.checkpoint()
                except (RequestCancelled, RequestDeadlineExceeded):
                    raise
                except Exception:
                    budget.checkpoint()
                    pass
                budget.checkpoint()
                return True  # Caller validates authentication via actual API result.
        try:
            budget.wait_ms(1500, page.wait_for_timeout)
        except (RequestCancelled, RequestDeadlineExceeded):
            raise
        except Exception:
            budget.checkpoint()
            return False
    budget.checkpoint()
    return False
