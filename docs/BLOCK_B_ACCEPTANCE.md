# Block B - Windows acceptance

## Final Windows 1.2.0 candidate

- Installer: DatamanieWidget-Setup-1.2.0.exe
- Size: 53406844 bytes
- SHA-256: 3355a75473e6eddfb3d7f69821f851fdafb5303c5619a56c96f32dd9c81a23b7
- Build manifest SHA-256: f906c8173dc8cc3fc23e6421b07f592b00e0a842b404263caa4adeed369339e4
- Controlled build: PASS
- Locked wheels: 22/22
- Source inventory: 669 files
- Distribution inventory: 888 files

## Regression

- Unittest: 1439 total, 1180 passed, 259 skipped, zero failures or errors.
- Standalone regression scripts: 5/5 PASS.
- Source privacy: 27 reviewed findings.
- Distribution privacy: 60 reviewed findings.
- Runtime guards and localized help payload verification: PASS.

## Windows 11 acceptance

- Earlier packaged acceptance completed before the offline classification correction.
- Final candidate targeted acceptance: 10/10 PASS.
- Offline classification and recovery: PASS.
- Diagnostic log opening: NOT_RUN when no log existed.

## Windows 10 acceptance

- Windows 10 Pro x64, build 19045, VMware guest.
- Upgrade from public version 1.1.1: 9/9 PASS.
- TRAY-01.I: 8/8 PASS.
- Functional compatibility: 7/7 PASS.
- Offline classification and recovery: 6/6 PASS.
- Clean installation and first run: 10/10 PASS.
- Total manual acceptance: 40/40 PASS.
- Clean installation followed complete application removal in the existing Windows profile, not creation of a new Windows account.
- Credential absence check was limited to matching credential target names and application state.

## Evidence

Paths relative to development-tests/1.1.2/BLOCK-B:

- B.11/FINAL-WINDOWS-BUILD
- B.12/WINDOWS10-EVIDENCE
- Archive verification: 1564 copied files matched their originals.
- ARCHIVE_SHA256SUMS SHA-256: d2a4ee584fc6b84c5630570839edab7d46767b8ea14d27319247b2669376f958

## Remaining verification

- Independent extraction of the final installer is not established by distribution inventory verification.
- Targeted Linux regression, fresh DEB build, reproducibility and Cinnamon/Xfce acceptance remain pending in Block C.
- Independent audit and clean-clone verification remain pending in Block D.
- Historical audit counters and previously accepted artifact identities remain unchanged.
- This document postdates the final Windows build and is not part of its original source snapshot.

**Release status: HOLD.**
