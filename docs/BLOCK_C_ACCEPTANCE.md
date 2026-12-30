# Block C - Linux revalidation and four-platform consolidation

Date: 2026-12-30

## Scope

Targeted Linux revalidation following the approved Block B changes.
Historical Linux acceptance, credential lifecycle verification,
authentication audits and previous evidence remain valid within
their original scope.

No production code, test implementation or dependency changes
were required during Block C.

## Final Linux 1.2.0 candidate

- Package: datamanie-widget_1.2.0_amd64.deb
- Architecture: amd64
- Size: 2407880 bytes
- SHA-256: 81c1cefc441db77e6a368863d6c1228b8092db7afe9818b25848eae570b20568
- Source date epoch: 1798502400
- Installed file inventory: 289 regular files
- Package MD5 verification: 289/289 PASS
- Same-environment repeated builds: byte-identical
- Private Playwright payload: 241 files
- Private payload manifest verification: 240/240 PASS
- Retained upstream payload files: 238
- Retained license and notice files: 8

The previous accepted Linux package remains immutable historical
evidence. The new package supersedes it as the current audit
candidate without replacing its historical acceptance records.

## Linux automated regression

- Python: 3.14.4
- Qt platform: xcb
- Unittest modules: 32
- Unittest results: 1439/1439 PASS
- Failures: 0
- Errors: 0
- Skips: 0
- Standalone regression scripts: 5/5 PASS
- Source syntax verification: 65 files PASS
- Security distribution guard scenarios: 13/13 PASS
- Source integrity verification: PASS

The regression includes the shared changes introduced during
Block B. No test portability correction was necessary on Linux.

## Native Linux module identity

The following files matched their recorded historical hashes:

- tray_linux.py
- startup_linux.py
- test_tray_linux.py
- test_startup_linux.py

Result: 4/4 PASS.

Both localized HTML help assets were included at their expected
installed paths and matched their source identities.

Six selected runtime files matched the source and installed
package on both supported Linux desktop environments.

## Packaged Linux acceptance

| Environment | Installation | Integrity | Targeted manual acceptance |
|---|---|---|---|
| Linux Mint 27 Cinnamon X11 amd64 | PASS | PASS | 10/10 PASS |
| Linux Mint 27 Xfce X11 amd64 | PASS | PASS | 10/10 PASS |

Both environments received the same final DEB over an existing
1.2.0 installation.

The targeted acceptance covered:

1. Startup and retained settings.
2. Live account data refresh.
3. Tray hide and restore.
4. Tray context menu.
5. Setup guide and CAPTCHA warning.
6. Local Czech HTML help.
7. English localization and local HTML help.
8. Return to Czech localization.
9. Application exit and tray removal.
10. Restart and retained settings.

Manual results are maintainer-confirmed observations, not
automatically instrumented GUI measurements.

The Xfce acceptance ran in a VirtualBox guest. A temporary
shared-folder visibility problem was resolved without changing
the virtual machine configuration. Its exact cause was not
established.

## Consolidated target-platform acceptance

| Platform | Current candidate | Result |
|---|---|---|
| Windows 11 x64 | Final Windows installer | PASS |
| Windows 10 x64 | Final Windows installer | PASS |
| Linux Mint 27 Cinnamon X11 amd64 | Final Linux DEB | PASS |
| Linux Mint 27 Xfce X11 amd64 | Final Linux DEB | PASS |

Windows installer SHA-256:

    3355a75473e6eddfb3d7f69821f851fdafb5303c5619a56c96f32dd9c81a23b7

Windows build manifest SHA-256:

    f906c8173dc8cc3fc23e6421b07f592b00e0a842b404263caa4adeed369339e4

Windows regression reported 1439 tests, including 1180 passed
executions and 259 skips, with zero failures and errors.
All five standalone regression scripts passed.

See [BLOCK_B_ACCEPTANCE.md](BLOCK_B_ACCEPTANCE.md) for the
Windows acceptance details and verification limitations.

Platform-specific test skips must not be counted as successful
test executions. The platform totals must not be interpreted
as counts of unique permanent test methods.

## Source baseline identity

Before Block C documentation updates, the complete source
inventory matched the Block B closure manifest:

- Expected files: 670
- Actual files: 670
- Missing: 0
- Added: 0
- Changed: 0

Excluded directory names: .git, build, dist, installer-output,
Output and __pycache__.

Original Block B closure manifest SHA-256:

    f339ac00705640db32dcf7e4cf971bd6bc650dfdecfc2899b67e588c7aa4c7b8

Block C source baseline manifest SHA-256:

    33d096b4aca1d3b596452107ad1f505d35511c3204302bcc9753cb6560434879

This comparison establishes file-content identity within the
defined inventory. It does not establish Git history identity,
upstream authenticity or independent clean-clone reproduction.

## Evidence references

Paths relative to development-tests/1.1.2/BLOCK-C:

- C.1/run-20261230-003304
- C.2/build-20261230-003534
- C.3/verify-20261230-003723
- C.4/install-20261230-004025
- C.5/XFCE-EVIDENCE
- C.6/consolidation-R1-20261230-194400
- C.6/source-baseline-20261230-194422

Full Linux regression log SHA-256:

    d4a610d39baca9262b5128dcdc7348af1c08eb9973f6c8273a1aa229f1e57931

Package inventory manifest SHA-256:

    ceee35ac86220e6242ecfb8017c695fde07e8e55e601c35cfeede971f56d292a

Consolidated evidence manifest: 258 files.

BLOCK_C_EVIDENCE_SHA256SUMS SHA-256:

    9200ce2f8940aa3d67eb0c21eefe140f2b28113fb8f3d592be90a37f76806a58

## Verification limitations

- Linux revalidation was targeted, not a repetition of every
  historical manual acceptance scenario.
- Live offline classification was not manually repeated on Linux.
- Clean installation, credential removal and full uninstall
  acceptance were not repeated during Block C.
- Package exclusions and selected runtime identities were checked;
  these checks are not a comprehensive distribution security audit.
- Reproducibility was established in the same Linux build
  environment, not independently across clean hosts.
- Windows byte-identical reproducibility and independent extraction
  of the final installer remain unestablished.
- Independent upstream authenticity and complete binary privacy
  are not established by local checksum verification.
- Existing historical limitations and accepted residual risks remain.
- Documentation updates postdate the accepted binary artifacts.

## Remaining work

Technical revalidation and four-platform acceptance: PASS.

Formal documentation closure and immutable audit snapshot
preparation remain separate completion steps.

Block D must perform the independent security and project
transferability audit, including clean-clone verification.

No new independent audit rating is claimed.

**Release status: HOLD.**
