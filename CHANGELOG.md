# Changelog

## 1.3.0

### SETUP-01

- Added a bilingual wizard for initial setup, upgrades and reinstalls.
- Moved automatic startup selection into the application.
- Added optional position and startup preference retention during cleanup.

- Unified application window icons for dialogs; targeted Windows GUI regression passed (121 tests).
- Windows 10 and 11 development installer acceptance passed; final 1.3.0 Windows build and Windows 10 practical checks passed.

### INSTANCE-01

- Manual duplicate launches display a localized information dialog; automatic launches using `--autostart` remain silent.
- Linux demo instances now share a separate runtime lock while retaining isolated temporary profiles.
- Recognize legacy startup commands and migrate exact managed registrations without enabling previously disabled startup.
- Linux source regression: 1461/1461 tests and 5/5 standalone scripts passed; isolated migration acceptance: 6/6.
- Windows source regression: 1461 tests (1180 passed, 281 skipped), 5/5 standalone scripts passed; practical duplicate-launch and mutex lifecycle acceptance passed.
- Final Linux build and Xfce/Cinnamon practical checks passed. See [known limitations](docs/KNOWN_ISSUES.md).

### DEMO-01

- Use clearly synthetic demo values: 33.3 GB remaining of 100 GB, standard credit 333 CZK, bonus credit 33 CZK and expiry date 3 March 3333.
- Display the synthetic number 999 333 333 in the localized demo footer.
- Preserve production account handling and demo isolation.
- Windows targeted regression and visual acceptance passed; Linux final source regression passed; Xfce packaged demo operation was confirmed by the maintainer, without a separate detailed visual regression.

## 1.2.0 — 2026-12-30

Public release candidate for Windows and native Linux.

### Highlights

- Added native Linux amd64 DEB packaging.
- Added Linux X11 notification-area integration and activation.
- Improved Windows notification-area activation and focus handling.
- Improved automatic startup and uninstallation.
- Improved network failure classification and refresh handling.
- Improved package validity and credit presentation.
- Improved authentication protection and credential lifecycle.
- Added bilingual local HTML help.
- Added localized first-run setup guidance.
- Expanded regression coverage and source inventory tooling.
- Consolidated architecture and bilingual documentation.

### Verified environments

- Windows 10 x64.
- Windows 11 x64.
- Linux Mint 27 Cinnamon X11 amd64.
- Linux Mint 27 Xfce X11 amd64.

### Verification

- Linux regression: 1439 passed, no failures or skips.
- Windows regression: 1180 passed, 259 skipped, no failures.
- Five standalone regression scripts passed on each platform.
- Final targeted Windows 11 acceptance: 10/10.
- Windows 10 practical acceptance: 40/40.
- Final targeted Cinnamon and Xfce acceptance: 10/10 each.
- Two Linux DEB builds were byte-identical in the same
  controlled build environment.
- Final distribution artifact integrity verified.

### Limitations

- The Windows installer is unsigned.
- Wayland-specific activation is not validated.
- Independent clean-environment build reproduction is not established.
- The independent audit was discontinued before completion.
  Maintainer technical acceptance is not an independent
  security certification.

Version 1.2.0 was selected for public release by the maintainer.
The previously planned 1.2.1 publication path is superseded.

## Historical records

All original entries below are preserved without modification.
Their version labels, pending tasks, audit counters and release
decisions describe their respective historical checkpoints.

They must not be interpreted as the current development status
or as acceptance evidence for a subsequently modified build.

# Changelog

## LINUX-01 development checkpoint - 2026-12-28

### Native Linux uninstall corrections

- Added the bundled application window icon to all uninstall
  warning dialogs.
- Added fixed, non-sensitive standard-error diagnostics for
  credential deletion and verification failures.
- Added conditional keyring-unlock guidance to the localized
  cleanup failure message.
- Preserved credential storage backends, cleanup ordering,
  persistent reset barriers, return codes and package removal
  prerequisites. No automatic destructive retry was introduced.
- Added two permanent Qt warning-icon tests covering ten
  scenarios and seven permanent credential diagnostic tests.
- Integrated uninstall, session, credential and authentication
  regression: 352/352 passed.
- Qt icon comparisons: 84/84 passed.
- Installed dev8 removal with retained preferences succeeded
  after an initial cleanup failure and subsequent retry.
  Only the five allowed general preferences remained.
  Credential absence and disabled autostart were confirmed.
- The credential store requested its unlock password during
  follow-up investigation. The original failure cause was not
  conclusively established.
- The installed dev8 tray activation correction was accepted
  on Cinnamon X11.
- Current regression runner registration: 31 unittest modules
  and five standalone regression scripts.
