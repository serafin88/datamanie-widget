# Native provenance — 2026-12-24

User-provided Windows evidence: both renderer files have valid Authenticode signatures from The Qt Company Oy. All eight PE section SHA256 values match (.text, .rdata, .data, .pdata, .gfids, .tls, _RDATA, .reloc). Whole-file hashes differ; cause outside sections not established.

Installed SHA256: F1BC949F81F758F4C22357CF157E30409CAF104D3C6B7293C15BD27C79434B9B
Reference DLL SHA256: B04DE4541863BC7D8879040A78889C4849C1B1DA2784C4630F734C146C2998CE
Reference archive: https://download.qt.io/development_releases/prebuilt/llvmpipe/windows/opengl32sw-64-mesa_11_2_2-signed_sha256.7z
Qt attribution: https://doc.qt.io/qt-6/qt-attribution-llvmpipe.html
Build instructions: https://wiki.qt.io/MesaLlvmpipe (current revision describes newer builds; not exact historical patch set).

## Locally downloaded source archive manifest
Hashes reported by user; not independently compared against upstream hashes.

```
0AA1CC6FCCAD1A3D326C01A793597D2C7CC9C81A9DA2C2DD37E5D0BAB04F2300  pyside-setup-everywhere-src-6.12.1.tar.xz
CD837BB9FD631E20439A04EAA0C2F252F19AD92FDF5ADF10229D0FBC2FAB2D53  qtbase-everywhere-src-6.12.1.tar.xz
20A40732228CF0734C5B2335D4A816C1CAB97DCDCC6D13073C0B1065E1C6C608  qtimageformats-everywhere-src-6.12.1.tar.xz
6A7157A9A0556A129AE6582C7FBE57A0D6C0B83083CFCBD38D5D4A93B30C46E1  qtsvg-everywhere-src-6.12.1.tar.xz
F60DC158BFDA6822DE167E87275848969F0558B3134892FF54FCED87E4667B94  llvm-3.6.2.src.tar.xz
40E148812388EC7C6D7B6657D5A16E2E8DABBA8B97DDFCEEA5197947647BDFB4  mesa-11.2.2.tar.xz
D8C56403FFEFB6540335541EB03261A3BB107ADA6F4F5798B39890F35556E1F7  node-v26.15.1.tar.xz
809C73022DFBDA5DC7C6C6908CB838D59CBBACE61C02F4E6B5CBF0B3C456CA03  openssl-3.5.10.tar.gz
```

**Post-release clarification (2026-12-24):** The four Qt/PySide source archives were published as assets of v1.1.0. The statements below describe the earlier RC status, not current publication status. Exact binary/source correspondence, completeness of build materials and practical LGPL library replacement remain unverified.

Archives are on the Windows workstation, not included in this RC. Publication and exact LGPL correspondence remain unverified. Microsoft redistribution entitlement cannot be inferred from DLL signatures. DEP-04 remains open.

## Published v1.1.0 installer follow-up inventory (2026-12-24)

The maintainer extracted the published 59,647,221-byte installer with `innoextract` 1.13.0. The resulting inventory contained 902 files, including 66 PE files: 3 EXE, 35 DLL and 28 PYD. SHA-256 was calculated for all 66 PE files. The reproducible per-file manifest is [V1.1.0_PE_SHA256SUMS.txt](V1.1.0_PE_SHA256SUMS.txt) (SHA-256: `583009546c0ad68ec9e105b1c2572109d75a4ac0fb5addb22afe1f5fbf697885`). It can be checked from the extraction root with `sha256sum -c /path/to/V1.1.0_PE_SHA256SUMS.txt`. All 66 entries passed locally. This is a maintainer-generated manifest, not an independent audit artifact.

Embedded version evidence included Qt 6.12.1, OpenSSL 3.5.10, Node.js 26.15.1, Mesa 11.2.2 and LLVM 3.6.2. Selected Authenticode signature chains verified successfully for Qt6Core.dll, Qt6Gui.dll, Qt6Network.dll, Qt6Widgets.dll, opengl32sw.dll and shiboken6.abi3.dll (The Qt Company Oy); libssl-3.dll and libcrypto-3.dll (Python Software Foundation); and `playwright/driver/node.exe` (OpenJS Foundation). Timestamp signatures/chains also verified for the two OpenSSL DLLs and Node.js executable using Microsoft Public RSA Timestamping CA 2020.

The root and timestamp CA fingerprints were checked against the recorded reference fingerprints. Timestamp verification was run with CRL checking disabled (`-ignore-crl`); revocation status was not established. These checks cover only the named files and do not imply that every PE file is signed. They are not an independent audit, complete CVE review, complete provenance assessment, or proof of exact source correspondence. DEP-02 remains open pending targeted advisory review and complete evidence review; LIC-01 remains open pending exact LGPL source/build correspondence, notice review and a practical DLL/PYD replacement test.

