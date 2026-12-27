# Third-party notices — 1.1.1 release candidate

The MIT license applies to original project code only. Third-party components retain their own terms. See the installed `licenses/` directory and Playwright's original notices under `_internal/playwright/driver/`.

| Component | Reference version | Terms |
|---|---|---|
| Qt / PySide6 / shiboken6 | 6.12.1 | LGPL-3.0 option for applicable modules |
| Python | 3.15.3 | PSF and bundled notices |
| OpenSSL | 3.5.10 | Apache-2.0 |
| Playwright | 1.66.1 | Apache-2.0 |
| Node.js | 26.15.1 | MIT and bundled third-party notices |
| Mesa / LLVM software OpenGL renderer | 11.2.2 / 3.6.2 (historical v1.1.0) | Excluded from the 1.1.1 release candidate; historical notices retained in the repository |
| Microsoft VC++ runtime | 14.44.35211.0 / 14.51.36247.0 | System prerequisite; standalone runtime DLLs are excluded by the reference build |
| greenlet | 3.5.6 | MIT and PSF-2.0 |
| keyring and jaraco dependencies, more-itertools | See lock | MIT |
| pywin32-ctypes | 0.2.3 | BSD-3-Clause |
| PyInstaller | 6.22.3 | GPL with bootloader exception |
| Community runtime hooks | 2026.11 | Apache-2.0 |

Qt libraries are intended to remain separate DLL/PYD/plugin files under `_internal/PySide6`. The application imposes no known runtime check prohibiting compatible library modifications. See [LGPL library replacement](docs/LGPL_LIBRARY_REPLACEMENT.md). Actual end-user replacement has not been tested.

