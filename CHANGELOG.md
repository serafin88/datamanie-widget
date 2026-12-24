# Changelog

## 1.1.1 — planned security and stability update (unreleased)

- Planned: address independent-audit findings, with priority for Chromium sandboxing and account/session CLI reset safety.
- Planned: targeted native vulnerability review and LGPL correspondence verification; focused regression tests; CI build automation.
- Documentation records the maintainer-run post-release inventory and selected Authenticode/timestamp checks of v1.1.0; these checks do not close DEP-02 or LIC-01.
- No new features. No 1.1.1 security fixes are claimed complete at this stage.

## 1.1.0 — first public release (24 December 2026)

- Public Windows release with installer, checksum files and four Qt/PySide source archives.
- Bilingual widget and installer, shared runtime, localized confirmations and English diagnostics.
- MIT project license, reference dependency lock, automated notice collection and bilingual quick guides.
- Existing TEST9 runtime behavior retained except version label.
- Independent static audit on 24 December 2026: CONDITIONAL PASS (72/100), 19 open findings. See [release status](docs/RELEASE_STATUS_1.1.0.md). This audit does not independently validate the released installer.

## Earlier development history

The following entries describe the state and open gates **at the time of development**, not the current public-release status.

### 1.0.18 — TEST8
- Localized pre-install cancellation and uninstall preference confirmations. Native Windows dialogs may still use the OS language. Windows compilation and interaction tests pending at that stage.

### 1.0.18 — TEST7
- Standardized new diagnostic messages in English; existing log entries are retained.
- Added combined release build and installer distribution checks.
- Retained TEST6 shared runtime and icon.

### 1.0.17 — development
- Added first-run guidance, optional Windows autostart and proportional widget scaling.
- Improved Czech dialogs and error labels; added session-reset failure diagnostics.
- Standardized developer batch scripts and test output in English.
- Fixed widget clipping after dynamic Windows display scaling changes.
- Expanded developer documentation.

Earlier development notes are preserved in [historical Czech documentation](docs/DEVELOPMENT_HISTORY.cs.md). The consolidated RC work required the system MSVC runtime, added About and LGPL notices, flattened the installation layout and provided a library-replacement guide; unresolved audit gates now appear in the release-status addendum.