## MSVC deployment decision
Use the system x64 runtime downloaded directly by the user from Microsoft. The spec excludes runtime DLLs and the build guard rejects residual copies. Registry detection follows https://learn.microsoft.com/en-us/cpp/windows/redistributing-visual-cpp-files/. Minimum 14.51.36247 is provisional pending Windows testing. No claim of redistribution entitlement is needed for the excluded standalone DLLs. Exact Qt source correspondence remains open.

## Qt source publication
Use the four Qt/PySide archives listed above, with necessary build scripts and any additional upstream patches, as downloadable release assets or equivalent source hosting. No original CI log is required as such. The archives themselves are not available in this workspace; completeness and publication are pending.

## 1.1.1 DEP-02 experimental distribution evidence (2026-12-26)

The existing unverified distribution contained 906 files and 66 PE
files (35 DLL, 3 EXE, 28 PYD). All native files were inventoried and
hashed. This distribution was not established as corresponding to
the current source tree.

All 32 distributed PySide6 native files matched their installed
counterparts and PySide6 Essentials 6.12.1 RECORD hashes.
This does not independently authenticate the wheel or establish
exact source/build correspondence.

The clean experimental build from the current application sources
contained 322 files and 58 PE files. The seven Qt Network components
and opengl32sw.dll were absent. This build did not include final
installer or collected-license acceptance.

The original distribution and historical v1.1.0 inventory remain
unchanged. Complete provenance of the remaining native files,
authoritative targeted advisory review, final installer extraction
and installed notice verification remain pending.

DEP-02 and LIC-01 remain OPEN.

## Remaining native component identification (2026-12-26)

The experimental distribution contains 58 AMD64 PE files.

| Local correspondence | Files |
|---|---:|
| Installed package RECORD hash and size | 35 |
| Local CPython installation | 21 |
| Experimental application build manifest | 2 |
| Total | 58 |

No unresolved file-level local ownership remained. Independent
upstream authentication, Authenticode verification and complete
embedded-library provenance are separate pending requirements.

Runtime evidence identifies CPython 3.15.3, OpenSSL 3.5.10,
Expat 2.11.0, Zstd 1.6.0 and Unicode 17.0.0.
CPython zlib reports 1.3.1.zlib-ng and is built into the runtime.
The exact zlib-ng implementation and CPython libffi versions
remain unresolved.

The distributed Node.js executable reports version 26.15.1 and
its own embedded component versions, including OpenSSL 3.5.10,
Brotli 1.2.1, libffi 3.8.2 and Zstd 1.6.0. These values must
not be transferred to CPython or Qt components.

Qt, PySide6 and Shiboken6 report 6.12.1. Four loaded local Qt
runtime binaries matched their experimental distribution hashes.
Exact Qt embedded-library mapping remains pending. Binary strings
are supplementary evidence, not authoritative version identification.

The tomli 2.5.0 MIT license omission was corrected and verified
in an isolated 888-file distribution. The original 322-file
experimental build and 906-file historical local distribution
were not modified. Final installer and installed notice verification
remain pending. DEP-02 and LIC-01 remain OPEN.


## DEP-02.C consolidation

The Windows distribution reduction excludes seven additional
Qt image format plugins: qgif.dll, qicns.dll, qjpeg.dll,
qtga.dll, qtiff.dll, qwbmp.dll and qwebp.dll.
ICO and SVG plugins remain included.

An isolated copy of the current-source experimental build
contained 315 files after removal, with 51 expected native
PE files. Both executables passed demo-mode process checks.
The debug executable also passed live O2 operation with
the existing profile and two successful usage/credit refreshes.
The maintainer accepted the visual inspection.

The permanent PyInstaller filter and distribution guard
were updated. Seven additional negative guard scenarios
passed. Existing static regressions also passed.
The three historical regression-fixture failures remain
recorded; they were corrected in DEP-02.B-R4.

A fresh build with the final filters and verification of
actual installer bytes remain pending.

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

Final candidate: DatamanieWidget-Setup-1.1.1.exe
Size: 53,280,763 bytes.
SHA-256:
84f38a9c2364c44d1cd62eae55a174c178eb8515dab2385b5c992e2005c0613e

The final Windows distribution contains 881 files, including
51 native PE files. Independent installer extraction using
innounp under Wine matched all 881 application file hashes.
No missing, additional or changed application files were found.
All 15 excluded native components were absent.

Windows same-version upgrade and installed live runtime passed.
Clean installation, uninstall and upgrade directly from 1.1.0
remain unverified.

Linux X11/xcb regression: 714/714 permanent methods passed,
zero skips, all 16 regression files accepted. The initial
coverage failure was caused by direct invocation of the parser
test module; its 44 methods subsequently passed via unittest.

Windows regression: 709/714 distinct methods passed,
five NOT_RUN, six raw skips.

Counters: 1565 functional validations, 40 negative static
validations, 1605 cumulative validations, 714 permanent
methods and 8/20 closed audit findings. Repeated regression
and integrity checks do not increment the counters.

Consolidated evidence:
audit/DEP-02/linux/DEP02.F.5/consolidated-evidence.DEP02.F.5.json
SHA-256:
c06b7e4224bca247b56bfae093bc7958d6a3f98bb071bb1a92994393022a25d4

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
