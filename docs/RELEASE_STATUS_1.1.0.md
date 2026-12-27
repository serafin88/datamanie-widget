# v1.1.0 — post-release verification addendum (2026-12-24)

This file is a dated status correction, not a rewrite of the historical test reports or an independent certificate.

## Public release facts

- Public release: https://github.com/serafin88/datamanie-widget/releases/tag/v1.1.0 (published 2026-12-24 10:08:07 UTC).
- Git commit: `40d5c9d04819dcbe11c52c6378067a51e04763d9`; annotated unsigned tag: `v1.1.0`.
- Installer: `DatamanieWidget-Setup-1.1.0.exe`, 59,647,221 bytes; GitHub API digest `af01b457dac407dbab184c57a7344d9867e5830e346c74f895e4c2ef7725a2a2`.
- Seven published assets: installer, four Qt/PySide 6.12.1 source archives, `SHA256SUMS.txt`, and `QT-SOURCES-SHA256SUMS.txt`.
- Release metadata and both reconstructed checksum manifests were consistent in the independent audit. **The downloaded installer and archive bytes were not independently verified by that auditor.**

## Maintainer follow-up verification (2026-12-24; not independent)

After the audit, the maintainer downloaded and ran `innoextract` 1.13.0 against the published installer on a local Linux workstation. The extraction inventory reported 902 files: 3 EXE, 35 DLL and 28 PYD files (66 PE files total). SHA-256 was calculated for all 66 PE files. The maintainer subsequently preserved all 66 values in `docs/V1.1.0_PE_SHA256SUMS.txt` (manifest SHA-256 `583009546c0ad68ec9e105b1c2572109d75a4ac0fb5addb22afe1f5fbf697885`); all 66 entries passed `sha256sum -c` against the extracted files. The main application executable `DatamanieWidget.exe` was identified as x86-64 PE32+. Embedded version evidence included Qt 6.12.1, OpenSSL 3.5.10, Node.js 26.15.1, Mesa 11.2.2 and LLVM 3.6.2.

Selected Authenticode checks using `osslsigncode` reported successful signature verification for Qt6Core.dll, Qt6Gui.dll, Qt6Network.dll, Qt6Widgets.dll, opengl32sw.dll and shiboken6.abi3.dll (Qt Company signing chain); libssl-3.dll and libcrypto-3.dll (Python Software Foundation signing chain); and Playwright's `node.exe` (OpenJS Foundation signing chain). Timestamp signatures and chains were also verified for the two OpenSSL DLLs and `node.exe` using the Microsoft Public RSA Timestamping CA 2020 chain. The Microsoft Identity Verification Root CA 2020 and timestamping CA fingerprints were checked against the recorded reference fingerprints.

These are **maintainer-run local checks**, not independent reproduction or certification. The `osslsigncode` timestamp run used `-ignore-crl`; CRL/OCSP revocation status was not checked. Only selected PE signatures were examined; this does not mean all 66 PE files are signed or trusted. A complete targeted CVE/advisory assessment, full native provenance review, independent installer verification and exact LGPL correspondence/practical replacement remain open. DEP-02 and LIC-01 therefore remain open.

## Independent static audit

The independent review of the fixed v1.1.0 source commit on 2026-12-24 rated **CONDITIONAL PASS, 72/100**, with **19 open findings** (0 critical, 1 high, 10 medium, 8 low). It performed partial Python reproductions, not full Windows or release-binary testing.

Priority P0:
- **SEC-01 (HIGH, open):** Playwright defaults to launching Chromium without an explicitly enabled sandbox. Correct with `chromium_sandbox=True` and independently validate the actual Edge sandbox on Windows (headless and visible). No unsafe fallback.
- **SEC-02 (MEDIUM, open):** `--setup` and `--clear-credentials` bypass the GUI session-reset barrier. Do not use these CLI paths for account changes; the v1.1.1 plan is to disable them or implement one safe reset transaction.
- **DEP-02 (MEDIUM, open):** inspect actual installer bytes and inventory native DLL/PYD/EXE files with versions, hashes, licenses and targeted advisories. This is an evidence gap, not evidence of an exploit.
- **LIC-01 (MEDIUM, open):** verify correspondence of shipped LGPL components to offered sources, installed notices and practical replacement. **No license violation was established.**
- **DOC-01 (MEDIUM, in progress):** correct public README, changelog, source-status and release information; do not rewrite historical tag or installer.

Other findings, all initially open: SEC-03, SEC-04; CODE-01 through CODE-06; DEP-01; DIST-01, DIST-02; DOC-02, DOC-03; TEST-01. Closure requires a recorded change and adequate testing. The reference Qt 6.12.1 is within the range of CVE-2026-124650; impact in this widget was not reproduced.

## Maintainer verification versus independent proof

The maintainer reported Windows upgrade, diagnostics, autostart, uninstall/reinstall, and runtime checks. Those are useful acceptance observations, **not** tests executed by the independent auditor on the published installer. The independent audit did not execute real O2 accounts, authenticate the compiled installer, enumerate its native contents, or perform a completed LGPL replacement test.

## End-user caution

The v1.1.0 installer is unsigned and has the P0 issues above. Download from the official release, verify SHA-256, never disable Windows Defender or SmartScreen as an installation workaround, and use only the GUI for changing accounts. A checksum does not authenticate the publisher. For higher-security environments, consider waiting for the patched version.

The planned v1.1.1 release is security/stability only. Signing through a zero-cost application to SignPath Foundation is a separate workstream and must not delay essential fixes. There is no claim that these issues are fixed in the existing 1.1.0 binary.


## Development status update (2026-12-26)

The preceding sections preserve the historical v1.1.0
release and audit findings as recorded on 2026-12-24.

The published v1.1.0 installer has not been modified.
Its historical security advisory remains applicable.

For the unreleased v1.1.1 development source, the
Chromium sandbox and account/session reset findings
have been remediated and verified by the maintainer.

DEP-02 and LIC-01 have been closed with documented
limitations for the v1.1.1 development distribution.
This does not retroactively certify the v1.1.0 binary
or establish comprehensive LGPL compliance.

DIST-01 has been closed with documented limitations.
DIST-03 has been closed following prerequisite
implementation and verification.

DIST-02 has been closed through explicit maintainer
acceptance of residual distribution risk. Trusted
digital signing is deferred indefinitely. The earlier
SignPath proposal is historical: eligibility has not
been established, no application has been submitted,
and no signing deadline or target version is committed.

See [current audit evidence](AUDIT.md),
[known limitations](KNOWN_ISSUES.md) and
[controlled build instructions](BUILD.md).

The historical independent audit rating of 72/100
(CONDITIONAL PASS) remains unchanged. No new independent
audit rating is claimed.

Final packaged application acceptance and publication
approval for v1.1.1 remain pending.
