# Release acceptance — 2026-12-24

User-reported Windows acceptance: About dialog, corrected installation path, old nested directory absent, working widget after upgrade, diagnostic switching, startup after restart, uninstall with retention and reinstall. VM: outdated and missing x64 runtime rejected; official download and installation followed by working widget. These are user tests, not locally executed Windows tests.

Local checks: 48 automated assertions passed; source scan 578 files, six reviewed findings (test fixtures, scanner pattern and keyring label). Distribution ZIP integrity passed, 1,058 entries; no matching MSVC runtime DLLs, private artifact names or exact workstation user path in UTF-8/UTF-16LE member bytes. This is not a full scan of nested compressed executable contents. Installer SHA256 verified separately. No application or installer code changed.

**Historical acceptance record:** The following publication-pending statement describes the pre-release state. Version 1.1.0 was published on 2026-12-24; see [release status](RELEASE_STATUS_1.1.0.md). Exact LGPL source correspondence and replacement testing remain open.

Publication remains pending: verify and make available corresponding Qt/PySide sources and necessary build scripts/patches; see QT_SOURCES.md. Native advisory review is limited, not a guarantee of absence of vulnerabilities. Original CI logs are not independently required. No claim of comprehensive legal or security certification.


## Historical record clarification (2026-12-26)

The preceding acceptance record concerns v1.1.0.
Its publication-pending language is historical and
must not be interpreted as the current release state.

Version 1.1.0 was published on 2026-12-24.
See [historical release status](RELEASE_STATUS_1.1.0.md).

Subsequent v1.1.1 development verification is recorded
in [audit evidence](AUDIT.md) and
[test reports](TEST_REPORT.md).

This historical record does not establish final
acceptance of the v1.1.1 packaged application.

TEST-01 and final publication approval remain pending.
