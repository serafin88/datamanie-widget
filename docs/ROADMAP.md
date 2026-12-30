# Datamanie Widget — Development Roadmap

Last updated: 2026-12-30

## Release strategy

- 1.1.0: first public bilingual Windows release.
- 1.1.1: previous public Windows release.
- 1.2.0: selected for public distribution on 2026-12-30.
- 1.3.0: planned subsequent feature development.

Blocks A–C closed with technical acceptance. The external Block C closure
record supersedes pending closure language in the original snapshot.
The maintainer selected 1.2.0 despite the incomplete independent audit.
This decision supersedes the version plan in the original audit mandate.

Publication requires separate maintainer authorization.

**Release status: HOLD.**

## Supported platform scope

The following platforms constitute the approved target matrix.

| Platform | Architecture | Environment |
|---|---|---|
| Windows 10 | x64 | Native Windows desktop |
| Windows 11 | x64 | Native Windows desktop |
| Linux Mint 27 | amd64 | Cinnamon X11 |
| Linux Mint 27 | amd64 | Xfce X11 |

Target support does not imply final release acceptance.

Other Linux distributions, Wayland, Chromium Snap and RPM
packaging are outside the approved support scope.

Linux uses native DEB packaging, system Python, Qt, Node.js,
Chromium and OS credential storage, with a private Playwright
Python runtime and matching driver.

The Chromium minimum version remains 159.
Windows retains the Microsoft Edge browser channel.

Existing security boundaries remain mandatory.

## Development stages

| Stage | Status |
|---|---|
| START-01 | CLOSED |
| UNINSTALL-01 | CLOSED |
| AUTOSTART-01 | CLOSED WITH NOTES |
| UNINSTALL-02 | CLOSED |
| NETWORK-01 | CLOSED |
| VALIDITY-01 | CLOSED |
| MENU-01 | CLOSED |
| TRAY-01 | CLOSED |
| TRAY-02 | CLOSED |
| TRAY-03 | CLOSED |
| AUTH-01 | CLOSED |
| STATUS-01 | CLOSED WITH NOTES |
| DOC-WARN-01 | CLOSED; compiled Windows warning verified |
| REFRESH-01 | CLOSED |
| AUTH-02 | CLOSED |
| CREDENTIALS-01 | CLOSED |
| LINUX-01 | CLOSED |
| Optional compatibility experiments | CLOSED |
| DOCVER-01 | CLOSED |
| REGRESSION-11.LINUX | CLOSED / PASS |
| BUILD-01.LINUX | CLOSED / PASS |
| ACCEPTANCE-01.LINUX | CLOSED / ACCEPTED |
| DOCVER-02 | CLOSED / PASS |
| Final Windows regression, build and acceptance | CLOSED / PASS |
| Targeted Linux revalidation | CLOSED / PASS |
| Independent audit | INCOMPLETE |
| Audit remediation | Not initiated |
| Public release | HOLD |

Stage closure applies to its recorded scope and evidence.
Historical limitations and residual risks remain applicable.

## Linux development acceptance

Reference package: datamanie-widget_1.1.1+dev9_amd64.deb

SHA-256:
498dfed6be323c41b740574ee2ecac245fde004fa9a9e0528ad7493eb4b3398a

| Environment | Result |
|---|---|
| Linux Mint 27 Cinnamon X11 | ACCEPTED |
| Linux Mint 27 Xfce X11 | ACCEPTED |

Mandatory Linux development matrix: 2/2 accepted.

Final version 1.2.0 Linux package acceptance is complete.
The development dev9 artifact remains a separate historical
acceptance checkpoint.

Optional compatibility investigations were completed and
closed without extending the supported platform scope.

No production dependency minimums were reduced.

## Linux acceptance — Block C

The Block C candidate is `datamanie-widget_1.2.0_amd64.deb` (2,407,880 bytes,
289 regular files). SHA-256:

    81c1cefc441db77e6a368863d6c1228b8092db7afe9818b25848eae570b20568

The earlier package used the same filename. Its results apply only to that build.

Block C recorded 1,439/1,439 passing Linux tests across 32 modules and 5/5 standalone scripts.

### Earlier Linux acceptance — before Block C

Accepted package: datamanie-widget_1.2.0_amd64.deb

SHA-256:
6c6283edd1ad178f3b87cb213d35486897e28a8ac4c5bd61d511474beb0df583

| Environment | Result |
|---|---|
| Linux Mint 27 Cinnamon X11 amd64 | ACCEPTED |
| Linux Mint 27 Xfce X11 amd64 | ACCEPTED |

