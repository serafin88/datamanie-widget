# Qt / PySide6 6.12.1 source publication

The [v1.1.0 public release](https://github.com/serafin88/datamanie-widget/releases/tag/v1.1.0) includes four Qt/PySide source archives and `QT-SOURCES-SHA256SUMS.txt`. The archive names and checksums below match the release API metadata and the repository's [checksum manifest](QT_SOURCE_SHA256SUMS.txt). **Direct hashing of downloaded archive bytes and exact correspondence with the shipped libraries remain unverified.** These archives should not be described as absent or awaiting publication.

| Archive | SHA-256 |
|---|---|
| pyside-setup-everywhere-src-6.12.1.tar.xz | `0aa1cc6fccad1a3d326c01a793597d2c7cc9c81a9da2c2dd37e5d0bab04f2300` |
| qtbase-everywhere-src-6.12.1.tar.xz | `cd837bb9fd631e20439a04eaa0c2f252f19ad92fdf5adf10229d0fbc2fab2d53` |
| qtimageformats-everywhere-src-6.12.1.tar.xz | `20a40732228cf0734c5b2335d4a816c1cab97dcdcc6d13073c0b1065e1c6c608` |
| qtsvg-everywhere-src-6.12.1.tar.xz | `6a7157a9a0556a129ae6582c7fbe57a0d6c0b83083cfcbd38d5d4a93b30c46e1` |

For original upstream locations and upstream build references see the independent audit and [LGPL replacement instructions](LGPL_LIBRARY_REPLACEMENT.md). The remaining LIC-01 checks cover the actual DLL/PYD inventory, any required patches/build scripts, matching sources, installed notices and a practical replacement test. Neither presence of assets nor matching metadata alone proves full LGPL compliance.

## Maintainer verification (2026-12-24)

| Verification | Result |
|---|---|
| Local source archives against GitHub release metadata | 4/4 MATCH |
| Local source archives against official Qt SHA-256 files | 4/4 MATCH |
| Downloaded reference wheels against PyPI metadata | 4/4 MATCH |
| Installed DLL/PYD files against verified PyPI wheels | 34/34 MATCH |
| Installed package RECORD entries | 3849/3849 MATCH; 53 unhashed |

All 32 distributed PySide6 binaries matched PySide6-Essentials 6.12.1. Both Shiboken6 binaries matched Shiboken6 6.12.1. Reference wheels were downloaded from PyPI without installation.

The four verified source archives contain CMake configuration, dependency declarations and upstream CI build instructions. No independent rebuild was performed.

Remaining limitations: exact upstream build configuration and software renderer provenance are not fully established. Practical compatible-library replacement and final distribution verification remain pending. These results do not constitute a complete LGPL compliance determination.


## Development verification update (2026-12-26)

The initial statement concerning unverified archive
bytes describes the original independent audit.
The subsequent maintainer verification recorded above
established matching SHA-256 values for all four local
source archives against the recorded GitHub release
metadata and official Qt checksum references.

The original archive names and checksum values remain
unchanged.

For v1.1.1, the DEP-02 and LIC-01 workstreams have been
closed with documented limitations following native
dependency, source, notice and replacement verification.

See [native provenance](NATIVE_PROVENANCE.md),
[LGPL replacement instructions](LGPL_LIBRARY_REPLACEMENT.md)
and [audit evidence](AUDIT.md) for the applicable scope.

These maintainer checks do not establish an independent
rebuild, exact upstream compiler configuration or
comprehensive legal compliance certification.

The four source archives remain associated with the
published v1.1.0 release. Their availability does not
establish publication of v1.1.1.

Final release-specific source and artifact binding
remains pending for v1.1.1.
