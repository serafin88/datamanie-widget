# Release gates — 1.1.0 (historical checklist and post-release addendum)

The checkboxes below preserve the maintainer's originally recorded release preparations. They are **not** independent validation of the published executable. The release was publicly published on 24 December 2026; the earlier pending-publication status is superseded by [the addendum](RELEASE_STATUS_1.1.0.md).

## Maintainer-reported checks before publication

- [x] MIT project license, notices and bilingual documentation included in the repository.
- [x] Reference Python pip-audit (maintainer reported no known vulnerabilities in that environment).
- [x] Local automated tests (48 reported assertions).
- [x] Windows build and maintainer acceptance (migration, diagnostics, autostart, uninstall/reinstall, runtime checks).
- [x] Source privacy scan and basic distribution scan (scope in FINAL_ACCEPTANCE.md).
- [x] Installer SHA-256 reported and published.

## Independently verified and open after publication

- [x] Public 1.1.0 release exists with seven assets; manifests and metadata agree.
- [x] Four Qt/PySide source archives are listed as downloadable assets with SHA-256 digests.
- [ ] Verify the actual downloaded installer bytes and final native dependency inventory (DEP-02).
- [ ] Verify exact matching LGPL sources/build materials, installed notices and practical DLL/PYD replacement (LIC-01).
- [ ] Address Chromium sandbox and CLI account-reset findings (SEC-01, SEC-02) in 1.1.1.
- [ ] Run targeted Windows regression tests on the final corrected binaries (TEST-01).
- [ ] Review remaining audit findings and explicitly record closures or justified deferrals.

The independent static audit result is **CONDITIONAL PASS**, not unconditional approval. Historical test reports remain historical evidence, not proof of final-bin equivalence. See [release addendum](RELEASE_STATUS_1.1.0.md).