- Installed dev9 acceptance, complete removal, Xfce testing
  and native Windows regression remain pending.


### Linux X11 tray activation correction

- Added an optional checked XCB activation backend for explicit
  notification-area interaction on Linux X11.
- Preserved Qt fallback, window flags, visibility preferences,
  automatic recovery and account lifecycle behavior.
- Added the libxcb1 runtime dependency and packaged tray_linux.py.
- Added 10 integration tests and 29 isolated native backend tests.
- Combined tray regression: 85/85 passed.
- Related GUI, worker, credential, session and authentication
  regression: 338/338 passed.
- Practical XCB candidate testing passed on Cinnamon X11.
- Installed-package tray activation acceptance passed on Cinnamon X11.
  Xfce and native Windows regression remain pending.
  Wayland-specific activation remains deferred.


Unreleased development work targeting version 1.2.0.

- Added guarded migration of legacy Linux profile directory
  permissions for eligible user-private groups.
- Added a fixed startup failure diagnostic when Linux instance
  lock initialization fails.
- Added the application icon to the native Linux uninstall dialog.
- Shortened the Czech authentication-protection footer while
  preserving the English text and full status tooltip.
- Added permanent regression coverage for these corrections.
- Integrated the static source inventory tooling and its tests
  into the development workflow.
- Completed the explicit release regression runner configuration:
  30 unittest modules and five standalone regression scripts.

Verification evidence:

- Integrated Linux regression: 666/666 tests passed.
- Standalone localization: 21/21 checks passed.
- Real offscreen Qt footer geometry: 28/28 language, scale
  and rendering-path combinations passed.
- The complete runner configuration has not yet been executed
  natively on Windows.

Remaining acceptance:

- Reproducible development package build and installed runtime.
- Native Cinnamon and Xfce interaction checks.
- Native Windows regression and packaged runtime verification.
- Practical uninstall acceptance.

This checkpoint is not a public release or an independent
security audit. Legacy permission migration does not establish
historical profile integrity.


## 1.1.1 — planned security and stability update (unreleased)

- Planned: address independent-audit findings, with priority for Chromium sandboxing and account/session CLI reset safety.
- Planned: targeted native vulnerability review and LGPL correspondence verification; focused regression tests; CI build automation.
- Documentation records the maintainer-run post-release inventory and selected Authenticode/timestamp checks of v1.1.0; these checks do not close DEP-02 or LIC-01.
- Added strict validation of configuration, cached account data and worker results.
- Improved account session protection, persistent reset barriers and verified local cleanup.
- Added localized account-blocking messages and recovery guidance.
- Improved numeric and timestamp handling, including extreme finite values.
- The displayed total data allowance now follows validated account data instead of a fixed 100 GB label. Long allowance values are shortened visually with complete values available in tooltips.
- Expanded automated regression coverage.
- CODE-01 is closed at source implementation level following validation and documentation review.
- Added worker generation tracking, sender identity checks and rejection of stale or duplicate terminal signals.
- Added session revalidation before accepting worker results and errors.
- Improved pause/resume, deferred refresh, account transition guards and safe worker ownership release during shutdown.
- Expanded the permanent suite to 348 unittest cases and five additional regression scripts. All ten source regression files passed.
- CODE-02 is closed at source implementation level following implementation, complete source regression and documentation consistency review. Remaining audit gates and final packaged runtime acceptance are pending. Release 1.1.1 remains on hold.
- Introduced a shared monotonic request budget, cooperative cancellation, deadline-aware operation timeouts and bounded polling waits across the worker and authentication flow.
- Centralized terminal signal publication after resource cleanup and preserved primary failures during secondary cleanup errors.
- Expanded source regression to 451 permanent unittest cases and five additional regression scripts. All 13 regression files passed.
- CODE-03C is closed at source implementation level following implementation, complete source regression and documentation acceptance. Final packaged runtime acceptance remains pending.
- Hardened response callback handling, deadline and cancellation checkpoints, transport failure classification and cleanup boundaries.
- Added temporary exponential refresh backoff for typed transient failures without changing the configured refresh interval.
- CODE-03D implementation and complete source regression passed: 555 permanent unittest cases and five additional regression scripts. CODE-03 is closed at source implementation level. Final packaged runtime acceptance remains pending.

- Separated O2 communication and response interpretation into independent client and parser modules with an explicit internal data contract.
- Hardened HTTPS origin validation and rejected redirected API responses and direct-fetch redirects (SEC-03).
- Expanded the permanent regression suite to 639 unittest cases and five additional regression scripts. All 15 source regression files passed.
- CODE-04 is closed at source implementation level following implementation, complete source regression, integration checks and documentation acceptance. Packaged runtime acceptance remains pending.

