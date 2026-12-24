# Third-party notices — 1.1.0 public release

The MIT license applies to original project code only. Third-party components retain their own terms. See the installed `licenses/` directory and Playwright's original notices under `_internal/playwright/driver/`.

| Component | Reference version | Terms |
|---|---|---|
| Qt / PySide6 / shiboken6 | 6.12.1 | LGPL-3.0 option for applicable modules |
| Python | 3.15.3 | PSF and bundled notices |
| OpenSSL | 3.5.10 | Apache-2.0 |
| Playwright | 1.66.1 | Apache-2.0 |
| Node.js | 26.15.1 | MIT and bundled third-party notices |
| Mesa / LLVM | 11.2.2 / 3.6.2 (embedded strings) | Upstream license texts included; maintainer reports signed Qt renderer and matching eight PE section hashes |
| Microsoft VC++ runtime | 14.44.35211.0 / 14.51.36247.0 | System prerequisite; standalone runtime DLLs are excluded by the reference build |
| greenlet | 3.5.6 | MIT and PSF-2.0 |
| keyring and jaraco dependencies, more-itertools | See lock | MIT |
| pywin32-ctypes | 0.2.3 | BSD-3-Clause |
| PyInstaller | 6.22.3 | GPL with bootloader exception |
| Community runtime hooks | 2026.11 | Apache-2.0 |

Qt libraries are intended to remain separate DLL/PYD/plugin files under `_internal/PySide6`. The application imposes no known runtime check prohibiting compatible library modifications. See [LGPL library replacement](docs/LGPL_LIBRARY_REPLACEMENT.md). Actual end-user replacement has not been tested.

**Sources are publicly available:** Four Qt/PySide source archives, their checksum manifest and installer checksums were attached to the [v1.1.0 release](https://github.com/serafin88/datamanie-widget/releases/tag/v1.1.0). Their exact correspondence to the actual release DLL/PYD files, any additional required build materials, completeness of installed license notices and effective replacement remain **open under LIC-01**, not a confirmed violation and not yet a completed compliance verification. The maintainer has since extracted the installer, inventoried 902 files (including 66 PE files) and hashed all 66 PE files; selected Authenticode and timestamp checks are documented in [native provenance](docs/NATIVE_PROVENANCE.md). This maintainer evidence does not complete the targeted advisory review or independent DEP-02 assessment, which remains open.

Native notices from referenced source archives are collected into `licenses/native/`; their presence alone does not establish exact component provenance. Renderer attribution: https://doc.qt.io/qt-6/qt-attribution-llvmpipe.html (MIT / Boost Software License 1.0; retain applicable LLVM and related notices). See [native provenance](docs/NATIVE_PROVENANCE.md).

This document describes source/repository evidence, **not an independent examination of the published EXE**.
