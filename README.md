# Datamanie Widget

> [!CAUTION]
> **Datamanie Widget is an unofficial application using the My O₂ web interface. Excessive requests or repeated failed login attempts may trigger manual verification (CAPTCHA) or temporarily block access to the My O₂ service, even when using a regular web browser.**

[Česká verze](README.cs.md)

Unofficial Windows desktop widget for Czech O2 Datamanie 100 GB / 30 days. Email/password login has been tested with one account only. The project is independent of O2 and is not supported or endorsed by O2.

![Light](docs/images/en/widget-light.png) ![Dark](docs/images/en/widget-dark.png)

## Download and installation

**Current release: [v1.1.1](https://github.com/serafin88/datamanie-widget/releases/tag/v1.1.1) - security and stability update.**

Download the Windows installer and verify its SHA-256 checksum against the release's `SHA256SUMS.txt`.

Requires:

- Windows 10 or Windows 11 x64.
- Microsoft Edge Stable.
- [Microsoft Visual C++ Redistributable x64](https://aka.ms/vc14/vc_redist.x64.exe) version 14.51.36247 or later.

The widget installer is per-user and does not bundle the Microsoft runtime. Installing the runtime may require administrator privileges.

WebView2, Edge Beta, Dev and Canary are not substitutes. If Edge is missing, interactive Setup stops and offers the [official Microsoft Edge download page](https://www.microsoft.com/edge/download). Silent Setup stops without opening a download page.

The installer checks for the browser executable, not its health or ability to launch successfully.

Enter your O2 credentials from the widget's settings menu.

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
- Linux is not a supported release platform.
- Bit-for-bit build reproducibility has not been established.
- Additional accepted audit limitations are recorded in the project documentation.

See [known issues](docs/KNOWN_ISSUES.md) and the [audit documentation](docs/AUDIT.md).

## Documentation

- [User guide](docs/en/USER_GUIDE.md)
- [Build instructions](docs/BUILD.md)
- [Architecture](docs/ARCHITECTURE.md)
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
