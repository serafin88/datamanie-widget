# User guide

Run the Windows installer, select a language and enter credentials from the widget menu. Edge must be installed.

Click the gear to refresh, change language, theme, scale (50–200%), interval (5–60 minutes) or Windows autostart. Uninstall through Windows Apps; optionally retain appearance and interval settings. If loading fails, check the connection, Edge and credentials; the unofficial O2 interface may change. Diagnostic mode is available in the menu.


Windows prerequisite: install Microsoft Visual C++ Redistributable x64 (14.51.36247 or newer) from [Microsoft](https://aka.ms/vc14/vc_redist.x64.exe). Its installation may require administrator rights. The widget installer does not bundle it.

## Logout and account privacy

Credentials are stored in the operating system credential store, not in settings.json.

To log out, open the menu using the gear, select logout and confirm removal. If a refresh is in progress, wait for it to finish.

Successful logout removes local credentials, session and account data. Appearance settings and other user preferences are retained. Logout does not revoke all server-side O2 sessions.

If removal fails, further loading is blocked. Try logging out again.

## Diagnostics and data sharing

The browser profile and cache may contain private account or session data.

Do not publish credentials, cookies, HAR files, settings, browser profiles, cache or logs.

Diagnostic error output is sanitized, but older logs are not automatically sanitized retroactively. Review diagnostic material and remove sensitive information before sharing it.

Logs can be cleared through the widget menu. A failure may result in partial deletion. Subsequent writes may create new logs.

Further information: [Security policy](../../SECURITY.md).
