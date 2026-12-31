# Known issues and limitations

Version 1.2.0 was published on 2026-12-30. Version 1.3.0 is feature-frozen; consult the official releases page for publication status. Earlier release HOLD statements below describe historical snapshots.

## SETUP-01 — 1.3.0 development

A missing or invalid event can suppress the installation choice. Use the
application settings menu. Repeated Linux configure operations can generate
a new prompt. Unknown startup ownership prevents automatic changes and
can prevent cleanup. Review both resources after an interrupted save.
Final package integrity and scoped Windows/Linux practical acceptance passed.
Silent Windows installation, actual credential deletion and complete preference
retention were not independently demonstrated in the final cycle.

## INSTANCE-01 — 1.3.0 open limitations

- Manual duplicate notification was absent in two initial live-lock fixture
  attempts; subsequent traced and direct launches displayed it. Root cause
  unknown. Notification is best-effort, not a guaranteed delivery mechanism.
- Notification language follows Qt system locale, not the saved widget language.
- Legacy automatic commands cannot be distinguished from manual launches until
  migrated; a duplicate before migration may display a dialog.
- Linux exchange, rollback and cleanup identity checks reduce collision risks
  but are not atomic conditional rename/unlink. Concurrent same-user changes
  can still race; recovery may leave a temporary entry. Windows registry
  check/write/delete operations likewise are not atomic compare-and-swap.
- Windows login-triggered startup and development installer acceptance passed.
  Linux login-triggered startup remains unverified; final packaged smoke checks passed.

## Release candidate 1.2.0 — 2026-12-30

The maintainer selected 1.2.0 for public distribution. Publication remains on HOLD
until separately authorized. The previous Windows release was 1.1.1.

Blocks A–C closed with technical acceptance on Windows 10 and 11 x64 and
Linux Mint 27 amd64 (Cinnamon and Xfce on X11). See [Windows evidence](BLOCK_B_ACCEPTANCE.md)
and [four-platform results](BLOCK_C_ACCEPTANCE.md).

