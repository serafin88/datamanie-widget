# Test report — 1.3.0 and historical evidence

Version 1.2.0 was published on 2026-12-30. Version 1.3.0 is feature-frozen; consult the official releases page for publication status. Earlier release HOLD statements below describe historical snapshots.

## Final 1.3.0 acceptance — 2026-12-31

- Windows C.7.E: controlled build exit 0; PE file and product version
  1.3.0 (numeric 1.3.0.0); 888 payload files. Windows 10 practical
  operation and About version confirmed; second corrected icon not
  individually identified. Earlier Windows 11 checks used development builds.
- Linux L.5: 1,523 tests, 1,522 passed, one skipped, no failures;
  five standalone scripts passed. L.6: verified 240 payload entries,
  native amd64 DEB build exit 0.
- Xfce: upgrade, application and demo operation (maintainer confirmation), autostart registration, remove,
  reinstall and purge tested. Remove retains the marker; configure generates
  a new marker. L.7.G failed because the test expected retention on configure;
  script inspection and L.7.G.2 confirmed the intended lifecycle.
- Cinnamon X11 HOST: upgrade and practical operation confirmed by maintainer.
- REL-01.A: both final artifacts verified against their recorded SHA-256.
  Windows EXE: 53,437,407 bytes; Linux DEB: 2,418,912 bytes.
- Actual credential deletion, silent Windows installation, complete preference
  retention and detailed final packaged demo visual checks were not independently
  demonstrated in this final cycle. Linux login-triggered startup and native
  sandbox enforcement are not established by registration or synthetic tests.