**Sources are publicly available:** Four Qt/PySide source archives, their checksum manifest and installer checksums were attached to the [v1.1.0 release](https://github.com/serafin88/datamanie-widget/releases/tag/v1.1.0). Their exact correspondence to the actual release DLL/PYD files, any additional required build materials, completeness of installed license notices and effective replacement remain **open under LIC-01**, not a confirmed violation and not yet a completed compliance verification. The maintainer has since extracted the installer, inventoried 902 files (including 66 PE files) and hashed all 66 PE files; selected Authenticode and timestamp checks are documented in [native provenance](docs/NATIVE_PROVENANCE.md). This maintainer evidence does not complete the targeted advisory review or independent DEP-02 assessment, which remains open.

Native notices from referenced source archives are collected into `licenses/native/`; their presence alone does not establish exact component provenance. Historical v1.1.0 renderer attribution: https://doc.qt.io/qt-6/qt-attribution-llvmpipe.html. Its applicable notices remain preserved in the repository. See [native provenance](docs/NATIVE_PROVENANCE.md).

This document describes source/repository evidence, **not an independent examination of the published EXE**.

## Version 1.1.1 maintainer verification (2026-12-24)

All 34 installed Qt/PySide6/Shiboken6 DLL and PYD files matched the SHA-256 hashes of the local PySide6 6.12.1 and Shiboken6 6.12.1 reference packages. Verification against the four installed package RECORD manifests checked 3,849 hashed entries without errors; 53 entries had no recorded hash.

The four reference wheels were additionally verified against PyPI SHA-256 metadata, and the four local Qt/PySide source archives matched official Qt SHA-256 files. These checks do not establish complete corresponding-source verification or independently reproduce the upstream build.

See [Qt source archives](docs/QT_SOURCES.md), [source SHA-256 checksums](docs/QT_SOURCE_SHA256SUMS.txt) and [library replacement instructions](docs/LGPL_LIBRARY_REPLACEMENT.md). The historical 1.1.0 evidence remains applicable only to that release. Practical replacement and final 1.1.1 distribution verification remain pending.

## Software OpenGL renderer removal (2026-12-24)

The application uses Qt Widgets with raster painting. The optional opengl32sw.dll (20,639,544 bytes) is excluded from the 1.1.1 release candidate by the PyInstaller spec and a recursive distribution guard.

Both packaged executable variants passed demo tests on Windows 11, including QT_OPENGL=software, and Windows 10 under VMware with VMware 3D acceleration disabled. These tests do not establish operation on every physical GPU-less system or actual OpenGL context creation.

The license collector excludes the historical Mesa 11.2.2 and LLVM 3.6.2 renderer notice directories. The installer replaces the old bundled runtime and removes these two obsolete notice directories during upgrades. Final installer and installed-distribution verification remain pending.

## Qt Network distribution exclusion (2026-12-26)

The 1.1.1 build configuration excludes QtNetwork.pyd, Qt6Network.dll,
qtuiotouchplugin.dll, qnetworklistmanager.dll, qcertonlybackend.dll,
qopensslbackend.dll and qschannelbackend.dll. The existing software
OpenGL renderer exclusion remains in force.

The application uses Playwright for O2 communication. Qt/PySide6 remains
at 6.12.1. OpenSSL and other native dependencies used outside Qt Network
are not removed by this change.

The exclusion was verified in a clean experimental build. Final installer
contents, installed notices, source correspondence and LGPL replacement
remain unverified. Historical notices and source archives are retained.
DEP-02 and LIC-01 remain OPEN.

## Tomli license collection correction (2026-12-26)

Tomli 2.5.0 is distributed under the MIT license. Four native
tomli modules were identified in the experimental distribution.
The previous collector omitted tomli from its package list.

The corrected collector includes tomli and preserves its original
license under `licenses/tomli/licenses/LICENSE`. An isolated
collection run verified the exact license SHA-256:

`34b59b39e7ba577a1d86924218c71229b163d3bf3903aec784299f725c89d324`

The collector produced 566 additional files, bringing the isolated
distribution from 322 to 888 files. All original 322 files were
preserved. Notice directories for 18 packages were populated.
Historical Mesa and LLVM renderer notices remained excluded.

Six pywin32 notice candidates were reconciled as identical copies.
Two remaining notices concern ISAPI and MAPI-specific components.
Their relevant native modules were not identified in the experimental
inventory; complete frozen-module scope has not been established.

Package-level license mapping does not establish complete embedded
library attribution, LGPL source correspondence or final installed
notice completeness. DEP-02 and LIC-01 remain OPEN.


## DEP-02.C consolidation

The seven image format plugins are excluded by the current Windows build policy. Existing upstream notices are retained conservatively. This does not establish absence of all related embedded code.

The targeted native advisory review is not exhaustive.
Qt source archive declarations do not establish exact
embedded binary versions or build correspondence.
Seven attribution parsing gaps remain recorded.
Exact CPython libffi and zlib-ng implementation versions
remain unresolved.

The native Qt font vulnerability is not fixed by the
application-level text-format mitigations.
Independent upstream authentication, complete embedded
license mapping, LGPL build correspondence, final installer
verification and packaged exposure assessment remain open.

No claim of complete vulnerability absence, complete license
compliance or independent external audit is made.
DEP-01, DEP-02 and LIC-01 remain open. Release remains HOLD.


## DEP-02.G - Final distribution evidence (2026-12-26)

The official CPython 3.15.3 Windows x64 SPDX SBOM declares
libffi 3.4.4, zlib-ng 2.2.5 and XZ 5.8.1.1.
These versions are UPSTREAM_DECLARED, not independently
BINARY_VERIFIED.

Source:
https://www.python.org/ftp/python/3.15.3/python-3.15.3-amd64.exe.spdx.json

The XZ source archive matches the checksum declared by PSF.
Applicability of CVE-2026-34743 remains unresolved.
Patch presence and vulnerability reachability are not established.
No direct LZMA references were found in the reviewed application
modules. This does not prove native code unreachability.

Qt CVE-2026-124650 remains unresolved at the native dependency
level. Accepted source-level defense in depth is not a native fix.

Targeted advisory review, exact embedded Qt library mapping,
complete embedded license mapping and independent upstream
authentication remain incomplete.

DEP-01, DEP-02 and LIC-01 remain OPEN.
Release remains HOLD.


## DEP-02.H - Formal closure with notes (2026-12-26)

DEP-02: CLOSED_WITH_NOTES.

Maintainer-approved closure of the native distribution evidence
finding. The closure accepts the documented limitations and
residual risks; it does not assert complete native security,
license compliance or independent source correspondence.

Accepted evidence:
- Final installer application payload: 881/881 matching hashes.
- Native inventory: 51/51 files identified.
- All 15 excluded native components absent.
- Windows same-version upgrade and installed live runtime passed.
- Linux regression: 714/714 permanent methods, zero skips.
- Windows regression: 709/714 distinct methods, five NOT_RUN.

Residual notes:
- CVE-2026-34743 applicability remains unresolved.
- Targeted advisory review is not exhaustive.
- Exact embedded Qt library mapping remains incomplete.
- Independent upstream authentication remains incomplete.
- CPython libffi and zlib-ng versions are upstream-declared.
- Complete embedded license mapping remains under LIC-01.
- Native Qt CVE-2026-124650 remains under DEP-01.
- Clean install, uninstall and upgrade from 1.1.0 remain unverified.

DEP-01 and LIC-01 remain OPEN.
Historical OPEN statements describe earlier stages and are
superseded for DEP-02 by this formal closure decision.

Current counters:
- Functional validations: 1565.
- Negative static validations: 40.
- Cumulative validations: 1605.
- Permanent methods: 714.
- Closed audit findings: 9/20.

No new validations are counted by this closure.
Release remains HOLD.


## DEP-01.F - Formal closure with notes (2026-12-26)

DEP-01: CLOSED_WITH_NOTES.

The project maintainer accepts the documented residual risk
associated with CVE-2026-124650 in Qt 6.12.1.

All approved application-level defense-in-depth measures
have been implemented and accepted:

- Plain-text rendering for central widget labels.
- Plain-text rendering for explicit message boxes.
- Centralized escaping of all eleven tooltip setters.
- Permanent regression coverage of the reviewed policy.
- Four negative static mutation scenarios.

This closure is a risk-acceptance decision, not a declaration
that the native vulnerability has been fixed.

Residual notes:
- Qt 6.12.1 remains in the accepted distribution.
- CVE-2026-124650 is not fixed in the native dependency.
- Accepted application mitigation is defense in depth.
- Complete native vulnerability unreachability is not established.
- Installed and fallback font loading remains possible.
- Native exploit reproduction was not performed.
- A compatible fixed Qt/PySide release must be evaluated.
- Residual risk is accepted by the project maintainer.

Follow-up:
Evaluate a compatible fixed Qt/PySide release when available.
Reassess the advisory, update the dependency lock and perform
the applicable distribution and runtime regression checks.
The accepted application-level safeguards must be retained.

DEP-01 and DEP-02 are CLOSED_WITH_NOTES.
LIC-01 remains OPEN.

Historical OPEN statements for DEP-01 describe earlier stages
and are superseded by this formal closure decision.

Current counters:
- Functional validations: 1565.
- Negative static validations: 40.
- Cumulative validations: 1605.
- Permanent methods: 714.
- Closed audit findings: 10/20.

No new validations are counted by this closure.
Release remains HOLD.


## LIC-01 closure - accepted with notes

LIC-01 is CLOSED_WITH_NOTES following maintainer acceptance.

- Nine supplemental upstream license and attribution documents were
  added to native-notices without production code or dependency changes.
- The existing license collector includes these documents in subsequent
  builds. The updated installer payload remains to be verified.
- Qt and PySide6 6.12.1 are distributed as separate, unmodified shared
  libraries. Existing source archives and replacement instructions
  remain available.
- Three local replacement DLL candidates were verified as byte-identical
  to the distributed Qt Core, Gui and Widgets libraries.
- No known application-level mechanism prevents compatible library
  replacement. Modified-library runtime testing was not performed.
- Independent reconstruction of upstream builds, exhaustive embedded
  license mapping and comprehensive legal compliance certification
  were not performed.
- No new counted validations or permanent regression methods were added.

Accepted audit counters: 1565 functional validations, 40 negative
static validations, 1605 cumulative validations, 714 permanent methods.
Linux: 714 passed. Windows: 709 passed, 5 not run, 6 raw skips.

Audit findings closed: 11 of 20.
DEP-01, DEP-02 and LIC-01: CLOSED_WITH_NOTES.
Release status: HOLD.
