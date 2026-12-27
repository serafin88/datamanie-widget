# Datamanie Widget

[Česká verze](README.cs.md)

Unofficial Windows desktop widget for Czech O2 Datamanie 100 GB / 30 days. Email/password login has been tested with one account only. The project is independent of O2 and is not supported or endorsed by O2.

![Light](docs/images/en/widget-light.png) ![Dark](docs/images/en/widget-dark.png)

## Download and installation

**Latest published release: [v1.1.0 (24 December 2026)](https://github.com/serafin88/datamanie-widget/releases/tag/v1.1.0).** Download the Windows installer and verify it against the release's `SHA256SUMS.txt`. The release also includes four Qt/PySide source archives and their checksum manifest.

Requires Windows 10/11 x64, Microsoft Edge and [Microsoft Visual C++ Redistributable x64](https://aka.ms/vc14/vc_redist.x64.exe) version 14.51.36247 or later. Installation of the runtime may require administrator privileges; the per-user widget installer does not bundle it. Enter O2 credentials from the widget's settings menu.

## Security and release status

**Security advisory — 24 December 2026:** An independent *static* audit of v1.1.0 returned **CONDITIONAL PASS** (72/100), with 19 open findings, including one HIGH finding: the Playwright-launched browser lacks an explicitly enabled Chromium sandbox. A separate account-management CLI path can bypass the GUI session reset. Neither finding proves that credentials were compromised. Both are prioritized for v1.1.1; the published v1.1.0 installer has not yet been corrected. Use the GUI for account changes and logout, not the `--setup` or `--clear-credentials` CLI switches. For a security-sensitive installation, consider waiting for the patched version.

The installer is **not digitally signed**. A SHA-256 checksum detects accidental changes but does not authenticate the publisher. Download only from the linked official release; do not disable Windows security protections to install it.

A maintainer-run post-release examination extracted 902 installer files, including 66 PE files (3 EXE, 35 DLL and 28 PYD), and calculated SHA-256 hashes for all 66. Authenticode signature chains were verified for selected Qt, OpenSSL and Node.js components; timestamps were also verified for the OpenSSL and Node.js files. This is additional maintainer evidence, **not an independent audit**. Comprehensive native vulnerability review, exact LGPL source correspondence and practical library replacement remain open; this is **not** a confirmed license violation or a completed binary security audit.

Windows 10/11 functions were tested by the maintainer; these are not independent release-binary tests. Linux is not supported. The O2 web interface may change.

## Development status: v1.1.1

Version 1.1.1 is an unreleased security and stability update.
The Chromium sandbox and account/session reset findings have
been addressed in the development source and verified by the
maintainer. These changes do not modify the published v1.1.0
installer.

Native dependency, license and controlled-build verification
has progressed substantially for v1.1.1. See the audit
documentation for the recorded evidence and remaining
limitations. This is not a new independent security audit or
a comprehensive legal compliance certification.

Final packaged application acceptance and publication
approval remain pending. No v1.1.1 download is offered here.

## Windows prerequisites for v1.1.1

The installer requires Microsoft Edge stable and Microsoft
Visual C++ Redistributable x64 version 14.51.36247 or later.

WebView2, Edge Beta, Dev and Canary are not substitutes.
If Edge is missing, interactive Setup stops and offers the
[official Microsoft Edge download page](https://www.microsoft.com/edge/download).
Silent Setup stops without opening a download page.

The installer checks for the browser executable, not its
health or ability to launch successfully.

## Code signing status

Trusted digital signing of the project-generated application
executables and installer is deferred indefinitely.
The maintainer has accepted this residual distribution risk.

Unsigned executables may trigger SmartScreen warnings or
be rejected by policies requiring trusted publisher signatures.
SHA-256 checksums and build manifests do not authenticate
the publisher.

Download only from the official project release channel.
Do not disable Windows Defender, SmartScreen or other
security protections as an installation workaround.

See [audit documentation](docs/AUDIT.md) and
[known limitations](docs/KNOWN_ISSUES.md).

## Documentation

- [User guide](docs/en/USER_GUIDE.md)
- [Build instructions](docs/BUILD.md)
- [Architecture](docs/ARCHITECTURE.md)
- [Security and vulnerability reporting](SECURITY.md)
- [Release verification and open audit items](docs/RELEASE_STATUS_1.1.0.md)
- [Qt/PySide source archives](docs/QT_SOURCES.md)
- [LGPL library replacement](docs/LGPL_LIBRARY_REPLACEMENT.md)
- [Changelog](CHANGELOG.md)
- [MIT project license](LICENSE)