- Linux documentation corrections L.3 followed the Windows build; final
  source binding records this distinction; see [build reference](BUILD.md#accepted-130-artifacts-and-source-inputs).

Earlier development evidence follows.

## SETUP-01 — 1.3.0 development

Windows integrated regression: 1,522 tests, 1,238 passed, 284 skipped,
no failures; five standalone scripts passed. Controlled development installer
build passed. Windows 10 interactive upgrade, reinstall, retain/reset, cancel,
login autostart, deferred setup, full removal and clean setup passed. Windows 11
existing-account launch loaded live data after installation; duplicate dialog
and local help opened. Actual credential deletion and silent installation were
not demonstrated by these scenarios. The development installer still carried
1.2.0 metadata. After the icon correction, 121 GUI/tray tests passed in 43.373 s.
SETUP-01.8.C.1 initially reported one error: the icon helper interrupted the
required immediate PlainText initialization of five message boxes. R1 restored
that ordering without changing the security tests. R2 ran 1,523 tests in
125.107 s: 1,239 passed, 284 skipped, zero failures or errors; all five standalone
scripts and the diff check passed. Evidence: SETUP-01.8-C1-R2-03764b04.
C.2 confirmed version 1.3.0 declarations in app.py, installer.iss and
release_gates.py; displaying the gate interface did not execute a gate.
At this historical checkpoint, final versioned build and packaged visual checks remained pending.


Windows maintainer evidence for SETUP-01.6.D.3 recorded 548 tests
in 47.793 s with 115 skips and no failures. The earlier Inno build
succeeded on retry D.R2 after two compiler errors. This verifies compilation
only. It does not establish installation behavior with the current payload.

The development Linux offscreen run used Python 3.12 and Qt 6.12.1.
Initial runs lacked dependencies and two source tools. After restoring
the tools from the 1.2.0 release commit and installing dependencies,
35 modules ran 1,522 tests in 115.678 s with one root-owned fixture
skipped and no failures. All five standalone scripts exited successfully.
The added lifecycle test simulated the event and OS registration while
using a real Qt dialog and temporary profile. Documentation and privacy
review metadata were updated afterwards. Native acceptance remains open.

## INSTANCE-01 — 1.3.0 source acceptance (2026-12-30)

- E.1.R3: 1461/1461 unittest cases, 27.757 s, 5/5 standalone scripts,
  65 Python sources, 32 modules; syntax, integrity and diff checks PASS.
  Implementation snapshot: nine modified files, +514/-33 lines before documentation.
- F.1.A: initial demo duplicate test failed; separate demo runtime lock added.
  R3 duplicate dialog and exit 0 passed. F.1.B normal restart passed.
- F.1.D: manual notification initially absent despite exit 0; R3 traced import
  and R4 direct entry point displayed the dialog without code changes. Automatic
  duplicate was silent. Synthetic occupied live runtime lock, not a running live
  widget. Cause of intermittent notification failure remains unknown.
- F.1.E.2: initial fixture created a group-writable parent (0775 under umask 0002);
  backend correctly rejected it. Corrected fixture R2: 6/6 PASS (disabled,
  legacy migration, idempotence, modified, foreign, enable/disable); real file
  operations in isolated directories, lock release and cleanup PASS.

- E.2.D Windows 11: 1461 unittest cases in 69.225 s; 1180 passed,
  281 skipped, no failures or errors; 5/5 standalone scripts and diff check PASS.
- F.2.A: manual duplicate demo launch displayed the information dialog.
- F.2.B: demo restart returned exit code 0; visual confirmation was not recorded separately.
- F.2.C: synthetic occupied live mutex; manual duplicate displayed the dialog,
  automatic duplicate remained silent (0.378 s); both returned exit code 0.
  Initial cleanup failed because the test called a nonexistent release function.
  R2 used the returned release callback: 8/8 live and demo mutex lifecycle checks PASS.

No real user autostart was changed by the migration fixture. Actual desktop
login and packaged acceptance remain pending. These results
are not an independent security audit.

## DEMO-01 — 1.3.0 targeted acceptance (2026-12-30)

- D.R1: synthetic demo data and localized footer implemented; syntax and diff checks PASS.
- E: Windows 11 widget and tray regression 108/108 PASS in 12.686 s;
  standalone demo isolation and localization (21/21) PASS.
- F: maintainer visual acceptance 7/7 PASS, including Czech and English presentation.
- Linux revalidation and final combined regression remain pending.
- No production account validation or authentication changes.

## Release candidate 1.2.0 — 2026-12-30

The maintainer selected 1.2.0 for public distribution. Publication remains on HOLD
until separately authorized. The previous Windows release was 1.1.1.

Blocks A–C closed with technical acceptance on Windows 10 and 11 x64 and
Linux Mint 27 amd64 (Cinnamon and Xfce on X11). See [Windows evidence](BLOCK_B_ACCEPTANCE.md)
and [four-platform results](BLOCK_C_ACCEPTANCE.md).

Block D ended **INCOMPLETE**. The partial report records successful integrity
checks. Independent security and transferability assessments remain incomplete.
See the [release strategy](ROADMAP.md#release-strategy).

Block C recorded 1,439/1,439 passing Linux tests across 32 modules and 5/5 standalone scripts.
Windows reported 1,439 tests (1,180 passed, 259 skipped) and 5/5 standalone passes.

## Earlier REGRESSION-11 Linux source regression

Date: 2026-12-29.

Environment: Linux Mint 27 amd64, Cinnamon X11,
Python 3.14.4, Qt xcb, PySide6 6.12.1,
Playwright 1.66.1, keyring 25.7.0 and greenlet 3.5.6.

| Check | Result |
|---|---|
| Permanent unittest methods | 1397/1397 PASS |
| Failures, errors and skips | 0 |
| Standalone regression scripts | 5/5 PASS |
| Test inventory coverage | 36/36 |
| Python syntax | 61/61 PASS |
| Python source integrity | PASS |
| Regression environment inventory | UNCHANGED |
| Evidence manifest verification | 9/9 PASS |

The initial run completed 1395 methods successfully and
reported two errors caused by the missing PyInstaller
archive-reader dependency. No assertion failures occurred.

An isolated regression environment resolved the dependency
without production source changes. The affected release
safeguard tests passed 10/10 before the complete rerun.

The complete rerun supersedes the initial failed execution
for acceptance purposes. Both runs remain recorded.

The reference dependency inventory is retained in
requirements-linux-regression.lock.txt.

Evidence identifier: REGRESSION-11/LINUX/03.

External evidence manifest SHA-256:
abf962a7bd79cb74aec0f3d8f2705065dce859ac9b2b533a9d66743baf8f9b61

The external raw logs are maintainer evidence, not required
inputs for reproducing the regression from the repository.

The reusable Linux runner was subsequently verified under
REGRESSION-11/LINUX/06. The complete permanent runner passed
1397/1397 unittest methods and 5/5 standalone scripts,
with no failures, errors or skips.

The runner verified 62 Python source files, including its
own implementation. Source and environment inventories
remained unchanged during execution.

External runner evidence manifest SHA-256:
f453c2422cd1176db4858466c62c930dafffb1b102ca87defe2555766d9f490a

These results repeat the accepted regression inventory.
They must not be added to the earlier test total.

The Qt locale fallback warning was non-fatal. Static and
synthetic security tests do not establish effective runtime
browser sandboxing, native CVE resistance or final package
acceptance.

Final Linux DEB acceptance is complete on Cinnamon and Xfce.
See FINAL_ACCEPTANCE.md for artifact identity and test scope.
Block B subsequently completed Windows regression and installer acceptance.
Publication status: HOLD.

---

## Previous test report records

### Historical release plan — 2026-12-29 (superseded)

| Version | Status |
|---|---|
| 1.1.0 | Historical public Windows release |
| 1.1.1 | Current stable public Windows release |
| 1.2.0 | Internal development and independent audit target |
| 1.2.1 | Planned public release following audit remediation |

The approved target environments are Windows 10 and Windows 11
x64, Linux Mint 27 Cinnamon X11 amd64 and Linux Mint 27 Xfce
X11 amd64.

The reference Linux development package 1.1.1+dev9 has passed
practical acceptance on both approved Linux desktops.

Final version 1.2.0 builds, complete native regression,
packaged acceptance and the new independent audit remain pending.

**Release status for the new development version: HOLD.**

### Earlier development verification

The following results belong to distinct historical checkpoints
and must not be added together as a new regression total:

| Verification | Result |
|---|---|
| Previous v1.1.1 final regression | 726 passed, 6 skipped, 0 failed |
| Linux tray regression | 85/85 passed |
| Linux uninstall-related regression | 352/352 passed |
| Qt icon comparisons | 84/84 passed |
| Reference dev9 Linux desktop acceptance | 2/2 accepted |

Reference Linux package:

    datamanie-widget_1.1.1+dev9_amd64.deb

SHA-256:

    498dfed6be323c41b740574ee2ecac245fde004fa9a9e0528ad7493eb4b3398a

The practical Linux acceptance includes maintainer-observed
runtime behavior and machine-verified package and cleanup checks.

Optional compatibility investigations do not establish support
for additional Linux distributions or browser packaging models.

Complete current-source regression and final 1.2.0 packaged
acceptance remain pending.

## Historical records

All original entries below are preserved without modification.
Their version labels, pending tasks, audit counters and release
decisions describe their respective historical checkpoints.

They must not be interpreted as the current development status
or as acceptance evidence for a subsequently modified build.

# Practical test record (user-reported)

- Windows 11 Home 26H2, build 26300.10253: TEST5 install/uninstall, TEST6 update, shared runtime diagnostic loading, icon cache refresh; TEST7 English diagnostics pending.
- Windows 10 Pro 22H2, build 19045.7943: TEST7 clean install without development tools, login/data, both themes/languages, scaling/DPI, diagnostic switching, startup after reboot, standard uninstall: all seven reported passed. Older hardware slower; gear rendering differs slightly.
- TEST6 installed size measured 218.45 MiB (PowerShell 1MB divisor).
- TEST8: compile and verify pre-install cancel (both answers, both languages), uninstall preferences (both answers and close), native dialogs, English diagnostics. Not yet verified.

## CODE-01 validation checkpoint - 2026-12-25

Environment: Windows 11 development system, Python 3.15.3, PySide6 6.12.1 and Playwright 1.66.1.

| Evidence | Result |
|---|---|
| Cumulative successful validation checks | 830 |
| Permanent unittest cases | 320 |
| Validation module tests | 144/144 PASS |
| Session integration tests | 124/124 PASS |
| Numeric, time and localization tests | 28/28 PASS |
| Final GUI candidate suite | 24/24 PASS |
| Additional regression scripts | Five passed during preceding regression |
| Final allowance visual scenarios | 4/4 user-approved |

The cumulative count includes focused validation checks performed during implementation and manual visual checks. It is not the number of unique permanent automated tests. Repeated regression executions are excluded from the cumulative count.

Final GUI checks covered dynamic 100, 150 and 200 GB allowances, fractional values, maximum finite values, elision, complete tooltips, empty and blocked states, Czech and English formatting, and all seven supported widget scales from 50 to 200 percent.

The final four visual scenarios were approved by the maintainer. They used simulated data, not live additional-package responses.

No final installer, packaged executable, live O2 authentication or native sandbox acceptance is claimed by this checkpoint.

## CODE-02 validation checkpoint - 2026-12-25

Environment: Windows 11, Python 3.15.3, PySide6 6.12.1 and Playwright 1.66.1.

The original pause/resume reproduction showed that an interrupted worker could overwrite the displayed and cached allowance after resume. Generation tracking, sender identity, terminal signal consumption, session revalidation, deferred resume and safe ownership release were implemented and validated.

| Evidence | Result |
|---|---|
| Cumulative successful validation checks | 990 |
| Permanent unittest cases | 348 |
| test_data_validation.py | 144/144 PASS |
| test_session_integration.py | 124/124 PASS |
| test_widget_values.py | 28/28 PASS |
| test_widget_gui.py | 24/24 PASS, native Windows Qt |
| test_worker_lifecycle.py | 28/28 PASS, offscreen Qt, 0.147 s |
| test_demo_isolation.py | PASS |
| test_error_labels.py | 19/19 PASS |
| test_localization.py | 21/21 PASS |
| test_security.py | 8/8 PASS |
| test_security_regressions.py | SEC-01 and SEC-02 structural checks PASS |
| Complete regression | 10/10 files PASS |
| Git diff check | PASS |

CODE-02G.5 initially used the offscreen backend for GUI presentation tests and produced eight failures including subtests, with unexpected allowance elision and font warnings. CODE-02G.5A passed all 24 GUI tests using the native Windows backend without production code changes. Exact font metric differences were not independently measured.

CODE-02G.5B passed all six remaining files. Offscreen font and raise warnings occurred during lifecycle tests, but all 28 cases passed and the process returned successfully. PowerShell stderr presentation did not indicate a failed test.

Real Qt lifecycle tests used simulated workers, temporary account state and controlled thread synchronization. They verified rejection of late results and errors, deferred resume, safe shutdown and cache preservation. They did not exercise live O2 network cancellation.

The cumulative count remains 990 because repeated regressions and conversion of existing scenarios into permanent tests are not counted again. Final packaged runtime, native sandbox behavior, live O2 operations and installer acceptance remain separate gates.

## CODE-03C source regression checkpoint - 2026-12-25

CODE-03A through CODE-03C implementation and source regression have passed. Formal CODE-03C documentation acceptance is pending. CODE-03D remains open.

Cumulative validation: 1114 successful checks (1094 functional validation checks and 20 negative static security scenarios). Permanent unittest suite: 451 cases. Complete source regression: 13/13 files passed.

- RequestBudget, authentication and request-worker unittest modules: 103/103 PASS.
- Native Windows regression modules: 320/320 PASS.
- Offscreen worker lifecycle: 28/28 PASS.
- Five additional regression scripts: PASS following correction of the outdated static worker ownership assertion.
- Static security guard: positive baseline and 20/20 negative scenarios PASS; all negative scenarios rejected for the expected reason.
- Final protected source and test manifest: 20/20 files verified; Git diff check PASS.

The initial static security regression failed because its ownership assertion referred to the former worker structure. Only the regression script was corrected; production sources remained unchanged. The failure and subsequent successful verification are distinct historical results.

These results do not establish live O2 behavior, real packaged Chromium sandbox enforcement or hard wall-clock cancellation guarantees. CODE-03D and final runtime acceptance remain pending.

### CODE-03C formal documentation acceptance - 2026-12-25

The preceding regression checkpoint is retained as historical evidence. Documentation candidates were prepared and applied successfully. All eight documentation files passed integrity and consistency review. The permanent suite contains 451 unittest methods across eight modules and five additional regression scripts.

CODE-03C is formally closed at source implementation level. Cumulative validation remains 1114 successful checks. CODE-03D, remaining audit findings and final runtime acceptance remain open. Release 1.1.1 remains on hold.

## CODE-03D source regression checkpoint - 2026-12-25

| Evidence | Result |
|---|---|
| Cumulative successful validation checks | 1417 |
| Functional validation checks | 1397 |
| Negative static security scenarios | 20 |
| test_data_validation.py | 144/144 PASS |
| test_session_integration.py | 124/124 PASS |
| test_widget_values.py | 28/28 PASS |
| test_widget_gui.py | 24/24 PASS, native Windows Qt |
| test_request_budget.py | 30/30 PASS |
| test_request_auth.py | 15/15 PASS |
| test_request_worker.py | 142/142 PASS |
| test_worker_lifecycle.py | 48/48 PASS, offscreen Qt |
| Permanent unittest total | 555/555 PASS |
| Additional regression scripts | 5/5 PASS |
| Complete source regression | 13/13 files PASS |
| Final source integrity | 19/19 PASS |
| Git diff check | PASS |

CODE-03D.6.1 initially reported 46 session integration fixture errors. CODE-03D.6.1.R1C corrected seven fixtures, preserved all 124 existing test method ASTs and passed all 555 permanent tests. No production code was changed by the fixture correction.

Regression evidence SHA-256:

- D6.1.R1C: 8b2aa12be7c8635817fe3c66a5a7b444678a7c4a0ee106fc4b510ae4e0876ef5
- D6.2: ba078463a3e4d2e8c11ca995149336d0751fba6aa43e95a93118d9d359caf660

Known offscreen font and window-operation warnings occurred without test failures. Structural SEC-01 and SEC-02 checks passed; actual packaged sandbox behavior remains unverified. No live O2, final installer or hard wall-clock cancellation acceptance is claimed.

CODE-03 is closed at source implementation level. Release 1.1.1 remains on hold.

## CODE-04 source regression checkpoint - 2026-12-25

| Evidence | Result |
|---|---|
| Cumulative successful validation checks | 1501 |
| Functional validation checks | 1481 |
| Negative static security scenarios | 20 |
| test_data_validation.py | 144/144 PASS |
| test_session_integration.py | 124/124 PASS |
| test_widget_values.py | 28/28 PASS |
| test_widget_gui.py | 24/24 PASS |
| test_request_budget.py | 30/30 PASS |
| test_request_auth.py | 15/15 PASS |
| test_request_worker.py | 154/154 PASS |
| test_worker_lifecycle.py | 48/48 PASS |
| test_o2_parser.py | 44/44 PASS |
| test_o2_origin.py | 28/28 PASS |
| Permanent unittest total | 639/639 PASS |
| Additional regression scripts | 5/5 PASS |
| Complete source regression | 15/15 files PASS |
| Applied source integrity | 32/32 PASS |
| Protected integrity | 27/27 PASS |
| Git diff and exact status comparison | PASS |

Final SEC-03 application regression completed in 12.33 seconds. The previous application attempt passed all tests but failed the Git status comparison and was rolled back successfully. Repeated regression and fixture adaptations are not counted as new validations.

Evidence manifest SHA-256:

- CODE-04.5B.5.R1: a23579a43256a1cb49fa11609c412a2b7e552f841409441c5daa8993fa7850c3
- CODE-04.5B.6.R1B: 74eb9d1678b3f7d1de264ce26740f0705c545d8da5deda7f4521242e38a66055
- CODE-04.6A: d0ef53f034234e6f30474ed832a24e05339f1a3a9bfe4453eebe8ca79f3c544b

Independent client/parser import, required interfaces and absence of circular static imports passed. Build configuration review found no required changes. No executable was built. Live O2 communication, remote CI, packaged sandbox and final installer acceptance remain unverified.

CODE-04 documentation acceptance completed. CODE-04 is closed at source implementation level. No additional validations or permanent tests are counted. Release 1.1.1 remains on hold.

## CODE-05 source regression checkpoint - 2026-12-25

| Evidence | Result |
|---|---|
| Isolated leakage reproduction | OK_EXPECTED |
| Functional candidate scenarios | 4/4 PASS |
| Negative control | OK_EXPECTED: crash-root assertion |
| Positive control | 4/4 PASS |
| Permanent unittest methods | 639/639 PASS |
| Additional regression scripts | 5/5 PASS |
| Complete source regression | 15/15 PASS |
| Applied baseline before and after | 34/34 PASS |
| Protected files during application | 32/32 PASS |
| Exact Git status and diff check | PASS |
| Total elapsed (console) | 12.74 s |
| Cumulative successful validations | 1505 (1485 functional, 20 negative static security) |

Evidence SHA-256:

- CODE-05.6A: 4b76ca88c7fc4fd5822ac7b5061e473a01d0b81d99d5e6041184152619dcff2b
- CODE-05.6B: d330c623edf681acdb7075293e39c6497973ad5d971f04e91b56d9fc6205961c

Four new functional validations were counted once; permanent regression conversion and repeated runs add no validations or unittest methods. Synthetic failures used isolated subprocesses and fake live state. No packaged runtime, live O2 or remote CI acceptance is claimed.

CODE-05 is closed at source implementation level following documentation acceptance. Release 1.1.1 remains on hold.

## CODE-06 source regression checkpoint - 2026-12-26

Source implementation: typed error contract, semantic producer/parser corrections and rediscovery menu clarification. Results below are maintainer-reported Windows source checks, not independent execution in the documentation preparation environment.

| Evidence | Result |
|---|---|
| CODE-06.2 initial classification reproduction | 5/5 OK_EXPECTED defects; 6/6 controls |
| CODE-06.5A typed classification | 47/47 PASS |
| CODE-06.5B.2 semantic reproduction | 7/7 OK_EXPECTED; 14/14 controls |
| CODE-06.5B.4 corrected producer | 31/31 PASS |
| CODE-06.5E.1 ambiguous payload reproduction | 9/9 OK_EXPECTED; 6/6 controls |
| CODE-06.5E.5 corrected mismatch categories | 38/38 PASS (32 original + 6 combined) |
| CODE-06.5E.7R2 final candidate regression | 662/662 methods; 15/15 files PASS |
| CODE-06.6A source application | 9 modified + 1 new; 25 protected; 35/35 baseline |
| CODE-06.6B applied regression | 662/662 methods; 15/15 files; 16.053 s PASS |
| CODE-06.6D.4 targeted menu checks | 8/8 PASS |
| CODE-06.6D.6 menu candidate regression | 662/662; 15/15 PASS |
| CODE-06.6D.7 menu application | 3 modified; 32 protected; 35/35 baseline |
| CODE-06.6D.8 final applied regression | 662/662 methods; 5/5 scripts; 15/15 files; 15.633 s PASS |
| Final source integrity and Git state | 35/35; unchanged during regression |
| Added permanent unittest methods | 23 (14 + 9), worker suite 154 → 177 |
| New cumulative functional validations | 28 (conservative ledger below) |
| Cumulative successful validations | 1533 (1513 functional, 20 negative static security) |

### Reconciled cumulative ledger

The CODE-05 accepted baseline is 1505 (1485 functional + 20 negative static security). The following conservative increment counts distinct demonstrated corrections and new visible-menu checks once, at positive validation, not at reproduction, permanent conversion or repetition.

| New functional scenario group | Evidence | Count |
|---|---|---:|
| Original false text inference (4017, 4038, settings.json, timeout_counter, embedded HTTP 503) | CODE-06.5A: original defect rejection 1–5 | 5 |
| Unknown HTTP 429/404, 429 with phone filter, invalid balance, missing response data, float 401, Boolean transport status | CODE-06.5B.4: corrected seven reproduced defects | 7 |
| Null, empty object, empty array, scalar, unrelated object, missing product, missing phone, invalid phone, null with phone filter | CODE-06.5E.5: corrected nine ambiguous-payload scenarios | 9 |
| Product mismatch with matching phone (previous wrong phone category) | CODE-06.5E.5: corrected failing scenario | 1 |
| Command present once, not checkable, original handler once, in each of two languages | CODE-06.6D.4: six new visible-menu checks | 6 |
| Total new functional validations | | 28 |

1513 functional = 1485 + 28; 1533 cumulative = 1513 + 20. The other targeted checks remain valid evidence but are not added to this conservative ledger where their novelty relative to prior coverage has not been fully reconciled. This includes category/label and impersonation tests, control and mixed-endpoint cases, demo menu exclusion (previously covered), repeated corrected scenarios and manual live/visual acceptance. They are not asserted to be duplicates individually. The 23 new permanent unittest methods, repeated full regressions, negative reproductions and static/integrity checks do not add another increment. This is an explicitly scoped count, not a claim that only 28 tests were performed.

### Historical failures and recovery

- CODE-06.4C.3R2: missing OperationError in the test namespace repaired; 271/271 methods passed.
- CODE-06.4D.2: 11/15 files passed; test contracts required integration repair. CODE-06.4D.3 repaired four test files, with 14/15 files passing; native Windows GUI rerun CODE-06.4D.3R1 passed 24/24, giving combined 639/639 and 15/15. Candidate production source was not modified by the test repair.
- CODE-06.5B.3: non-ASCII transport damaged a source anchor; the encoding-safe retry passed. This was a script transport failure, not a demonstrated production failure.
- CODE-06.5E.3: 31/32 passed, with matching phone plus product mismatch incorrectly classified. CODE-06.5E.4 corrected the category; CODE-06.5E.5 passed 38/38.
- CODE-06.5E.7: initial full candidate regression failed three parser methods (14/15 files). CODE-06.5E.7R1B reconciled exactly three existing methods with the new identity contract, retaining the other 41 and the implementation. CODE-06.5E.7R2 then passed all 15 files. Failed runs remain historical evidence, not successful validations.

### Limited live source and UI acceptance

On 26 December 2026 the maintainer reported normal startup/data display and comparison with Moje O2, manual refresh and restart/reuse of the existing session. Automatic discovery found data with and without the correct phone filter. This does not establish a fresh login from an empty browser profile or a different account. Fixed-reference selection and multiple accounts were not exercised.

Two successful refreshes are evidenced by the provided diagnostic excerpts (local timestamps 00:58:25–00:58:33 and 01:00:03–01:00:10). Both report structural response keys, successful usage/credit loading and worker completion. Cache and diagnostic log were updated at 01:00:10; the older crash log remained 92 bytes with its 25 December 14:19:22 timestamp in the two file listings. No credentials, phone values, tokens or cookies are visible in the supplied excerpts. No full diagnostic/crash log privacy audit is claimed.

The former checkable discovery action always invoked rediscovery; it was not a genuine off switch. The approved change makes it an ordinary command using the same handler. The maintainer subsequently accepted the menu appearance ("v pořádku"). This is reported visual acceptance, not another live O2 regression after the menu-only change.

Fresh authentication, complete real failure-path coverage, multiple accounts, explicit references, live cancellation/deadline enforcement, SEC-04 privacy review, final EXE/installer, packaged sandbox, Windows 10 for 1.1.1, Linux runtime and remote CI remain NOT_RUN or unestablished by this checkpoint. Earlier release evidence does not substitute for these checks.

### SHA-256 evidence index

The following digests were reported by the maintainer's local steps; the original Windows evidence files must be verified before controlled documentation application. Historical failures retain their original digests.

| Step | Evidence SHA-256 |
|---|---|
| CODE-06.5A | c213d3d8483fcc42623427623120d69161edad81e60fc7fd05f1e59c6e84539c |
| CODE-06.5B.2 | fde248bc8c254d6f6f7ff17be97ec8b9a908f3ff45133ded6f394fc34cc6d2c5 |
| CODE-06.5B.4 | 44b99bc14f54c830cbb9b4518d0885adb1b3ccca9340c544117105726dfe7136 |
| CODE-06.5E.1 | 86d335b02ade0ed8412095952d8e394191260f44c2779bbd0b98a42f0f97d55d |
| CODE-06.5E.3 (FAIL) | e58ceb253faea6ee5cbaa9efeb72d34597cca574634a23d12216f423f1fbc27d |
| CODE-06.5E.5 | 9449ce751ac01390b69799fa04c851073778a0d4eccf048ec653c3bd459dd4be |
| CODE-06.5E.7 (FAIL) | 909e1e11476833ebe9f1841ec260b988954d18f07c878291205cc6ef7a5c2b7a |
| CODE-06.5E.7R2 | 3a34dfa098201a5767f0298be59ecfb153eed5ede66df9f94cc5ac504832d352 |
| CODE-06.6A application | 9e8ae3557f91e8f863bd178aa0e1dbe8d452fc35362e59f05d6520d3369bf862 |
| CODE-06.6B applied regression | e46eb28628c50efb98e36416aed8d7a9d2f281c990c002aa5a2df7add4f65984 |
| CODE-06.6D.4 | 71d927cd9722398cd7e4cfcf10a30f372b68bbfe829aa846b8a7b8f9b62b9858 |
| CODE-06.6D.6 | 76001d23371dfa0e2abc88779f3a2c44612ca87a42aa9e7bd0f79d2d6d86a4ec |
| CODE-06.6D.7 application | f9354ea6b795137f8ea97d44179bba56922a72222658a42ced59c3fe06173921 |
| CODE-06.6D.8 applied regression | 2bc5b804c25a7d1b38f44415358fa83e965d671f24eeeb09861b56fe3e328692 |
| CODE-06.7A documentation export | b3ab6e8b09c0e4b324d4bf7ac061587a8c41357658aa0c3686a499d4f989ebff |

Formal CODE-06 source-level closure requires CODE-06.7C controlled documentation application; release 1.1.1 remains on hold. No new runtime tests are claimed for documentation-only preparation.

## SEC-04 source regression checkpoint - 2026-12-26

Maintainer-reported local evidence, not independently executed in the documentation environment.

| Evidence | Result |
|---|---|
| Final Linux regression | 709/709, 16/16 files, 10.768 s |
| Final Windows regression | 704/709, five NOT_RUN, six raw skip records, 16/16 accepted |
| Windows junction regression | 18/18; 12 native confirmations; four mutations |
| Live source checklist | 9/9, user reported |
| Fresh diagnostic excerpt | Eight lines, 12:43:21–12:43:34, no sensitive values observed |
| Final baseline | 37/37 |
| Evidence inventory | 47 manifests, 45 unique hashes |
| Conservative cumulative count | 1580 (1560 functional + 20 static negative) |

The increment is 35 original log-manager methods plus 12 inspection methods. Targeted checks, platform repetitions, integrity checks, live checks and informal Linux experimentation add zero to this conservative ledger; exhaustive unique scenario count is not established. Windows skips are not replaced in the permanent-method count by junction scenarios.

Historical failures remain preserved: Linux fixture/platform mismatch corrected without production changes; Windows raw subtest skip normalization corrected without rerunning tests; three junction harness failures superseded by R3B native confirmation validation. The final LOG-11 application preceded complete candidate regression; complete applied Linux regression subsequently passed. External launcher and warning/information handlers were mocked in R3B. Live crash opening versus missing-log notice was not distinguished; no crash was induced or actual live clearing established. Privacy review covers only the supplied excerpt. No packaged or remote CI acceptance is claimed.

### Evidence SHA-256

- SEC-04.7B.5 application: 218c5ed46273266e4acb78fcc3ce1e3e4d29bb09f3e8fa4b3a5e3be7ffd9ed5e
- SEC-04.7B.6 Linux: c99b43bc3b782ed157791ef7d6f471c830ffa2911a953684db830d25edddbfab
- SEC-04.7B.7B-R1 Windows: a83b7be7892537028f293b896823e4b43333d0029aa578a63f02662215afa684
- SEC-04.7B.7C-R3B: c85f7561f14e13dce5165474d891687e41e470daf40bd23e50670603cf55acda
- SEC-04.8A: 29a3f19c3ca159be139dc38d2cb258143861ea5d94871708cb602f0413fba186
- SEC-04.8B.2: 66726512ae44b5ccbd1364d4574a9a81a6abed2a36e07b7e241d6a336bf7af07

Formal SEC-04 closure pending documentation acceptance. Release HOLD.

## SEC-04 formal closure - 2026-12-26

SEC-04.10 formally closed SEC-04 at source implementation level. The preceding regression and documentation-pending statements retain their historical meaning. CODE-01 through CODE-06 and SEC-03 are also closed at source implementation level. The accepted audit count is 8/20.

Closure manifest SHA-256: 63e53b705bbf02288e48480077f5dd0d7dae48988123a569c9c4ba29db3a6bd8.

## DEP-01 source mitigation regression - 2026-12-26

Maintainer-reported local evidence. Windows reference environment, Qt/PySide6 6.12.1; no dependency update.

| Evidence | Accepted result |
|---|---|
| Central QLabel hardening | PlainText |
| Explicit QMessageBox call sites | 4/4 protected |
| Tooltip setters | 11/11 protected |
| Isolated tooltip and plain-text API checks | 20/20 PASS; not counted again |
| Positive static security regression | PASS |
| Negative static scenarios | 4/4 expected rejections |
| Five new permanent GUI methods | 5/5 PASS |
| Permanent unittest methods | 714 |
| Windows methods fully passed | 709 |
| Windows methods NOT_RUN | 5 |
| Raw Windows skip records | 6 |
| Newly skipped methods | 0 |
| Functional failures and errors in accepted run | 0 |
| Current Linux regression | NOT_RUN |
| Other four additional regression scripts | NOT_RUN at this checkpoint |
| Functional validations | 1565 |
| Negative static validations | 24 |
| Cumulative validations | 1589 |
| Audit findings closed | 8/20 |
| DEP-01 | OPEN |
| Release | HOLD |

### Historical failures and recovery

DEP-01.1B failed on the historical binary Git index hash. Subsequent diagnostics established logical index integrity, exact Git status equality and unchanged source hashes. The changed index reference was accepted separately under DEP-01.1B-R4; the cause of the historical binary difference remains unproven.

DEP-01.4C.4-D.1 failed with two NameError exceptions in the isolated worker-backoff harness because the production safe_tooltip helper was absent from its execution namespace. Modified test files were restored and production hardening was preserved.

DEP-01.4C.4-D.1-R2 bound the actual production safe_tooltip helper in the isolated test namespace. Both formerly failing methods passed, followed by the accepted full unittest regression. No production code was changed by this correction.

DEP-01.4D.2 and DEP-01.4E.1 reconciled all six skip identities and reasons with historical SEC-04 evidence. Five permanent methods were not fully executed; one method accounts for two subtest skips. No new skipped methods were introduced. Separate historical junction scenarios do not replace these NOT_RUN methods.

### Conservative cumulative ledger

The SEC-04 baseline was 1580 validations (1560 functional and 20 negative static scenarios) and 709 permanent methods. DEP-01 adds five successful new GUI methods and four independently demonstrated negative static scenarios.

1565 = 1560 + 5 functional; 24 = 20 + 4 negative static; 1589 = 1565 + 24. Permanent methods: 709 + 5 = 714.

Repeated regressions, targeted recovery tests, the isolated 20-check runtime probe, positive controls and integrity checks are not added again. The retained four negative scenarios are counted once. This is a conservative ledger, not an exhaustive unique-scenario count.

### Evidence SHA-256

- DEP-01.1B-R4 controlled index acceptance: cfff86ed5fed714110f074ee4332156995b1171ccc4983ff39083e65d0ffb51b
- DEP-01.4A.2 plain-text application: bb5a7fbd45f3a411fd7ba428a291c1ec758e4f9eb9479bd4b51400af4fcabbf4
- DEP-01.4B.4 tooltip application: a9534e12b57f63bf2114a036342b2b98395769a9203ce9acaa2ccb92f4d44931
- DEP-01.4C.4-D.1-R2 regression integration: 19d9eb69f41d5fdfec3d2997610ac079ad52b3447761bb3e21f1f601789036ad
- Historical SEC-04 Windows skip evidence: 7e5de500fd9e7c78ef5a09f74a024bcdf52077ba0e3f408128a4035f3f872784
- DEP-01.4E.1 regression acceptance: 1ce9fa7a49b0557444b3ce9530f8ca02e133b60c169c692e99fdf25b1aa359b3

The application-level mitigation does not patch the native Qt vulnerability. System font loading and fallback remain possible. Native CVE exploit reproduction, final distribution, live O2 verification of these changes and remote CI were not performed. DEP-01 remains OPEN. Release HOLD.

## DEP-02 Qt Network distribution regression - 2026-12-26

Maintainer-run local evidence; no dependency version change.

| Evidence | Result |
|---|---|
| Existing unverified distribution | 906 files, 66 PE |
| PySide6 installed-file and RECORD comparison | 32/32 MATCH |
| Clean experimental distribution | 322 files, 58 PE |
| Qt Network components absent | 7/7 |
| Software OpenGL renderer absent | PASS |
| Demo GUI operation | Operator observed |
| Live O2 refreshes | 2 successful |
| Saved profile loading | Operator verified |
| Normal debug process exit | 0 |
| Exhaustive menu verification | NOT_RUN |
| Fresh authentication | NOT_RUN |
| Permanent packaging filter and guard application | PASS |
| Synthetic distribution guard scenarios | 13/13 PASS |
| Negative mutation validation | 6/6 expected rejections |
| Applied static regression | PASS |
| Final source baseline | 39/39 |
| Protected baseline during regression application | 38/38 |
| Functional validations | 1565 |
| Negative static validations | 30 |
| Cumulative validations | 1595 |
| Permanent unittest methods | 714 |
| Audit findings closed | 8/20 |

### Conservative cumulative ledger

The DEP-01 baseline was 1589 validations (1565 functional and 24
negative static). DEP-02 adds six independently demonstrated negative
static mutations: 24 + 6 = 30; 1565 + 30 = 1595.

Repeated controls, synthetic guard executions, packaging checks,
manual live observations and integrity checks are not added to this
conservative ledger. The existing regression script was extended;
no permanent unittest methods were added.

### Evidence SHA-256

- DEP-02.1B inventory: 1ba46c50b9d34c9a62b688941405ec879bff1bbb8e66ccd749789516c44c4b21
- DEP-02.1C provenance: da3d0ce668eb064dfd6586b4b230adcbdf3fcd7ec51ad140e56caf5648a8e47c
- DEP-02.2F.3 experimental build: ab8c0b5594d3142870c1d59f21cd695d67361bc69b2f9a2d273d4067ab21bb83
- DEP-02.2G.2 filter application: ab1d75fb7a0efd0162d8eb2d843d9919b0e6991c35e56add59e2df51c0d8ad68
- DEP-02.2H.3 mutation validation: 8b6a024db5776a2e347b142ca9291139149186537ab23f9fe2f806d78f6c8473
- DEP-02.2H.4 regression acceptance: aa3f43489567da254e651b248ce9670392089608c41d3fb27a3a12ac73bd9bc0

Full functional regression after these packaging changes, current
Linux regression, remote CI, fresh authentication, final installer
and complete native advisory acceptance remain NOT_RUN or pending.

DEP-01: OPEN. DEP-02: OPEN. Release: HOLD.

## DEP-02 native identification and license correction - 2026-12-26

Maintainer-run local evidence.

| Check | Result |
|---|---|
| Local native provenance comparison | 58/58 |
| CPython runtime module correspondence | 7/7 |
| Third-party native string scan | 56/56 |
| Isolated license collector exit | 0 |
| Original experimental files preserved | 322/322 |
| Isolated collected distribution | 888 files |
| Package notice directories | 18 |
| Exact tomli MIT license hash | PASS |
| Positive static policy control | PASS |
| Negative static mutations | 3/3 expected rejections |
| Complete static regression script | PASS |
| Final source baseline | 42/42 |
| Original distribution integrity | 906/906 |
| Experimental distribution integrity | 322/322 |
| Collected distribution integrity | 888/888 |
| Functional validations | 1565 |
| Negative static validations | 33 |
| Cumulative validations | 1598 |
| Permanent unittest methods | 714 |
| Audit findings closed | 8/20 |

### Conservative cumulative ledger

The preceding Qt Network checkpoint remains 1595 validations
(1565 functional and 30 negative static). Three independently
demonstrated license-policy mutations increase the negative
static count to 33: 1565 + 33 = 1598.

Positive controls, repeated static regressions, inventory,
integrity checks and isolated license collection are not
counted again. No permanent unittest method was added.

### Evidence SHA-256

- DEP-02.3A inventory: c3139d02bb47e91b0aeca9b8a57062ecaa1771c0cccba33992bf82be98541505
- DEP-02.3B provenance: a7a4c717ba874a6e14966e5c9d011bd2361c24e886c05430c40f772f16c7f447
- DEP-02.3C-R2 embedded evidence: e44bbca3052a934ed93d59295d6d3c5fd3e01a1e852268eab987bb142c3ce852
- DEP-02.3D.4 collector candidate: 041d349699307f87a6ebe5a3dfad3d8086d3d3a20520fe6e6535834b1965f95c
- DEP-02.3D.5 permanent correction: 21c38c65095e232f0e2cab2a0c3a14d4da824e66df98169784ffe852804b6973

The initial DEP-02.3C attempt failed when built-in zlib was
incorrectly treated as a file-backed module. The failure remains
historical evidence; the corrected R2 stage passed.

Independent upstream authentication, complete embedded-library
version and license mapping, authoritative native advisory review,
final installer verification and LGPL replacement remain pending.

DEP-01: OPEN. DEP-02: OPEN. LIC-01: OPEN. Release: HOLD.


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

Current accepted validation checkpoint: 1605 cumulative
validations (1565 functional and 40 negative static),
714 permanent test methods and 8/20 closed audit findings.
The seven new negative scenarios are counted once.
Repeated regressions and integrity checks are not counted.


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


## SEC-01 closure - 2026-12-26

SEC-01 (HIGH): CLOSED.

The production Playwright persistent Chromium context explicitly
enables chromium_sandbox=True. Windows uses the Microsoft Edge
channel. Browser launch failures do not trigger an unsafe fallback.

Independent packaged runtime validation passed in both headless
and visible modes on Windows 10 Pro x64, build 19045, using
Microsoft Edge 159.0.4402.78.

The maintainer confirmed successful live O2 data retrieval in
both modes.

Observed renderer processes had untrusted integrity, restricted
tokens and AppContainer enabled. Observed GPU processes had
low integrity and restricted tokens. No captured command line
contained --no-sandbox or --disable-gpu-sandbox.

The browser broker retained medium integrity. This is distinct
from the restricted renderer processes.

The tested installer was the DEP02.D candidate:
DatamanieWidget-Setup-1.1.1.exe
Size: 53280763 bytes.
SHA256:
84f38a9c2364c44d1cd62eae55a174c178eb8515dab2385b5c992e2005c0613e

Runtime evidence:
audit/SEC-01/windows/SEC01.C/SEC-01.B.7-headless.txt
SHA256:
be5965652c64551d603af60a80337042836cdbcd6320bb01cad98e119d72a4f8

audit/SEC-01/windows/SEC01.C/SEC-01.B.8-visible.txt
SHA256:
21b904efda1ef98a7eb1f10b6760583cfda789f8339a4bde26107eeb8e36d8db

Evidence integrity was verified during export and import.
The LIC-01 baseline passed 52/52 integrity checks.
Of 43 DEP02.D baseline entries, 33 remained byte-identical,
10 documentation or licensing entries had changed, and none
were missing. All six explicitly checked runtime and build
source files remained byte-identical.

Limitations:
- This is not an exhaustive Edge or Windows isolation audit.
- Process observations cover successfully captured token reads.
- TokenHasRestrictions was excluded due to unreliable output.
- Complete process lifetime coverage was not established.
- No sandbox escape or exploit reproduction was attempted.
- The candidate predates the nine supplemental LIC-01 notices.
- The final release installer requires separate acceptance.

Two new functional runtime validations are counted once.
No new permanent regression methods were added.
Integrity and repeated checks do not increment the counters.

Current accepted counters:
- Functional validations: 1567.
- Negative static validations: 40.
- Cumulative validations: 1607.
- Permanent methods: 714.
- Linux: 714 passed.
- Windows: 709 passed, 5 NOT_RUN, 6 raw skips.
- Closed audit findings: 12/20.

DEP-01, DEP-02 and LIC-01 remain CLOSED_WITH_NOTES.
SEC-02 and the remaining release gates remain open.

Release status: HOLD.

## SEC-02 closure and SEC-05 resolution - 2026-12-26

SEC-02: CLOSED.
SEC-05: CLOSED (separate supplementary finding).

### SEC-02 - Credential CLI and session reset

The unsupported --setup and --clear-credentials options
were rejected with exit code 2 on packaged Windows 10.

The account artifact comparison found 307 unchanged files
and both expected credential targets remained present.
Credential values were not extracted or compared.

GUI sign-out removed the active browser profile, cached
account data and credential targets. Restart preserved
the signed-out state. Fresh authentication restored live data.

Credential replacement with the same valid account removed
a synthetic marker from the previous browser profile.
Cross-account isolation was not independently tested.

A deliberately locked cache file caused reset failure.
The persisted session-reset barrier remained active.
Restart preserved the blocked state and hid previous values.
Retry after releasing the lock completed sign-out and
cleared the barrier.

Scenario A: PASS (4 functional validations).
Scenario B: PASS (13 functional validations).

### SEC-05 - Browser password-saving protection

The password-saving prompt was reproduced during visible
Edge authentication on Windows 10 and Windows 11.

An isolated synthetic loopback A/B experiment demonstrated:
- Unprotected profile: prompt observed, one stored password record.
- Protected profile: no prompt, zero stored password records.
- Temporary experimental profiles removed.

Actual O2 password persistence before mitigation was not tested.

The application now sets credentials_enable_service=false
in the persistent browser profile before browser launch.
Existing unrelated preferences are preserved.
Preference replacement uses a temporary file.
Invalid preferences and preparation failures fail closed
with the existing BROWSER_ERROR category.

No global browser policies, unsafe launch arguments,
sandbox settings or dependencies were changed.

Eight permanent browser-profile protection methods were added.
The worker regression fixture was updated to include the helper.

### Runtime acceptance

Windows 11 source:
- Existing-profile live refresh passed.
- Fresh visible authentication passed without a save prompt.
- Protection preference persisted as false.
- Both inspected login databases contained zero records.

Windows 10 packaged:
- Same-version candidate upgrade completed.
- Installed main executable hash matched the candidate.
- Fresh visible authentication passed without a save prompt.
- Existing-profile headless refresh passed.
- Protection preference persisted as false.
- Both inspected login databases contained zero records.

Linux source:
- Existing-profile and fresh visible authentication passed.
- No password-saving prompt was reported.
- Protection preference persisted as false.
- Both inspected login databases contained zero records.

Live GUI observations were confirmed by the maintainer.
Database checks inspected counts, not credential values.
These are scoped observations, not exhaustive browser audits.

### Candidate identity

SEC02.E.7 installer:
audit/SEC-02/windows/SEC02.E.7/installer/DatamanieWidget-Setup-1.1.1.exe

Size: 53277099 bytes.
SHA256:
bc37528dc858693f1d5f277f40562f4a5d858e060ab5c27509480a6051d6b0a8

Installed main executable SHA256:
a1f45d1af6f85c208106523b9587e34f677e3b77be72694fc7392e4d01923802

The candidate predates the final localization update.
Final distribution and installer acceptance remain open.

### Localization and regression

The existing browser-error recommendation now covers
browser installation and profile access in Czech and English.
The internal exception detail remains non-public.
Four targeted localization checks passed.

Linux: 722/722 permanent methods passed before localization.
Windows 11: 722 methods, 716 passed and 6 raw skips,
zero failures, including the final post-localization run.

The historical classification of five Windows methods
as NOT_RUN is retained separately from raw skip reporting.
Repeated regression runs do not increment cumulative counters.

### Residual limitations

- Existing stored browser passwords are not automatically purged.
- Secure erasure and complete autofill or sync prevention
  have not been established.
- The preference is not an immutable browser policy.
- The historical Linux cache-directory profile was not inspected
  for credential contents or modified.
- Account reset testing does not establish cross-account isolation
  or independently measured network inactivity.
- Packaged uninstall and final installer acceptance remain open.
- Windows 11 final packaged runtime acceptance remains open.
- Final candidate sandbox runtime acceptance remains open;
  the previous SEC-01 evidence remains valid for its tested candidate.
- Linux remains unsupported in release 1.1.1.
- LINUX-GUI-01 remains open for future Linux development.
- Historical documentation reconciliation remains a DOC-02 task.

The earlier SEC-05 PENDING INVESTIGATION statements are
superseded by this scoped CLOSED decision.

### Accepted counters at closure

- Functional validations: 1608.
- Negative static validations: 40.
- Cumulative validations: 1648.
- Permanent methods: 722.
- Original audit findings closed: 13/20.
- SEC-05 is outside the original audit denominator.

DEP-01, DEP-02 and LIC-01 remain CLOSED_WITH_NOTES.
SEC-01 remains CLOSED.

Remaining original audit findings:
DIST-01, DIST-02, DIST-03, DOC-01, DOC-02, DOC-03, TEST-01.

Next stage: DIST-01.
Release status: HOLD.

### SEC-05 - Final maintainer decision

The maintainer explicitly approved full closure of SEC-02
and SEC-05 on 2026-12-26.

The GitHub Releases API reported zero downloads of
DatamanieWidget-Setup-1.1.0.exe on that date.
This does not exclude installations from other sources.

Automatic migration or deletion of historical browser
password databases will not be implemented.
Additional protection against manual profile manipulation
will not be implemented.

Standard GUI sign-out removes the active browser profile.
The implemented preference prevents new password saving
under the validated normal authentication conditions.

Documented limitations remain valid.
They do not prevent closure within the approved scope.
SEC-05: CLOSED.

## DIST-01 - Controlled release build evidence (2026-12-26)

Technical implementation and local verification: PASS.
Formal maintainer acceptance: pending.

- Explicit CPython 3.15.3 x64, pip 26.3 and Inno Setup 6.7.3.
- Clean isolated environment; 22 hash-locked wheel artifacts.
- Offline dependency installation and exact inventory checks.
- Mandatory automated source, privacy, runtime and license gates.
- Existing static CI extended with permanent release gate tests.
- Controlled source snapshot: 621 files.
- Windows regression: 732 methods, 726 PASS, 6 SKIP, 0 FAIL.
- Five supplementary regression scripts passed.
- Source privacy: 18 individually reviewed findings.
- Distribution privacy: 60 findings in nine Playwright files,
  verified byte-identical to the approved wheel.
- No directory-wide privacy exemptions.
- Independent extraction with innounp 2.67.11: PASS.
- All 885 application payload files match size and SHA-256.
- All 15 excluded components absent; all nine native notices match.

Candidate: DatamanieWidget-Setup-1.1.1.exe
Size: 53,298,692 bytes.

Installer SHA-256:
36c9b577df030474416071726d7a35d603bacf314967f3d3e0db27b077de8bb6

Build manifest SHA-256:
8eaf29a90d9398a47d8bade265e17d1ea179f6e46478e68433e3539ff9679e07

Payload evidence SHA-256:
be53117ae41a18187a6efb40e12e4ce8d7435246ac4d6fccb07fb026ebe003f5

Accepted counters before formal DIST-01 closure:
1626 functional validations, 40 negative static validations,
1666 cumulative validations and 732 permanent test methods.
Repeated regressions and integrity checks are not new
functional validations.

Limitations:
Remote CI and final packaged runtime acceptance remain NOT_RUN.
Byte-identical reproducibility is not established.
Wheel hashes establish local artifact identity, not independent
upstream authentication. The ISCC executable hash does not
authenticate the entire compiler installation.
Privacy pattern scanning does not establish complete binary
or image privacy. Test telephone fixture ownership was not
independently verified.

The post-installer gate is intended to be invoked through
the complete release orchestrator. Its manifest alone is not
independent proof that earlier phases were executed.

This evidence applies to the D.1-R3 source snapshot and its
installer, not a future modified source tree or release tag.
Documentation updates after the build do not alter that snapshot.
A subsequent release candidate requires its own final evidence.

Pending formal acceptance, 13/20 original findings are closed.
DIST-02 is the next planned stage after DIST-01 acceptance.
DIST-03, DOC-01, DOC-02, DOC-03 and TEST-01 remain separate.

Release status: HOLD.

### DIST-01 - Final maintainer decision

The maintainer accepted closure of DIST-01 as
CLOSED_WITH_NOTES on 2026-12-26.

The controlled release build, hashed dependency installation,
automated release gates, build manifest and independent
installer payload verification passed local validation.

All previously documented limitations remain applicable.
Remote CI, final release tag binding and final packaged
runtime acceptance remain pending.

DIST-01: CLOSED_WITH_NOTES.

Accepted audit counters:
1626 functional validations.
40 negative static validations.
1666 cumulative validations.
732 permanent test methods.

Original audit findings: 14/20 closed, 6/20 open.

Remaining original audit findings:
DIST-02, DIST-03, DOC-01, DOC-02, DOC-03, TEST-01.

Next stage: DIST-02.
Release status: HOLD.

## DIST-02 - Code signing and accepted residual risk

Maintainer decision: 2026-12-26.

Trusted Authenticode signing of the application executables
and installer is deferred indefinitely. No target version
or implementation deadline is committed.

SignPath Foundation was considered as a potential zero-cost
option for open-source projects. Project eligibility was not
established, no application was submitted and no signing
service was integrated.

The maintainer explicitly accepted the residual risk of
distributing unsigned project-generated executables.

Residual risks:

- Windows cannot establish the publisher identity through
  a trusted Authenticode signature on these executables.
- SmartScreen or other security policies may display warnings
  or prevent installation.
- An attacker able to replace both an artifact and its
  published checksum may defeat checksum-only verification.
- Environments requiring trusted publisher signatures may
  reject the application.

Existing compensating controls:

- Controlled release build and hash-locked dependencies.
- Automated release gates and build manifest.
- Independent installer payload extraction and comparison.
- Publication through the official project release channel.
- SHA-256 verification of the final published artifacts.

The final publication and release-tag binding remain pending.
SHA-256 and build manifests do not authenticate the publisher
and are not substitutes for trusted digital signatures.

Users must not disable Windows security protections to
install the application.

Existing third-party signature evidence remains unchanged.
No signing implementation, certificate acquisition or
signing-service integration was performed in this stage.

DIST-02: CLOSED_WITH_ACCEPTED_RISK.

This is an administrative closure based on explicit risk
acceptance, not technical remediation of the signing finding.

Accepted audit counters:
1626 functional validations.
40 negative static validations.
1666 cumulative validations.
732 permanent test methods.

Original audit findings: 15/20 closed, 5/20 open.

Remaining original audit findings:
DIST-03, DOC-01, DOC-02, DOC-03, TEST-01.

Next stage: DIST-03.
Release status: HOLD.


## DIST-03 prerequisite verification (2026-12-26)

Status: TECHNICAL VERIFICATION COMPLETE; FORMAL CLOSURE PENDING.

The Windows installer now requires an existing Microsoft Edge stable
executable (msedge.exe) in the supported Windows locations used by
Playwright 1.66.1. Registry entries alone, WebView2, Beta, Dev and
Canary do not satisfy this prerequisite.

The installer checks LOCALAPPDATA, native Program Files,
Program Files (x86), and the corresponding HOMEDRIVE locations.
PROGRAMW6432 is used to account for the 32-bit Setup process on
64-bit Windows, with PROGRAMFILES as a fallback.

Missing Edge blocks installation. Interactive Setup provides Czech
and English warnings and an optional official Microsoft download
page. Silent Setup aborts without opening the download page.
The existing MSVC x64 prerequisite is evaluated first and retains
its original implementation and minimum version 14.51.36247.

### Verification evidence

- Corrected prerequisite probe: 12/12 scenarios passed.
- Controlled release build: all five automated gates passed.
- Regression: 732 unittest methods, zero failures, six skip records;
  standalone regression scripts passed.
- Source inventory: 621 files.
- Distribution and extracted application payload: 885/885 files,
  with zero missing, extra or changed application files.
- Excluded native components: 15/15 absent.
- Required native notices: 9/9 verified.
- Production installer acceptance: four scenarios passed,
  including silent rejection, Czech and English warnings,
  and normal wizard entry with available prerequisites.
- Official download action: manually confirmed.
- Empty PROGRAMW6432 fixture: detection passed.
- Original MSVC and localized confirmation functions:
  byte-for-byte unchanged.
- Original MSVC guard preserved; MSVC evaluated before Edge.

The audit records 18 new functional scenarios. Repeated regression
methods are not counted again.

### Limitations and remaining acceptance

The executable existence check does not establish browser health,
authenticity or successful browser launch.

The empty PROGRAMW6432 fixture shares the PROGRAMFILES and
PROGRAMFILES(X86) location and does not independently establish
which branch detected the executable.

The negative MSVC runtime scenario was not dynamically repeated.
Preservation of its original implementation was verified instead.

The installer prerequisite applies to Setup, not to an additional
application startup gate. Packaged demo operation without Edge
remains subject to final TEST-01 acceptance.

The controlled build candidate predates this documentation update.
Final release documentation, source binding and publication
acceptance remain pending.

Candidate installer SHA-256:
f0af95ace7762d866b8ab630478a91b90045b035716375465da92ef0d8551e9e

Build manifest SHA-256:
adbf24a683c521ea5aee8ab6890732be8b73d5df2bc69e0786d36117e064991d

Evidence locations relative to the audit directory:

- DIST-03/windows/implementation-evidence.B.1-R1.json
- DIST-03/windows/C.1-R2-prerequisite-tests/test-evidence.json
- DIST-03/windows/C.2-release/build-payload-evidence.C.2-R2.json
- DIST-03/windows/C.2-R3-installer-acceptance/acceptance-evidence.json
- DIST-03/windows/C.2-R4-final-prerequisites/final-prerequisite-evidence.json

Release status: HOLD.


## DIST-03 formal closure (2026-12-26)

Final finding status: CLOSED.

Maintainer acceptance: APPROVED.

The preceding DIST-03 technical verification record is accepted.
Its historical formal-closure-pending status is superseded by
this decision.

The original installer prerequisite finding has been remediated
and verified. Closure does not constitute release approval.

The maintainer explicitly accepted the following documented
limitations:

1. Executable existence does not establish browser authenticity,
   integrity, health or successful launch.
2. Negative MSVC runtime validation was not dynamically repeated.
   Preservation of the original implementation was verified.
3. The empty PROGRAMW6432 fixture passed, but PROGRAMFILES and
   PROGRAMFILES(X86) shared the same location. Independent
   fallback branch execution was not established.
4. Packaged demo operation without Edge remains pending TEST-01.
5. The verified build candidate predates final documentation
   updates. Final release source binding remains pending.

Audit counters at DIST-03 closure:

- Functional validations: 1644.
- Negative static validations: 40.
- Cumulative validations: 1684.
- Permanent regression methods: 732.
- Original findings closed: 16/20.
- Original findings remaining: 4/20.

Remaining original findings: DOC-01, DOC-02, DOC-03, TEST-01.

Next stage: DOC-01.

Release status: HOLD.


## DOC-01 documentation verification (2026-12-26)

Status: TECHNICAL VERIFICATION COMPLETE; FORMAL CLOSURE PENDING.

The English and Czech README documents have been consolidated
to distinguish the published v1.1.0 release from the unreleased
v1.1.1 development version.

The historical security advisory and independent audit rating
of 72/100 (CONDITIONAL PASS) remain unchanged. No new independent
audit rating is claimed.

Both README documents now describe the current development
status, Windows prerequisites, unsigned distribution status
and pending final packaged application acceptance.

Dated clarifications were added to:

- docs/RELEASE_STATUS_1.1.0.md
- docs/QT_SOURCES.md
- docs/FINAL_ACCEPTANCE.md
- docs/RC_VALIDATION.md

The original historical content and checksum manifests
were preserved.

Verification results:

- Source inventory: 621/621.
- Approved documentation changes: 6/6.
- Unchanged source files: 615/615.
- Documentation backups: 6/6.
- Historical document prefixes: 4/4.
- README consistency markers: 2/2.
- Local file links: 43/43.
- Historical GitHub release assets: 7/7.
- Downloaded checksum files: 2/2.
- Source archive checksum and metadata matches: 4/4.
- Source and Git integrity: PASS.

Public GitHub metadata confirmed v1.1.0 as the latest stable
release at the time of verification. No public release was
returned for v1.1.1.

The historical installer metadata SHA-256 is:

af01b457dac407dbab184c57a7344d9867e5830e346c74f895e4c2ef7725a2a2

The initial C.1 verification failed because the verification
script confused the local QT_SOURCE_SHA256SUMS.txt filename
with the published QT-SOURCES-SHA256SUMS.txt asset name.

C.1-R1 corrected this verification-script error and verified
the actual downloaded checksum files. No project file
renaming was required.

Authoritative evidence relative to the audit directory:

- DOC-01/windows/B.1-readme/readme-evidence.json
- DOC-01/windows/B.2-release-documentation/release-documentation-evidence.json
- DOC-01/windows/C.1-R1-verification/verification-evidence.json
- DOC-01/windows/C.1-R1-verification/github-release-metadata.json

C.1-R1 verification evidence SHA-256:

e6dd97fc94de6586627e070f932fb127de3f0ea4985094f197997740c17781a6

Recorded limitations:

- Large remote release assets were not downloaded again; their GitHub metadata and published checksums were verified.
- General external HTTP links and local document anchors were not exhaustively tested.
- Successful initial C.1 checks are recorded from maintainer-provided console output.
- Final v1.1.1 artifact and release-tag binding remains pending final acceptance and publication approval.

The local v1.1.1 tag does not establish final release identity
or public release availability.

No production implementation changes were made during DOC-01.
No build or functional regression suite was repeated.

Audit counters remain unchanged pending formal closure:

- Functional validations: 1644.
- Negative static validations: 40.
- Cumulative validations: 1684.
- Permanent regression methods: 732.
- Closed original findings: 16/20.

DOC-02, DOC-03 and TEST-01 remain open.
The separate source-code documentation audit remains pending.

RELEASE HOLD.


## DOC-01 formal closure (2026-12-26)

Finding: DOC-01.
Status: CLOSED.
Maintainer acceptance: APPROVED.
Acceptance date: 2026-12-26.

The maintainer explicitly approved formal closure of DOC-01
with all four recorded verification limitations.

This decision supersedes the formal-closure-pending status
in the preceding DOC-01 verification record.

The English and Czech README documents have been consolidated.
Historical release documentation has been clarified without
altering the original historical records or checksum manifests.

The published v1.1.0 release remains distinct from the
unreleased v1.1.1 development version.

Public GitHub release metadata, the seven historical release
assets, both downloaded checksum files and all four source
archive checksum entries were verified.

The initial C.1 verification-script naming error was
corrected by C.1-R1. No project file renaming was required.

The original independent audit rating of 72/100
(CONDITIONAL PASS) remains unchanged.

Accepted verification limitations:

- Large remote release assets were not downloaded again; their GitHub metadata and published checksums were verified.
- General external HTTP links and local document anchors were not exhaustively tested.
- Successful initial C.1 checks are recorded from maintainer-provided console output.
- Final v1.1.1 artifact and release-tag binding remains pending final acceptance and publication approval.

Authoritative verification evidence:

DOC-01/windows/C.1-R1-verification/verification-evidence.json

SHA-256:
e6dd97fc94de6586627e070f932fb127de3f0ea4985094f197997740c17781a6

Authoritative documentation evidence:

DOC-01/windows/D.1-documentation/documentation-evidence.json

SHA-256:
5bbb5268d1783ba7f2a7d2250bedde9ab82240329a1bc0dff527b890a7d3a8c6

Formal closure manifest:

DOC-01/windows/closure-manifest.DOC01.D2.json

No production implementation changes were made during DOC-01.
No build or functional regression suite was repeated.

Accepted audit counters:

- Functional validations: 1644.
- Negative static validations: 40.
- Cumulative validations: 1684.
- Permanent regression methods: 732.
- Closed original findings: 17/20.
- Remaining original findings: 3/20.

Remaining original findings:

- DOC-02.
- DOC-03.
- TEST-01.

SEC-05 remains closed outside the original finding count.
LINUX-GUI-01 remains deferred and open outside that count.

Next stage: DOC-02.

The separate source-code documentation audit remains pending.

This closure does not authorize a commit, push, tag,
release or publication.

RELEASE HOLD.


## DOC-02 security policy verification (2026-12-26)

Technical remediation and verification: PASS.
Formal closure: pending maintainer acceptance.

GitHub Private Vulnerability Reporting was initially disabled.
The maintainer enabled it, and DOC-02.B.1-R2 verified the
enabled state through the GitHub API.

SECURITY.md now documents private vulnerability reporting,
supported versions, disclosure guidance, account-data privacy,
development security requirements and release integrity.

Security maintenance focuses on the latest stable public release.
Older releases are not separately maintained. Development versions
are not supported for production use. No guaranteed response time,
remediation deadline or support period is promised.

DOC-02.B.2 changed only SECURITY.md and preserved the original
policy in a checksum-verified audit backup.

DOC-02.C.1 verified:

- Source inventory: 621/621 files.
- Unchanged files relative to DOC-01 closure: 620/620.
- Required policy sections: 5/5.
- Required policy statements: 20/20.
- Existing README policy links: 2/2.
- Security policy link destinations: 3/3.
- Public releases page: HTTP 200.
- Public security advisories page: HTTP 200.
- Private reporting route present in public page.
- Original policy backup, source and Git integrity: PASS.

Evidence:

    audit/DOC-02/windows/B.2-security-policy/security-policy-evidence.json
    SHA256: f01890da7537cf8b3f0ea3143f5c8a7ed69a0bf479de3211ba5af7f5efdac9ba

    audit/DOC-02/windows/C.1-verification/verification-evidence.json
    SHA256: 08be3e686756763d3b2d7fff68015dcc4e9da43ced58d1f7569a9be1e16aeaba

Remaining limitations:

- Authenticated vulnerability reporting form was not tested.
- Actual vulnerability report delivery was not tested.
- Updated security policy remains local pending authorized publication.

No fictitious vulnerability report was submitted.

No production implementation was changed by DOC-02.
No additional functional regression cases are claimed.

Audit counters remain:

- Functional validations: 1644.
- Negative static validations: 40.
- Cumulative validations: 1684.
- Permanent regression methods: 732.
- Closed original findings: 17/20.

DOC-02 remains pending formal closure.
DOC-03 and TEST-01 remain open.

The separate approved DOCUMENTATION AUDIT remains pending.
It covers source-code comments, docstrings, security invariants,
architecture, worker lifecycle, numeric and DPI handling,
test documentation, build scripts, packaging and installer
documentation. It does not replace the original DOC-02 finding.
Complete it before the final build and packaged acceptance.

Historical audit entries retain their original meaning and dates.
This addendum does not claim a new independent security audit.

Release status: HOLD.


## DOC-02 formal closure (2026-12-26)

Finding: DOC-02.
Status: CLOSED.
Technical verification: PASS.
Maintainer acceptance: APPROVED.

The maintainer explicitly approved closure of DOC-02
with all three documented limitations on 2026-12-26.

GitHub Private Vulnerability Reporting is enabled.
Its enabled state was verified through the GitHub API.
The reporting route was also identified on the public
GitHub security advisories page.

The updated SECURITY.md documents private vulnerability
reporting, supported versions, disclosure guidance,
account-data privacy, development security requirements
and release integrity.

Security maintenance focuses on the latest stable public
release. Older releases are not separately maintained.
Development versions are not supported for production use.
No guaranteed response time, remediation deadline or
support period is promised.

Accepted limitations:

- Authenticated vulnerability reporting form was not tested.
- Actual vulnerability report delivery was not tested.
- Updated security policy remains local pending authorized publication.

No fictitious vulnerability report was submitted.
No production implementation was changed.

Closure evidence:

    audit/DOC-02/windows/closure-manifest.DOC02.D2.json

Preceding documentation evidence:

    audit/DOC-02/windows/D.1-documentation/documentation-evidence.json
    SHA256: 4902aa93deb552bc1d4addba9a0e17da418b65e8ce6de1efff4b09bafddc8d4e

Accepted audit counters:

- Functional validations: 1644.
- Negative static validations: 40.
- Cumulative validations: 1684.
- Permanent regression methods: 732.
- Closed original findings: 18/20.
- Remaining original findings: 2/20.

Remaining original findings:

- DOC-03.
- TEST-01.

SEC-05 remains CLOSED outside the original finding count.
LINUX-GUI-01 remains deferred and open outside that count.

Next stage: DOC-03.

The separate approved DOCUMENTATION AUDIT remains pending.
Complete the source-code documentation audit after DOC-03
and before the final build and packaged acceptance.

Final packaged runtime acceptance has not been performed.
Historical evidence and release artifacts remain unchanged.
No new independent audit score is claimed.

Release status: HOLD.


## DOC-03 documentation and UI verification (2026-12-26)

Finding: DOC-03.
Technical verification: PASS.
Formal closure: PENDING.

The maintainer decided that right-click menu access
is not implemented by design. Menu access remains
available through the gear button.

Both Czech and English user guides were corrected.
The guides now describe gear-based menu access,
local credential storage, logout confirmation,
session cleanup failure behavior, diagnostic data
privacy and log deletion limitations.

Both guides link to SECURITY.md.
Existing Windows runtime prerequisites are preserved.

Static verification confirmed 26 required statements,
both guide backups, both security policy links and
the absence of obsolete right-click instructions.

Interactive source demo verification was performed
by the maintainer:

- C2-01: right-click does not open a menu - PASS.
- C2-02: gear button opens the menu - PASS.
- C2-03: documented menu availability checked - PASS.
- C2-04: Escape closes the menu - PASS.

Six documented menu items were available:
refresh, language, theme, scale, refresh interval
and diagnostics.

Autostart was unavailable in demo mode.
This observation is not evidence of full-account
autostart functionality.

The production implementation and security policy
remain unchanged. Prior security verification was
not repeated.

Documented limitations:

- Interactive UI results are based on maintainer observations in source demo mode.
- Autostart was unavailable in demo mode; full-account menu functionality and numeric setting ranges were not dynamically verified in this stage.
- Actual account logout and diagnostic log deletion were not repeated; prior security verification remains applicable to the unchanged implementation.
- Final packaged runtime acceptance remains pending TEST-01.

Evidence:

    audit/DOC-03/windows/B.1-user-guides/user-guide-evidence.json
    SHA256: 0157362d3f962e1733c4a298f79c373f61dc2d765b7b86cac4d34795d250e819

    audit/DOC-03/windows/C.1-verification/verification-evidence.json
    SHA256: 74182fe0550406fb93921c5b9933d879707cdeb3aa4f80215eaf11ae2c0c5ce5

    audit/DOC-03/windows/C.2-ui-smoke-test/ui-smoke-test-evidence.json
    SHA256: c0fbd4f1554293dde3fd1e687ce4ed2306ced6823aff0bc5711b5461034a3f0f

Current audit counters:

- Functional validations: 1648 (+4).
- Negative static validations: 40.
- Cumulative validations: 1688.
- Permanent regression methods: 732.
- Closed original findings: 18/20.
- Remaining original findings: 2/20.

DOC-03 awaits formal maintainer acceptance.
TEST-01 remains open.

The separate approved DOCUMENTATION AUDIT remains
pending and must precede final build and acceptance.

Historical evidence remains unchanged.
No new independent audit score is claimed.

Release status: HOLD.


## DOC-03 formal closure (2026-12-26)

Finding: DOC-03.
Status: CLOSED.
Technical verification: PASS.
Maintainer acceptance: APPROVED.

The maintainer explicitly approved closure of DOC-03
with all four documented limitations on 2026-12-26.

Right-click menu access is not implemented by design.
The gear button remains the intended menu entry point.

Both Czech and English user guides were corrected
without modifying production implementation.

The updated guides describe gear-based menu access,
credential storage, logout confirmation, session
cleanup failure behavior, diagnostic data privacy
and log deletion limitations.

Static verification confirmed 26 required statements,
both guide backups, both security policy links and
the absence of obsolete right-click instructions.

Four interactive source demo smoke tests passed
according to maintainer observations.

Six documented menu items were available.
Autostart was unavailable in demo mode.
Full-account autostart functionality and numeric
setting ranges were not dynamically verified.

Accepted limitations:

- Interactive UI results are based on maintainer observations in source demo mode.
- Autostart was unavailable in demo mode; full-account menu functionality and numeric setting ranges were not dynamically verified in this stage.
- Actual account logout and diagnostic log deletion were not repeated; prior security verification remains applicable to the unchanged implementation.
- Final packaged runtime acceptance remains pending TEST-01.

Closure evidence:

    audit/DOC-03/windows/closure-manifest.DOC03.D2.json

Preceding documentation evidence:

    audit/DOC-03/windows/D.1-documentation/documentation-evidence.json
    SHA256: 74f3eedbbd94364ae6251455a598fd6c12c412676ca39065f34d1f5a9d0d7478

Interactive UI evidence:

    audit/DOC-03/windows/C.2-ui-smoke-test/ui-smoke-test-evidence.json
    SHA256: c0fbd4f1554293dde3fd1e687ce4ed2306ced6823aff0bc5711b5461034a3f0f

Accepted audit counters:

- Functional validations: 1648.
- Negative static validations: 40.
- Cumulative validations: 1688.
- Permanent regression methods: 732.
- Closed original findings: 19/20.
- Remaining original findings: 1/20.

TEST-01 is the only remaining original audit finding.

SEC-05 remains CLOSED outside the original finding count.
LINUX-GUI-01 remains deferred and open outside that count.

Next stage: DOCUMENTATION AUDIT.

The separately approved source-code documentation
audit must be completed before the final build and
packaged runtime acceptance.

The documentation audit covers production Python
modules, module/class/function docstrings, public APIs,
security invariants, architectural decisions, worker
lifecycle, numeric and DPI behavior, test documentation,
build scripts, packaging specifications and installer.

Documentation changes must preserve functionality
and production behavior. Structural AST comparison
excluding docstrings and relevant regression checks
are required where applicable.

The documentation audit is not an additional original
audit finding.

Final packaged runtime acceptance remains pending.
Historical evidence and release artifacts remain unchanged.
No new independent audit score is claimed.

Release status: HOLD.


## Source-code documentation audit - technical completion (2026-12-26)

Stage: DOCUMENTATION AUDIT.
Technical verification: PASS.
Formal maintainer acceptance: PENDING.

This separately approved documentation audit is not an
additional original audit finding.

### Scope and remediation

The initial semantic review covered 48 project-owned source
and configuration files containing 12,620 source lines.
Two third-party Python files were protected from modification.

The review addressed production modules, public APIs,
security invariants, architectural decisions, worker
ownership, numeric assumptions, dynamic DPI, test purpose,
build scripts, packaging specifications and installer behavior.

Twelve source files received documentation-only changes:

- app.py
- data_validation.py
- o2_auth.py
- o2_client.py
- o2_parser.py
- build_application.py
- build_installer.py
- build_release.py
- prepare_build_env.py
- release_gates.py
- installer.iss
- test_security_regressions.py

The existing source privacy approval for o2_auth.py required
a separately authorized file SHA-256 update in privacy-review.json.
The reviewed source line and all other privacy policy bytes
were preserved. No new privacy exception was introduced.

Supplementary remediation B.3 completed the documentation of
the temporary 90 percent DPI scale, persistent browser profile
preference, deferred terminal callback exception propagation
and module-level regression test purpose.

All 31 working review topics were assessed as addressed or
already adequately documented during the semantic review.
These topics are not additional functional validations or
original audit findings.

### Technical verification

Final verification against the original documentation baseline:

- Source inventory: 621/621 files.
- Documentation files changed: 12.
- Approved privacy binding files changed: 1.
- Unchanged source files: 608.
- Structural Python AST comparisons excluding docstrings: 37/37 PASS.
- Compilation of modified Python files: 11/11 PASS.
- Installer changes: comments only.
- Existing privacy approval policy preserved after B.1-R1.

Structural AST comparison excludes docstrings and source
location attributes. It does not establish absolute behavioral
equivalence or independently prove runtime security.

The first C.2 source regression passed, but the privacy gate
failed because it was incorrectly invoked against a working
source directory containing an existing distribution.
Distribution findings were consequently evaluated in source scope.

The failed attempt and both original logs were preserved.
No distribution was deleted and no privacy rule was weakened.

C.2-R1 used an exact clean snapshot of all 621 source files,
without Git metadata or build output.

Final clean-snapshot verification:

- Source privacy gate: PASS.
- Reviewed source privacy findings: 18.
- Unittest methods: 732.
- Successful methods: 726.
- Skipped methods: 6.
- Failed methods: 0.
- Additional regression scripts: 5/5 PASS.
- Final snapshot integrity: 621/621 PASS.
- Final working source integrity: 621/621 PASS.
- Git identity and historical evidence: preserved.

### Evidence

Final technical verification:

    audit/DOCUMENTATION-AUDIT/windows/C.2-R1-regression/verification-evidence.json
    SHA256: 10caedd62439330c2833c47803d5d411f87a49088ad83df41ae1106472f0ac66

Supplementary documentation remediation:

    audit/DOCUMENTATION-AUDIT/windows/B.3-documentation-completion/documentation-evidence.json
    SHA256: 885e9ebfe19b167aec69511ad95eda35f0a43358956652e8c6e1fee0e595560b

Source regression log:

    audit/DOCUMENTATION-AUDIT/windows/C.2-R1-regression/source-regression.log
    SHA256: d184d147ebddccbf3b324d3f14ecc193e482f86eecde81d2da4487229ca9c04f

Source privacy log:

    audit/DOCUMENTATION-AUDIT/windows/C.2-R1-regression/source-privacy.log
    SHA256: 8862b450830051192be2952cccbf2d645cbd302856a82b6a2345892c7a557e55

### Limitations and remaining release gates

- Semantic documentation review was performed by the assistant
  using the exported sources and recorded documentation diffs.
  It is not an independent external audit.
- Six unittest methods were skipped in the reference Windows
  environment and are not counted as successful executions.
- Installer compilation was not repeated during this audit.
- Final packaged runtime and live O2 acceptance were not
  performed during this audit.
- The previous installer candidate predates the final
  documentation state and is not the final release artifact.
- Final source binding, build evidence and release tag binding
  remain pending.

The technical documentation audit is complete.
Formal closure requires explicit maintainer acceptance.

Accepted audit counters remain unchanged:

- Functional validations: 1648.
- Negative static validations: 40.
- Cumulative validations: 1688.
- Permanent regression methods: 732.
- Closed original findings: 19/20.
- Remaining original findings: 1/20.

Repeated regression checks are not counted again.

TEST-01 remains the only open original audit finding.
SEC-05 remains CLOSED outside the original finding count.
LINUX-GUI-01 remains deferred and open outside that count.

Next stage after formal documentation audit closure: TEST-01.

No new independent audit score is claimed.
No commit, push, tag or release is authorized by this record.

Release status: HOLD.


## Source-code documentation audit - formal closure (2026-12-26)

Stage: DOCUMENTATION AUDIT.
Status: CLOSED.
Technical verification: PASS.
Maintainer acceptance: APPROVED.
Acceptance date: 2026-12-26.

The maintainer explicitly approved formal closure with all
six documented limitations and authorized creation of the
D.2 closure manifest.

Accepted limitations:

- Semantic documentation review was performed by the assistant using exported sources and recorded diffs; it was not an independent external audit.
- Structural AST comparison excluding docstrings and successful regression tests do not establish absolute behavioral equivalence.
- Six unittest methods were skipped in the reference Windows environment.
- Installer compilation was not repeated during the documentation audit.
- Final packaged runtime and live O2 acceptance were not performed during this stage.
- The previous installer candidate predates the final documentation state. Final build and release artifact binding remain pending.

The documentation audit is complete at the source level.

Final technical verification established:

- Semantic review of 48 project-owned files and 12,620 source lines.
- All 31 working documentation review topics addressed.
- Structural AST comparisons excluding docstrings: 37/37 PASS.
- Compilation of modified Python files: 11/11 PASS.
- Clean-snapshot source privacy gate: PASS.
- Reviewed source privacy findings: 18.
- Unittest methods: 732.
- Successful methods: 726.
- Skipped methods: 6.
- Failed methods: 0.
- Additional regression scripts: 5/5 PASS.

The initial unsuccessful C.2 privacy invocation and its
successful clean-snapshot correction C.2-R1 remain preserved.
No privacy rule was weakened and no new exception was added.

Final documentation audit changes relative to its baseline:

- Source documentation files: 12.
- Authorized privacy binding file: 1.
- Project documentation files: 8.
- Total changed files: 21.
- Unchanged files: 600.
- Total source inventory: 621.

Technical verification evidence:

    audit/DOCUMENTATION-AUDIT/windows/C.2-R1-regression/verification-evidence.json
    SHA256: 10caedd62439330c2833c47803d5d411f87a49088ad83df41ae1106472f0ac66

Preceding project documentation evidence:

    audit/DOCUMENTATION-AUDIT/windows/D.1-documentation/documentation-evidence.json
    SHA256: c98615f3fca916d81895f87111da35c831e59f762d654cc710d95548df6072d8

Closure manifest:

    audit/DOCUMENTATION-AUDIT/windows/closure-manifest.DOCUMENTATION-AUDIT.D2.json

Accepted audit counters remain unchanged:

- Functional validations: 1648.
- Negative static validations: 40.
- Cumulative validations: 1688.
- Permanent regression methods: 732.
- Closed original findings: 19/20.
- Remaining original findings: 1/20.

Repeated validations are not counted again.

DOCUMENTATION AUDIT is a separate completed task and does
not increase the original audit finding count.

TEST-01 remains the only open original audit finding.
SEC-05 remains CLOSED outside the original finding count.
LINUX-GUI-01 remains deferred and open outside that count.

Next stage: TEST-01.

Final build, packaged runtime acceptance, live O2 acceptance
and release artifact binding remain pending.

Historical evidence remains unchanged.
No new independent audit score is claimed.
No commit, push, tag or release is authorized.

Release status: HOLD.


## TEST-01 acceptance checkpoint - 2026-12-27

Preparation, final build and packaged acceptance are complete.
The maintainer accepted the documented limitations.
Formal TEST-01 closure remains pending D.3.

Accepted counters remain unchanged:

- Functional validations: 1648.
- Negative static validations: 40.
- Cumulative validations: 1688.
- Permanent regression methods: 732.
- Final build regression: 726 PASS, 6 SKIP, 0 FAIL.
- Additional regression scripts: 5/5 PASS.
- Original findings closed: 19/20, pending TEST-01 closure.

Release status: HOLD.

### Packaged acceptance

| Item | Result |
|---|---|
| C.1 Prerequisites and clean installation | CLOSED WITH NOTES |
| C.2 First launch and live account | CLOSED WITH NOTES |
| C.3 Sandbox and credential protection | CLOSED WITH NOTES |
| C.4 Account reset, cache and logout | CLOSED |
| C.5 Offline, timeout, worker and data handling | CLOSED WITH NOTES |
| C.6 GUI, repeated refresh and DPI | CLOSED |
| C.7 Upgrade, reinstall and uninstall | CLOSED |
| C.8 License inventory and library replacement | CLOSED WITH NOTES |

Windows 11:

- Clean installation and installed payload verification.
- Live O2 authentication and data comparison approved by maintainer.
- Credential target presence and settings field names checked.
- Visible Edge operation confirmed.
- Account rediscovery, logout and subsequent login confirmed.
- Logout removed credential targets, cached data and browser profile.
- Offline data preservation and recovery confirmed.
- Pause, resume and repeated manual refresh confirmed.
- Theme, language, widget scale, interval and position tested.
- Dynamic DPI and settings persistence approved.
- Same-version reinstall and subsequent live operation confirmed.
- About dialog and license directory access confirmed.

Windows 10:

- Missing and outdated x64 runtime correctly rejected.
- Supported Microsoft runtime installed successfully.
- Clean installation with English localization completed.
- Installed payload verified against all 885 distribution entries.
- Standard uninstall and released 1.1.0 installation completed.
- Upgrade from 1.1.0 to 1.1.1 approved by maintainer.
- Login, settings, autostart and live operation preserved on upgrade.

Manual confirmations are distinguished from machine-generated evidence.
Repeated regressions and carried-forward evidence do not increase
the accepted validation counters.

### Accepted limitations and evidence boundaries

- Native sandbox token measurements originate from earlier SEC-01
  packaged testing. They were not repeated on the final installer.
- Credential inspection used target presence and settings field names,
  not secret values or exhaustive content inspection.
- Independent second-account and live MFA scenarios were not established.
- Demo isolation has historical automated evidence. Final packaged demo
  acceptance was not performed; absence from the GUI does not establish
  absence of a command-line implementation.
- Worker lifecycle, parser validation and cooperative request budgets
  retain automated regression evidence. A hard wall-clock deadline
  for every blocking operation is not established.
- Repeated manual refresh was confirmed, but a dedicated 100-refresh
  resource, handle and thread stability measurement was not performed.
- Windows 11 first launch occurred through the installer. The original
  installer exit code was not recovered; success was verified from
  the installation log and installed payload.
- Prerequisite refusal was tested. Opening the offered download link
  directly from the prerequisite dialog was not exercised.
- Post-upgrade obsolete DLL inventory was not independently measured.
- License replacement evidence is carried forward from LIC-01.
  Modified-library replacement was not independently demonstrated.
  No comprehensive legal compliance certification is claimed.
- Privacy scanning remains heuristic.
- Bit-for-bit reproducibility is not established.
- Linux source-level evidence does not establish Linux packaged support.
- Release artifact binding to a final Git tag remains pending.
- SEC-05 remains closed outside the original finding count.
- LINUX-GUI-01 remains deferred and open outside that count.

Unexecuted scenarios must not be reported as PASS.
These boundaries are retained for formal D.3 acceptance.

### Final build identity

- Installer: DatamanieWidget-Setup-1.1.1.exe
- Size: 53296316 bytes.
- SHA256: a87e7d06a57ed9ed81f6ab1ff7539c225d318964a7d3b1750dcc9e27b10e22cc
- Build manifest SHA256: 04c0e23e7692d56862ac6f53bfb2e9b746fd1b54e2c81114424c4d909645ac2f
- Installer signature: NotSigned; previously accepted risk.
- Distribution inventory: 885 files, 198338937 bytes.
- Source snapshot inventory: 621 files.
- Controlled dependency inventory: 22 packages.

Evidence paths are relative to the project workspace:

- audit/TEST-01/windows/A.3-preparation/preparation-evidence.json
- audit/TEST-01/windows/B.1-final-release/snapshot-evidence.json
- audit/TEST-01/windows/B.1-final-release/B.2-build-evidence.json
- audit/TEST-01/windows/B.1-final-release/B.3-integrity/final-build-closure.json
- audit/TEST-01/windows/C.1.3-clean-install/
- audit/TEST-01/windows/C.1-Windows10-evidence/

The final-build-closure.json SHA256 is
71ca395d8ed15805e6e0a5449abbcad5ee57e4481b7c7323812f9afe9a358678.

These documents are updated after the final build.
The installer retains its original embedded documentation.
The final artifact and historical manifests remain unchanged.

## BLOCK B.10.D - Windows frozen offline classification remediation

- Original finding: the frozen application reported `other` for a confirmed offline navigation failure.
- Diagnostic evidence: Chromium supplied `ERR_INTERNET_DISCONNECTED` without the expected `Page.goto:` prefix.
- Correction: recognize the exact network token on the first exception line at the navigation boundary.
- Targeted regression: 194/194 PASS (15.911 seconds).
- Frozen candidate build: PASS.
- Manual Windows 11 acceptance: 7/7 PASS, including online operation, offline classification, retained data, recovery and shutdown.
- Candidate executable SHA-256: `268791887fffb3b147e23042d9676df228fa15a0353dc8460fec139ffc7f87ca`.
- Production integration: verified identical candidate source hashes and preserved original backups.
- Evidence: `development-tests/1.1.2/BLOCK-B/B.9/final-7476dc6a8c97414dbcdfd3374b08e73e/`.
- Final release build and Windows 10 acceptance: pending.
- Release status: HOLD.

## Block B - Windows acceptance at closure

The final Windows 1.2.0 candidate passed the controlled build,
applicable automated regression and packaged acceptance on
Windows 10 and Windows 11. See [Block B acceptance](BLOCK_B_ACCEPTANCE.md)
for exact artifact identities, results and verification limitations.

Earlier pending Windows acceptance statements are historical.
Block C subsequently completed Linux revalidation. Block D ended incomplete.
Release status: HOLD.


## Block C - Current four-platform acceptance status

Targeted Linux revalidation following Block B is complete.
The current 1.2.0 candidates passed applicable automated
regression and packaged acceptance on all four supported
target environments.

See [BLOCK_C_ACCEPTANCE.md](BLOCK_C_ACCEPTANCE.md) for the
current artifact identities, verification results, evidence
references and limitations.

Earlier pending Linux revalidation statements are historical.
The original accepted artifacts and historical evidence
remain unchanged.

Block D ended incomplete. Independent clean-clone reproduction remains unverified.
See [release strategy](ROADMAP.md#release-strategy) for the publication decision.

Release status: HOLD.

Current Linux package integrity: 289/289 MD5 entries passed.
Historical Linux module identity: 4/4 passed.
Targeted packaged acceptance: Cinnamon 10/10 and Xfce 10/10.
Consolidated Block C evidence inventory: 258 files verified.
Pre-documentation source baseline: 670/670 files identical.
