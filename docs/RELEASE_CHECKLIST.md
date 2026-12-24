# Release gates — 1.1.0 (historical checklist and post-release addendum)

The checkboxes below preserve the maintainer's originally recorded release preparations. They are **not** independent validation of the published executable. The release was publicly published on 24 December 2026; the earlier pending-publication status is superseded by [the addendum](RELEASE_STATUS_1.1.0.md).

## Maintainer-reported checks before publication

- [x] MIT project license, notices and bilingual documentation included in the repository.
- [x] Reference Python pip-audit (maintainer reported no known vulnerabilities in that environment).
- [x] Local automated tests (48 reported assertions).
- [x] Windows build and maintainer acceptance (migration, diagnostics, autostart, uninstall/reinstall, runtime checks).
- [x] Source privacy scan and basic distribution scan (scope in FINAL_ACCEPTANCE.md).
- [x] Installer SHA-256 reported and published.

## Post-release verification status (maintainer evidence versus independent review)

- [x] Public 1.1.0 release exists with seven assets; manifests and metadata agree.
- [x] Four Qt/PySide source archives are listed as downloadable assets with SHA-256 digests; direct hashing of downloaded archive bytes remains unverified.
- [x] Maintainer extracted the installer, inventoried 902 files (66 PE: 3 EXE, 35 DLL, 28 PYD) and calculated SHA-256 for all 66 PE files; see [native provenance](NATIVE_PROVENANCE.md). The per-file checksums are preserved in [the PE manifest](V1.1.0_PE_SHA256SUMS.txt).
- [x] Maintainer verified selected Authenticode chains and selected timestamp chains; scope and CRL/OCSP limitation are documented in [release status](RELEASE_STATUS_1.1.0.md).
- [ ] Complete targeted native advisory/CVE review and independent review of installer inventory (DEP-02 remains open).
- [ ] Verify exact matching LGPL sources/build materials, installed notices and practical DLL/PYD replacement (LIC-01 remains open).
- [ ] Address Chromium sandbox and CLI account-reset findings (SEC-01, SEC-02) in 1.1.1.
- [ ] Run targeted Windows regression tests on the final corrected binaries (TEST-01).
- [ ] Review remaining audit findings and explicitly record closures or justified deferrals.

The independent static audit result is **CONDITIONAL PASS**, not unconditional approval. Historical test reports remain historical evidence, not proof of final-bin equivalence. See [release addendum](RELEASE_STATUS_1.1.0.md).