Block D ended **INCOMPLETE**. The partial report records successful integrity
checks. Independent security and transferability assessments remain incomplete.
See the [release strategy](ROADMAP.md#release-strategy).

### Current development limitations

- Email/password authentication has been tested with one O2 account.
- The unofficial O2 interface may change without notice.
- Linux support is limited to the approved Mint 27 X11 environments.
- Other Linux distributions, Wayland, Chromium Snap and RPM
  packaging are outside the approved support scope.
- Dependency minimums do not guarantee compatibility with all
  future dependency versions.
- Automatic login or fingerprint authentication may leave
  the Linux credential store locked.
- Linux window activation remains subject to window-manager policy.
- Project-generated Windows executables remain unsigned.
- Two builds of the accepted Linux DEB were byte-identical
  in the same environment. Independent clean-clone and
  cross-environment reproducibility remain unverified.
- Technical acceptance covers the recorded scenarios only. The final Windows 11 run was targeted.
- Live authentication acceptance is limited to the tested account
  and does not establish compatibility with every O2 account.
- The accepted Linux DEB predates subsequent documentation and
  build-tool additions. Its recorded identity remains unchanged.
- Effective browser sandbox enforcement and native dependency
  vulnerability exposure require independent security review.

Historical native dependency risks require reassessment against
the actual dependencies and payload of the new builds.

No historical vulnerability is declared fixed merely because
the application or platform version has changed.

## Historical records

All original entries below are preserved without modification.
Their version labels, pending tasks, audit counters and release
decisions describe their respective historical checkpoints.

They must not be interpreted as the current development status
or as acceptance evidence for a subsequently modified build.

# Known limitations
Unofficial O2 interface may change; only one prepaid 100 GB account and email/password tested. Unsigned installer may trigger SmartScreen. Native Windows dialogs can follow OS language. DPI workaround may briefly clip or shift the widget. Linux not supported in this release.

## Current development limitations (1.1.1)

- External credential or configuration changes are detected at relevant validation boundaries, not continuously. Detection may be delayed while refresh is paused.
- Concurrent external editing of configuration files is not supported. Validation and temporary-file replacement do not constitute a cross-process transaction lock.
- A valid replacement of credentials in the OS keyring cannot currently be distinguished from the previous valid credential pair by credential-state classification alone.
- The current O2 parser selects one data balance, preferably the standard 100 GB allowance. Separate additional or promotional balances may be omitted. Their actual API representation remains unverified.
- The widget displays the allowance returned by the parser; dynamic display does not establish support for aggregation of multiple packages.
- Shared request deadlines and cooperative cancellation are implemented at source level, but synchronous Playwright operations and resource cleanup may still block. Shutdown may wait for the owned worker to finish.
- CODE-03D source implementation and isolated regression have passed. Synchronous driver communication, JavaScript evaluation, response body retrieval, keyring access and resource cleanup may still exceed the cooperative request deadline. Limited successful live O2 source refresh was subsequently reported under CODE-06; live cancellation, deadline failure paths and packaged runtime behavior remain unverified.
- Source-level validation and limited existing-account live checks do not replace final packaged Windows runtime, installer, broader live O2 or platform regression testing.

- Client/parser separation does not establish support for other operators or additional O2 tariff types.
- SEC-03 source checks restrict the implemented origin and API redirect boundaries. They do not establish complete browser network confinement or live browser enforcement. Direct-fetch redirect rejection may be reported through the existing network-error classification.
- Actual packaged module inclusion and remote GitHub Actions execution remain unverified.

- CODE-05 isolates ordinary exceptions escaping demo run_gui() at the production entry point. It does not guarantee isolation for arbitrary BaseException failures, forced termination or direct demo Widget construction outside main(). Packaged demo behavior remains unverified. SEC-04 source log controls have subsequently passed validation; packaged demo behavior remains unverified.

- CODE-06 uses typed error categories and evidence-based mismatch classification. Representative synthetic failures passed, but the complete range of real O2 payloads, authentication and failure paths is not established by those tests.
- Automatic rediscovery is an action, not an on/off switch. The phone filter remains independent. Explicit subscription selection through the GUI is not available; multi-account and fixed-reference live behavior remain unverified.
- Moje O2 was reported to show renewal time as well as date. The exact API field, time zone and presentation requirements require investigation; no renewal-time feature has been added.
- The reported live diagnostic excerpts contain structural response summaries, not a complete log/privacy audit. SEC-04 source controls passed; the sample review is not exhaustive.

- Existing log content is not retroactively sanitized. Review logs before sharing. External launch remains subject to a check-to-use race; cooperating locks do not prevent arbitrary external tampering. Clearing may partially fail and subsequent writes may recreate logs.
- Five Windows symbolic-link test methods remain NOT_RUN; separate real junction scenarios passed. Packaged logging, actual live crash and actual live clearing were not established by the final live checklist. Linux source regression does not establish Linux support.

## DEP-01 residual native Qt exposure

- Qt/PySide6 6.12.1 remains unchanged. The retained advisory identifies CVE-2026-124650 affecting native font processing.
- Application-controlled labels and explicit message boxes use plain text. Tooltip input is escaped before insertion into a fixed formatting wrapper. These are exposure-reduction measures, not a native Qt fix.
- The application does not explicitly load external font files, but Qt and the operating system may load installed fonts and fallback fonts. Complete font-loading isolation is not established.
- The static guard covers the reviewed production modules and call sites; it is not a general runtime API sandbox. Implicit Qt-created labels are not individually covered by the central-label assertion.
- Native exploit reproduction, current Linux regression, packaged runtime and final native dependency acceptance remain unverified. DEP-01 remains OPEN; DEP-02 remains separate. Release HOLD.

## DEP-02 distribution reduction limitations

- Qt Network exclusions passed clean experimental Windows packaging,
  demo GUI observation and two existing-profile live O2 refreshes.
- Fresh authentication, complete dynamic-loading analysis, current
  Linux regression, remote CI and final installer acceptance remain
  unverified.
- Qt Network removal does not remediate the retained native Qt font
  exposure or establish security clearance of other native components.
- DEP-02 remains OPEN pending complete native evidence review.


## SEC-01 packaged sandbox acceptance

SEC-01 is CLOSED following successful headless and visible
packaged runtime validation on Windows 10 with Microsoft Edge.
This does not establish exhaustive browser isolation or
sandbox escape resistance. See AUDIT.md and TEST_REPORT.md.

The historical DEP-01 and DEP-02 OPEN statements above are
superseded by their subsequent CLOSED_WITH_NOTES decisions.
Full documentation reconciliation remains a DOC-02 task.

## SEC-05 candidate - browser profile credential persistence

The visible Edge session displayed a password-saving prompt.
The application uses a persistent browser profile.

Potential credential storage outside the intended OS keyring
requires separate investigation. Actual password persistence
has not been verified. This is not a confirmed vulnerability.

Evaluate profile-local password manager, autofill and sync
controls while preserving required authentication, session
cookies and sandbox enforcement. Do not modify global Edge
policies without separate approval.

Review interaction with account reset and uninstall behavior.
Kiosk mode alone is not accepted as proof of prevention.

Candidate status: PENDING INVESTIGATION.
Not included in the existing 20-finding audit denominator.

## LINUX-GUI-01 - Header and status indicator overlap

- Observed on Linux during live authentication testing on 2026-12-26.
- In the invalid-credentials state, the red status indicator
  expands over the O2 DATAMANIE header and obscures part of it.
  The status text itself is also clipped.
- The observed problem is overlapping GUI elements, not simply
  insufficient space for the header text.
- The exact layout or stacking cause remains unverified.
- Future correction must prevent overlap and preserve complete
  visibility of both texts across supported languages, font sizes
  and display scaling settings.
- Status: OPEN - deferred to future Linux GUI development.
- No production code change has been made for this issue.
- No Windows release impact has been established.
- Linux remains unsupported in release 1.1.1 despite successful
  source-level regression and limited live runtime testing.
- This issue is outside the current security audit denominator.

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

The generic network failure message observed during offline testing
is deferred to ROADMAP 02. Last valid data remained available.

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

Block C required no production code, test implementation or
dependency changes. Previously documented limitations and
accepted residual risks remain applicable.

Targeted revalidation does not establish the absence of
additional defects or security findings.
