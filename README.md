# Datamanie Widget

> [!CAUTION]
> **Datamanie Widget is an unofficial application using the My O₂ web interface. Excessive requests or repeated failed login attempts may trigger manual verification (CAPTCHA) or temporarily block access to the My O₂ service, even when using a regular web browser.**

[Česká verze](README.cs.md)

Unofficial desktop widget for Czech O2 Datamanie 100 GB / 30 days. Email/password login has been tested with one account only. The project is independent of O2 and is not supported or endorsed by O2.

![Light](docs/images/en/widget-light.png) ![Dark](docs/images/en/widget-dark.png)

## Download and installation

Use the [official releases](https://github.com/serafin88/datamanie-widget/releases)
for version 1.3.0. If that release is not listed, it is not publicly available.
Before installing, compare the SHA-256 digest with the published checksum for the same version and platform.

- **Linux Mint 27 amd64** — for Cinnamon or Xfce on X11, download `datamanie-widget_1.3.0_amd64.deb`.
  From the download directory run `sudo apt install ./datamanie-widget_1.3.0_amd64.deb`.
  See [requirements and installation](docs/en/USER_GUIDE.md#linux).
- **Windows x64** — run `DatamanieWidget-Setup-1.3.0.exe`.

### Windows

Requires:

- Windows 10 or Windows 11 x64.
- Microsoft Edge Stable.
- [Microsoft Visual C++ Redistributable x64](https://aka.ms/vc14/vc_redist.x64.exe) version 14.51.36247 or later.

The widget installer is per-user and does not bundle the Microsoft runtime. Installing the runtime may require administrator privileges.

WebView2, Edge Beta, Dev and Canary are not substitutes. If Edge is missing, interactive Setup stops and offers the [official Microsoft Edge download page](https://www.microsoft.com/edge/download). Silent Setup stops without opening a download page.

The installer checks for the browser executable, not its health or ability to launch successfully.

Enter your O2 credentials from the widget's settings menu.

## Version 1.3.0

Version 1.3.0 is feature-frozen. See [recorded acceptance](docs/FINAL_ACCEPTANCE.md) and the [official releases](https://github.com/serafin88/datamanie-widget/releases) for availability.

The approved target platforms are:

| Platform | Architecture | Desktop environment |
|---|---|---|
| Windows 10 | x64 | Native Windows desktop |
| Windows 11 | x64 | Native Windows desktop |
| Linux Mint 27 | amd64 | Cinnamon X11 |
| Linux Mint 27 | amd64 | Xfce X11 |

New in 1.3.0:

- Initial setup guide and retain/reset choices after installation.
- Updated isolated demo mode with synthetic account data (run the installed widget with `--demo`; see the user guide).
- Single-instance handling and improved startup registration migration.
- Consistent application icons and updated bilingual help.

Earlier development improvements include:

- Notification-area integration.
- Improved automatic startup and uninstallation.
- Improved network failure classification and refresh behavior.
- Improved account validity and credit presentation.
- Improved authentication and credential lifecycle handling.
- Native Linux DEB packaging.

The previous 1.2.0 Windows installer and Linux DEB passed the applicable [technical checks](docs/BLOCK_C_ACCEPTANCE.md)
across the four supported environments. The independent security and
project transferability audit ended incomplete.

### Linux requirements

- Python 3.14 or later.
- System PySide6 / Qt Widgets 6.10.2 or later.
- Python keyring 25 or later, below 27.
- greenlet 3.1.1 or later, below 4.
- Node.js 20 or later.
- System Chromium 159 or later.
- Available and unlocked system Secret Service credential storage.

GNOME Keyring is recommended. Automatic desktop login or fingerprint
authentication may leave the credential store locked.

The Chromium sandbox is mandatory. The application does not provide
an unsandboxed browser or plaintext credential storage fallback.

Other Linux distributions, Wayland, Chromium Snap and RPM packaging
are outside the approved support scope.

Dependency minimums do not guarantee compatibility with every newer
dependency version.

See the [Linux system requirements](packaging/linux/SYSTEM_REQUIREMENTS.md)
for detailed installation, desktop integration and removal requirements.

## Security and stability improvements in v1.1.1

- Explicitly enabled Chromium sandbox for the Playwright browser.
- Improved account and session reset, credential handling and logout.
- Removal of legacy account-management CLI switches.
- Improved request lifecycle, timeout handling and data validation.
- Improved diagnostic logging and privacy safeguards.
- Controlled release build and dependency verification.
- Expanded automated regression coverage and license documentation.

See the [changelog](CHANGELOG.md) for details.

## Audit and acceptance status

The remediation audit for v1.1.1 was formally closed on 27 December 2026.

- Original audit findings: 20/20 closed.
- Final packaged acceptance (TEST-01): 17/17 stages closed with documented limitations.
- Final automated regression: 726 passed, 6 skipped, 0 failed.
- Practical Windows 10 and Windows 11 acceptance completed by the maintainer.

Closure does not mean that every originally proposed test scenario was executed. Accepted limitations remain documented.

This is maintainer verification, not a new independent security audit, a comprehensive native vulnerability assessment or a legal compliance certification.

The historical security advisory and independent static audit of v1.1.0 remain available in the [v1.1.0 release status](docs/RELEASE_STATUS_1.1.0.md). Users of v1.1.0 are encouraged to upgrade.

## Code signing and download safety

The project-generated application executables and installer are **not digitally signed**. Trusted digital signing is deferred indefinitely. The maintainer has accepted this residual distribution risk.

Unsigned executables may trigger SmartScreen warnings or be rejected by policies requiring trusted publisher signatures.

SHA-256 checksums and build manifests verify integrity but do not authenticate the publisher.

Download only from the official project release channel. Do not disable Windows Defender, SmartScreen or other security protections as an installation workaround.

## Known limitations

- Email/password login has been tested with one O2 account.
- The O2 web interface may change.
- Two DEB builds were byte-identical in the same environment. Windows and cross-environment reproducibility remain unverified.
- Additional accepted audit limitations are recorded in the project documentation.

See [known issues](docs/KNOWN_ISSUES.md) and the [audit documentation](docs/AUDIT.md).

## Documentation

- [User guide](docs/en/USER_GUIDE.md)
- [Build instructions](docs/BUILD.md)
- [Architecture](docs/ARCHITECTURE.md)
- [Linux system requirements](packaging/linux/SYSTEM_REQUIREMENTS.md)
- [Linux distribution policy](packaging/linux/DISTRIBUTION_POLICY.md)
- [Linux payload verification](packaging/linux/PAYLOAD_VERIFICATION.md)
- [Linux third-party notices](packaging/linux/THIRD_PARTY_NOTICES_LINUX.md)
- [Security and vulnerability reporting](SECURITY.md)
- [Audit documentation](docs/AUDIT.md)
- [Test report](docs/TEST_REPORT.md)
- [Release review](docs/RELEASE_REVIEW.md)
- [Historical v1.1.0 release status](docs/RELEASE_STATUS_1.1.0.md)
- [Qt/PySide source archives](docs/QT_SOURCES.md)
- [LGPL library replacement](docs/LGPL_LIBRARY_REPLACEMENT.md)
- [Third-party notices](THIRD_PARTY_NOTICES.md)
- [Known issues](docs/KNOWN_ISSUES.md)
- [Roadmap](docs/ROADMAP.md)
- [Changelog](CHANGELOG.md)
- [MIT project license](LICENSE)
