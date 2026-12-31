# User guide

This guide covers version 1.3.0 for Windows and Linux Mint. Check the [official releases](https://github.com/serafin88/datamanie-widget/releases) for package availability.

## Supported environments

- Windows 10 and Windows 11 x64.
- Linux Mint 27 Cinnamon X11, amd64.
- Linux Mint 27 Xfce X11, amd64.

Other Linux distributions, Wayland and Chromium Snap
are outside the supported target scope.

## Installation

### Windows

Install Microsoft Edge Stable and Microsoft Visual C++
Redistributable x64 (14.51.36247 or newer) from
[Microsoft](https://aka.ms/vc14/vc_redist.x64.exe).

The Microsoft runtime installation may require administrator
rights. The widget installer does not bundle it.

Run the widget installer and select a language.

The interactive installation wizard includes a
**Security notice** page explaining the unsigned distribution
status, possible Windows security warnings and the purpose
and limitations of SHA-256 checksums.

Read the notice before continuing with installation.

Windows may display its own security warning before the
installer starts. The installer's information page does not
replace Windows security checks or override security policies.

Configure automatic startup in the widget’s setup wizard after installation.

The project-generated Windows executables and installer
are not digitally signed. Verify the release checksums.
Do not disable Windows Defender, SmartScreen or other
security protections to install the application.

### Linux

Use the native amd64 DEB package intended for Linux Mint 27.

Verify the package checksum against trusted project evidence
before installation.

Install the verified package through the system package manager.
APT can resolve the declared dependencies.

The application requires system Python, Qt, Node.js and
Chromium, together with an available system credential store.

See the complete
[Linux system requirements](../../packaging/linux/SYSTEM_REQUIREMENTS.md).

GNOME Keyring is recommended. Automatic desktop login or
fingerprint authentication may leave the keyring locked.
Unlock it when requested by the desktop environment.

Do not run the widget as root.

If migrating from a development installation, disable its
automatic startup before installing the native package.

## First launch and account configuration

### Important notice

Datamanie Widget is an unofficial application that uses the My O₂ web interface. Excessive requests or repeated unsuccessful login attempts may trigger manual verification (CAPTCHA) or temporarily block access to the My O₂ service, even when using a regular web browser.

### Initial widget setup

After a clean installation, launch the widget from the application menu. The setup guide opens automatically on manual launch.

1. Select the language, appearance, size (50–200%) and refresh interval (15, 30 or 60 minutes). Defaults are light appearance, 100% size and 15 minutes.
2. Optionally enable automatic startup on login or hiding the widget on startup. Both are off for a clean installation. Hiding requires a working notification area and a configured account. A previous position can be retained only if one exists.
3. Select **Next**, read the notice and choose **Save settings**. Use **Back** to edit your choices. Changes are saved only on confirmation.
4. If sign-in is not configured, a separate dialog offers sign-in setup or **Later**. Sign-in is not required to save preferences.

Cancelling clean initial setup exits the application without saving preferences; the guide opens again on the next manual launch.

### Upgrades and reinstalls

After installation, upgrade or same-version reinstall, a manual launch with valid existing settings offers **Use current settings** (the default) or **Set up the widget again**. The latter loads default preferences, not a new account. Both allow edits before saving. Your connected account and sign-in details remain unchanged.

Cancelling preserves existing preferences; pending post-installation setup is offered again on the next manual launch. If automatic startup launched the widget, the guide does not open automatically. Use **Application settings → Finish setup…**. After completion, ordinary launches do not repeat the guide.

A repeated manual launch of the running widget displays a notification rather than opening another instance. A duplicate automatic launch exits silently. Demo mode uses a separate instance scope.

### Running the setup guide again

Edit preferences at any time through **Application settings → Setup guide…**. Cancelling an ordinary manual edit does not trigger the guide on the next launch. The guide is unavailable in demo mode.

If the account session is blocked, follow the recovery instructions before using the setup guide. If a refresh is running, the guide waits for the worker to finish. If automatic startup cannot be verified, its checkbox is unavailable. A failed startup change may offer to save the other preferences only; if partial changes are reported, inspect both the saved settings and the actual startup entry before retrying.

### Account configuration

Use the gear menu and select:

**Account and service > Set email / password…**

Enter the email address and password of your My O2 account.

The application is intended for prepaid Datamanie 100 GB
with a 30-day package period. Email/password authentication
has been tested with one account.

If necessary, use **Phone number filter…** to select a
specific Czech telephone number.

An empty filter removes the telephone number restriction.
Use **Rediscover Datamanie** to repeat service discovery.

Wait for the current update to finish before changing
account settings.

### Integrated user help

The Help action in the widget menu opens the local user guide in the default web browser, using the application language. The guide can be read offline and is also available in demo mode.

### Demo mode

To try the widget without an account, run `datamanie-widget --demo` in a Linux terminal, or run `.\DatamanieWidget.exe --demo` from the Windows installation folder. Demo uses sample data and a temporary profile separate from the real account. It makes no account network requests.

## Widget controls

Open the main menu using the gear icon.

Available controls include:

- Refresh: request an immediate update.
- Refresh interval: 15, 30 or 60 minutes (default: 15 minutes).
- Pause updates / Resume updates: control automatic loading.
- Theme: select light or dark appearance.
- Widget size: 50, 75, 100, 125, 150, 175 or 200%.
- Language: select Czech or English.
- Account and service: manage credentials and service selection.
- Application settings: manage startup and open the settings folder.
- Diagnostics: access diagnostic functions.
- About: display application information.
- Exit: close the application.

Some actions depend on the current application state
and operating system.

## Notification area

The notification-area icon provides access to the widget
while its main window is hidden.

Use the notification-area menu to hide or show the widget.
The Hide widget preference controls persistent visibility.

Hiding the widget does not sign out or terminate the application.

Use **Exit** when the application must be closed completely,
particularly before uninstallation.

On Linux, notification-area activation is supported within
the approved Cinnamon and Xfce X11 environments.
Window focus remains subject to the window manager.

## Automatic startup

Open Application settings and use
**Start automatically at login** when available.

The application uses the current user's native startup
mechanism on Windows or Linux.

If the startup status cannot be verified, resolve the
reported problem rather than manually creating duplicate
startup entries.

## Account information

The widget displays available package usage, remaining data,
renewal information and credit information.

Standard and bonus credit may be shown separately when
the corresponding balances are available.

An asterisk next to a reported credit amount indicates
that the credit breakdown is unavailable.

Missing information must not be interpreted as a zero balance.

Average daily usage refers to the current 30-day period.
Previously retrieved information may remain visible after
a failed update. Check the update status and timestamp.

## Troubleshooting

| Status or problem | Recommended action |
|---|---|
| Offline | Check the internet connection. |
| O2 unavailable or timeout | Try updating later. |
| Number not found | Check the telephone number filter. |
| Datamanie not found | Check the active package in My O2. |
| Sign-in failed | Check the email address and password. |
| Credential store unavailable | Restore access to the system credential store. |
| Browser error | Check the supported browser installation and profile access. |
| Verification required | Use the visible-browser test in Diagnostics. |
| Access blocked | Wait before attempting another update. |
| Login rejected | Check account access in My O2. |
| Session blocked | Follow the displayed recovery instructions. |

O2 may require manual verification in the browser.

Use **Diagnostics > Test with visible browser** when
the application recommends this procedure.

Automatic updates may be suspended after authentication
protection events. Follow the displayed instructions.

Do not bypass browser sandboxing, remote authentication
protection or operating system credential storage.

The unofficial O2 interface may change without notice.

## Uninstallation

### Windows

Close the widget using Exit.

Uninstall Datamanie Widget through Windows installed apps
or its registered uninstaller.

The interactive uninstaller offers the option to retain
widget settings for a future installation.

Both choices remove local credentials, sessions, cached account data and managed automatic startup. Retention preserves language, theme, scale, refresh interval, visibility, a valid position and a verified startup recommendation. The startup entry is removed; the wizard can offer the recommendation after reinstalling.

If cleanup fails, close the widget and retry uninstallation.

### Linux

Close the widget using Exit and unlock the system keyring.

Open **Uninstall Datamanie Widget** from the application menu,
or run the following command as the current desktop user:

    datamanie-widget --uninstall

The confirmation dialog offers:

- Keep settings.
- Remove everything.
- Cancel.

Both removal choices delete stored credentials, browser
sessions, cached account data and managed automatic startup.

You can keep language, theme, scale, refresh interval, visibility, a valid position and a verified startup preference. Uninstall removes the startup entry. You can enable it again when saving preferences after reinstalling.

After successful user-data cleanup, a system terminal opens
for confirmation of package removal through APT.

Administrator authorization may be required for package removal.

**Cancelling package removal in the terminal does not restore
user data that has already been deleted.**

If cleanup fails, package removal is not started.
Some user data may already have been deleted.

If the keyring is locked, unlock it and retry.

Direct APT removal or purging does not perform the
application's user-data cleanup procedure.

The graphical procedure cleans only the current user's data.

Further information:
[Linux system requirements](../../packaging/linux/SYSTEM_REQUIREMENTS.md).

#### System dependencies

Uninstalling Datamanie Widget does not automatically
remove system dependencies, even when complete removal
is selected.

Python, Qt, Chromium, Node.js and other system packages
may also be used by other applications.

The uninstallation mechanism therefore uses the
`--no-auto-remove` option.

To inspect automatically installed packages that the
system no longer requires, run a simulation:

    apt-get -s autoremove

This command does not remove any packages.

If you have carefully reviewed the list and wish to
remove the proposed packages, you may run:

    sudo apt autoremove

**Warning:** This command applies to all unnecessary
automatically installed packages on the system, not
only to Datamanie Widget dependencies.

If you are unsure, leave the system packages installed.
Removing them is not required for successful widget
uninstallation.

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