- Fixed demo crash-report isolation: exceptions escaping `run_gui()` are reported before restoring live paths; failure returns exit code 1.
- Added four permanent crash-isolation scenarios to the existing demo regression script. All 15 source regression files passed.
- CODE-05 is closed at source implementation level following documentation acceptance. Release 1.1.1 remains on hold.

- Replaced substring-based error classification with a shared typed error contract, preserving the existing 14 localized labels and separating public error categories from transient retry metadata.
- Distinguished confirmed subscription mismatches from invalid or ambiguous response data and unknown HTTP or transport failures.
- Clarified automatic discovery as a non-checkable rediscovery command in both languages; the optional phone filter remains independent.
- Added 23 permanent worker unittest methods and expanded the existing menu and error regression scripts. Applied source regression: 662/662 unittest methods and 5/5 scripts (15/15 files).
- Limited live Windows source testing succeeded on the maintainer's existing O2 account; full live failure coverage and packaged runtime acceptance remain pending.
- CODE-06 is closed at source implementation level. Release 1.1.1 remains on hold.

- Added typed, bounded diagnostic and crash logging, rotation, coordinated storage access, localized opening warnings and log clearing.
- Hardened log inspection against unsafe paths, including ancestor links and Windows junctions.
- SEC-04 is formally closed at source implementation level. Its accepted checkpoint contained 709 permanent methods and five scripts.
- Hardened application-controlled text rendering: central widget labels and four explicit message boxes use plain text; all eleven tooltip setters use escaped text with controlled line breaks.
- Added static font-loading and text-format guardrails, four negative static scenarios and five permanent GUI regression methods.
- DEP-01 source mitigation regression is accepted: 1589 cumulative validations and 714 permanent methods. Qt/PySide6 remains at 6.12.1; the underlying native vulnerability is not fixed by these changes. DEP-01 remains OPEN and release 1.1.1 remains on hold.

- Excluded seven unnecessary Qt Network native components from Windows packaging; retained the software OpenGL renderer exclusion.
- Added recursive distribution guards and permanent static regression coverage. Six negative mutations were rejected as expected; 1595 cumulative validations and 714 permanent methods are accepted.
- Clean experimental packaging and two live O2 refreshes with an existing profile passed. DEP-02 remains OPEN; final installer and complete native review remain pending. Release 1.1.1 remains on hold.
- Compared local provenance for all 58 remaining native files and collected embedded runtime version evidence.
- Corrected license collection for tomli 2.5.0 (MIT); verified the exact license in an isolated distribution.
- Added permanent license collector policy checks and three negative static validations. Current cumulative count: 1598; 714 permanent methods. DEP-02 and LIC-01 remain OPEN.

## 1.1.0 — first public release (24 December 2026)

- Public Windows release with installer, checksum files and four Qt/PySide source archives.
- Bilingual widget and installer, shared runtime, localized confirmations and English diagnostics.
- MIT project license, reference dependency lock, automated notice collection and bilingual quick guides.
- Existing TEST9 runtime behavior retained except version label.
- Independent static audit on 24 December 2026: CONDITIONAL PASS (72/100), 19 open findings. See [release status](docs/RELEASE_STATUS_1.1.0.md). This audit does not independently validate the released installer.

## Earlier development history

The following entries describe the state and open gates **at the time of development**, not the current public-release status.

### 1.0.18 — TEST8
- Localized pre-install cancellation and uninstall preference confirmations. Native Windows dialogs may still use the OS language. Windows compilation and interaction tests pending at that stage.

### 1.0.18 — TEST7
- Standardized new diagnostic messages in English; existing log entries are retained.
- Added combined release build and installer distribution checks.
- Retained TEST6 shared runtime and icon.

### 1.0.17 — development
- Added first-run guidance, optional Windows autostart and proportional widget scaling.
- Improved Czech dialogs and error labels; added session-reset failure diagnostics.
- Standardized developer batch scripts and test output in English.
- Fixed widget clipping after dynamic Windows display scaling changes.
- Expanded developer documentation.

Earlier development notes are preserved in [historical Czech documentation](docs/DEVELOPMENT_HISTORY.cs.md). The consolidated RC work required the system MSVC runtime, added About and LGPL notices, flattened the installation layout and provided a library-replacement guide; unresolved audit gates now appear in the release-status addendum.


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

### Release acceptance

- Completed controlled final Windows build.
- Completed Windows 10 and Windows 11 packaged acceptance.
- Verified installation payload integrity.
- Confirmed live account operation and upgrade from 1.1.0.
- Recorded accepted limitations and future development requirements.
- No production code changes during documentation closure.
- Publication remains on hold.
