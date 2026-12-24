# Architecture

`app.py` owns the PySide6 UI, refresh and age timers, cached values, settings, single-instance lock and FetchThread. The worker uses Playwright with installed Edge and a persistent browser profile. Responses from the O2 self-service API are inspected for subscription references; candidate data is validated against automatic tariff detection and the optional independent phone filter. The UI receives results via thread signals. The browser worker is not destroyed while still running.

`o2_auth.py` handles OS keyring credentials and DOM-based login. Credential entry requires the exact approved HTTPS login origin. Session reset blocks loading until local cleanup succeeds. No plaintext credential fallback is intended.

Windows state is under `%APPDATA%/DatamanieWidget`: settings.json, last_data.json, browser-profile, diagnostic.log and crash.log. Linux has a separate configuration directory but is not validated. Autostart uses the current user's Run registry entry and the normal executable. Dynamic Windows DPI handling is described in DPI_WORKAROUND.md.