- Linux source regression: 1397/1397 passed.
- Standalone regression scripts: 5/5 passed.
- Permanent Linux regression runner: verified.
- Installed package inventory: 287 files.
- Same-environment DEB builds: byte-identical.
- Independent payload reconstructions: 2/2 passed.
- Reference payload comparison: 241/241 files matched.

The accepted DEB remains immutable. Subsequent documentation
and build-tool additions do not alter its recorded identity.

Independent clean-clone reproduction remains unverified.

See [FINAL_ACCEPTANCE.md](FINAL_ACCEPTANCE.md),
[TEST_REPORT.md](TEST_REPORT.md) and [BUILD.md](BUILD.md).

## Execution history

Work is grouped by operating system to minimize host reboots.

### Block A — Linux host

- [x] Consolidate current project documentation.
- [x] Update architecture and Linux distribution documentation.
- [x] Update English and Czech README and user guides.
- [x] Update changelog and release documentation.
- [x] Implement the previously approved Windows installer warning.
- [x] Coordinate application and package versioning to 1.2.0.
- [x] Verify source consistency and run applicable Linux regressions.
- [x] Build the final Linux DEB candidate.
- [x] Accept the final package on Cinnamon X11 and Xfce X11.
- [x] Implement and verify independent Playwright payload reconstruction.
- [x] Document the native Linux build procedure.
- [x] Consolidate Linux regression and acceptance records.
- [x] Document system dependency retention in both user guides.
- [x] Record subsequent feature development requirements.
- [x] Complete DOCVER-02 final verification and close Block A.

The Windows installer warning has been implemented at source
level. Compilation and practical verification belong to Block B.

### Block B — Windows host

**TESTDOC-01 - Test contract documentation:** The [test contract reference](TEST_CONTRACTS.md) is available for all 32 unittest modules and five standalone regression scripts. Review affected contracts before implementation changes and update the documentation alongside test changes. The inventory is complete against the release-gate lists; production-binding analysis is source-derived from the tests and is not an exhaustive independent production-code audit. This documentation does not change release acceptance criteria or the release HOLD.

Status: CLOSED / PASS - Windows build, regression, packaged acceptance and evidence consolidation complete. Block C targeted Linux revalidation has also passed. Release HOLD.

- Verify the existing Windows development environment.
- Perform source GUI and cosmetic regression checks.
- Verify authentication and live data retrieval.
- Run the complete applicable Windows regression suite.
- Review wheelhouse integrity and privacy approval bindings.
- Produce the controlled Windows installer build.
- Verify the actual installer payload and exclusions.
- Complete Windows 11 packaged acceptance.
- Complete Windows 10 packaged acceptance and upgrade checks.
- Preserve all verification evidence.

Additional 1.2.0 scope approved during Block B:

- Windows notification area foreground tracking and regression coverage.
- Localized first-run warning concerning My O2 request limits,
  CAPTCHA and temporary access blocking.
- Partial SETUP-01.B implementation: manual reentry into the
  existing setup guide, without resetting retained preferences.
- HELP-01 implementation: local Czech and English HTML help
  opened in the default browser, including demo mode.
- Mandatory Windows help payload integrity validation.

The final Windows installer passed Windows 10 and Windows 11
acceptance. Block C subsequently passed targeted Linux regression,
a fresh DEB build, same-environment reproducibility and packaged
acceptance on Cinnamon X11 and Xfce X11.

### Block C — Closed

Four-platform evidence was consolidated and the original audit snapshot
prepared. The accepted binaries predate the final documentation edits.

### Block D — Independent audit (INCOMPLETE)

The partial report records successful input integrity checks. Independent
regression did not finish. Security, dependencies, documentation and project
transferability were not fully assessed. No independent approval was issued.
The maintainer ended the audit without a further remediation stage.
See [release checklist](RELEASE_CHECKLIST.md) for publication tasks.


## Historical evidence

The original roadmap is preserved byte-for-byte in
[ROADMAP_HISTORY.md](ROADMAP_HISTORY.md).

Historical audit findings, accepted residual risks,
validation counters, evidence references and checksum
records retain their original meaning.

This roadmap does not reopen previously closed findings,
claim new audit results or authorize publication.

No commit, push, tag or release is authorized by this record.

## Original independent audit objectives

The version 1.2.0 independent audit has two equally
important objectives:

- Proportionate application and distribution security.
- Independent project takeover from the Git repository.

Documentation, source comments, architectural rationale,
build instructions and independently executable tests
are explicit audit subjects.

The authoritative audit scope and acceptance criteria are
defined in [AUDIT_SCOPE_1.2.0.md](AUDIT_SCOPE_1.2.0.md).

