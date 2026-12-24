# Third-party notices — 1.1.0 release candidate
The MIT license applies to original project code only. Third-party components retain their own terms. See the installed `licenses/` directory and Playwright's original notices under `_internal/playwright/driver/`.

| Component | Reference version | Terms |
|---|---|---|
| Qt / PySide6 / shiboken6 | 6.12.1 | LGPL-3.0 option for applicable modules |
| Python | 3.15.3 | PSF and bundled notices |
| OpenSSL | 3.5.10 | Apache-2.0 |
| Playwright | 1.66.1 | Apache-2.0 |
| Node.js | 26.15.1 | MIT and bundled third-party notices |
| Mesa / LLVM | 11.2.2 / 3.6.2 (embedded strings) | Upstream license texts included; Qt signature valid and all eight PE sections match official Qt renderer |
| Microsoft VC++ runtime | 14.44.35211.0 / 14.51.36247.0 | System prerequisite; standalone runtime DLLs excluded from candidate |
| greenlet | 3.5.6 | MIT and PSF-2.0 |
| keyring and jaraco dependencies, more-itertools | See lock | MIT |
| pywin32-ctypes | 0.2.3 | BSD-3-Clause |
| PyInstaller | 6.22.3 | GPL with bootloader exception |
| Community runtime hooks | 2026.11 | Apache-2.0 |

Qt DLLs are separate files in `_internal/PySide6`; users may replace compatible LGPL libraries and debug modifications. No project restriction prohibits this. Corresponding source and build information for the exact shipped Qt/PySide binaries must be made available in compliance with LGPL before public distribution. Upstream entry points: https://download.qt.io/ and https://code.qt.io/cgit/pyside/pyside-setup.git/. These links alone are not a completed source offer.

**Publication pending:** verification of completeness and binary correspondence of collected native notices, source availability, installer redistribution review, final binary inventory. This document is not a certification of compliance.

Upstream license and attribution files collected from eight versioned source archives are included in the installed licenses/native/ directory. This collection includes notices for components not necessarily shipped; it does not establish exact binary provenance.

Renderer attribution: https://doc.qt.io/qt-6/qt-attribution-llvmpipe.html (MIT and Boost Software License 1.0; retain LLVM and other applicable notices). See docs/NATIVE_PROVENANCE.md.

See `LGPL_LIBRARY_REPLACEMENT.md` for replacement instructions.
