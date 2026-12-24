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

Archives are on the Windows workstation, not included in this RC. Publication and exact LGPL correspondence remain unverified. Microsoft redistribution entitlement cannot be inferred from DLL signatures. DEP-04 remains open.

## MSVC deployment decision
Use the system x64 runtime downloaded directly by the user from Microsoft. The spec excludes runtime DLLs and the build guard rejects residual copies. Registry detection follows https://learn.microsoft.com/en-us/cpp/windows/redistributing-visual-cpp-files/. Minimum 14.51.36247 is provisional pending Windows testing. No claim of redistribution entitlement is needed for the excluded standalone DLLs. Exact Qt source correspondence remains open.

## Qt source publication
Use the four Qt/PySide archives listed above, with necessary build scripts and any additional upstream patches, as downloadable release assets or equivalent source hosting. No original CI log is required as such. The archives themselves are not available in this workspace; completeness and publication are pending.