## Planned feature development — 1.3.0

These requirements belong to subsequent feature development,
after the planned 1.2.0 release.

They do not authorize production changes within the current
1.2.x development and audit scope.

The supported platform matrix and existing security invariants
remain unchanged unless separately reviewed and approved.

### SETUP-01.A — Existing Settings Recovery

Status: PLANNED — maintainer-approved functional requirements.

Provide a consistent first-run recovery workflow on Windows
and Linux when retained settings are detected after reinstall.

Requirements:

- Offer retention of existing preferences or restoration of
  default preferences through the application setup wizard.
- Select retention as the default option.
- Do not display this recovery choice during ordinary startup
  or a normal application upgrade.
- Use the ordinary setup workflow after a clean installation
  or complete removal of the application profile.
- Extend retained preferences to include widget position and
  the automatic startup preference.
- Validate the retained widget position against the currently
  available displays and usable desktop geometry.
- Remove actual operating system autostart registration during
  uninstallation regardless of preference retention.
- Restore autostart registration after reinstall only when
  the retained preference is accepted.
- Keep preference recovery separate from credential recovery.
- Do not retain account credentials, browser sessions or
  cached account data through the uninstall workflow.
- Preserve existing preferences if recovery is cancelled.
- Do not require elevated privileges for preference recovery.

The implementation must establish a reliable distinction
between ordinary upgrades and reinstalls with retained settings.

Exact persistence markers, migration rules and transactional
behavior require architectural review before implementation.

The current 1.2.0 Linux uninstall preference allowlist
remains unchanged.

### SETUP-01.B — Setup Wizard Reentry

Status: PARTIALLY IMPLEMENTED IN 1.2.0.

Manual reentry into the existing setup guide is implemented and source-tested. The complete settings recovery workflow and remaining wizard requirements stay planned for 1.3.0.

Provide an option in application settings to run the setup
wizard again.

Proposed implementation requirements:

- Provide Czech and English labels.
- Initialize the wizard using current preferences.
- Apply changes only through an accepted completion path.
- Preserve existing preferences when cancelled.
- Do not automatically delete account credentials or reset
  browser sessions merely because the wizard was opened.

The final user interface and state transition contract
require review before implementation.

### HELP-01 — Integrated User Help

Status: IMPLEMENTED IN 1.2.0 — Windows and Linux packaged acceptance PASS.

The requirements below are retained for traceability. Local Czech and English HTML assets are included in both packaging definitions. The Windows pre-installer gate checks their exact paths and source SHA-256 identity.

Distribute a concise, understandable user manual with the
application and provide a Help action in the widget menu.

The manual must explain:

- Initial setup and account authentication.
- Displayed account information.
- Widget and notification area controls.
- Appearance, language and scaling preferences.
- Refresh behavior and automatic startup.
- Common problems and recovery procedures.
- Uninstallation and preference retention.
- System dependency retention during Linux uninstallation.

The Linux dependency explanation must distinguish widget
removal from optional system-wide APT dependency cleanup.

It must recommend reviewing a simulation before any
optional dependency removal and explain that autoremove
is not limited to Datamanie Widget dependencies.

Proposed implementation:

- Local HTML documentation available without internet access.
- Czech and English versions selected by application language.
- Open the local manual using the default browser.
- Place the Help action above About in the widget menu.
- Share the help implementation across supported platforms.
- Avoid introducing additional runtime dependencies.

The existing detailed repository documentation remains
separate from the concise installed user manual.

Final format, menu placement and integration details
require review before implementation.

### INSTANCE-01 — Duplicate Instance Notification

Status: PLANNED — maintainer-requested feature.

Inform the user when a manual launch is rejected because
another application instance is already running.

Proposed English message:

    The application is already running.
    You can find it in the notification area.

Proposed Czech message:

    Aplikace je již spuštěna.
    Najdete ji v oznamovací oblasti hlavního panelu.

Preserve the existing single-instance protection mechanism.

The proposed notification should not interrupt automatic
startup or unattended launch workflows.

Notification delivery, launch-context detection and
platform-specific behavior require architectural review.

### Future development acceptance

Each feature requires an approved implementation contract,
bilingual documentation, relevant permanent regression tests
and practical acceptance on the supported platform matrix.

No feature in this section is implemented or accepted merely
because it is recorded in the roadmap.

Version 1.3.0 remains planned. No publication is authorized.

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

Release status: HOLD.

Block C technical acceptance and evidence consolidation:
PASS. Snapshot preparation completed before Block D.
