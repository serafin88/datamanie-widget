# Final acceptance

## Version 1.3.0 — current status

Final controlled Windows build C.7.E and native Linux build L.6 passed.
Final Windows 10 and Linux Mint 27 Xfce/Cinnamon X11 practical checks
were accepted in their recorded scope. Artifact integrity REL-01.A passed.
See [exact artifact and build source identities](BUILD.md#accepted-130-artifacts-and-source-inputs)
and [test report](TEST_REPORT.md) for limitations. Final Git binding and publication
remain separate steps. Historical records below retain their original meaning.

## Release candidate 1.2.0 — 2026-12-30

The maintainer selected 1.2.0 for public distribution. Publication remains on HOLD
until separately authorized. The previous Windows release was 1.1.1.

Blocks A–C closed with technical acceptance on Windows 10 and 11 x64 and
Linux Mint 27 amd64 (Cinnamon and Xfce on X11). See [Windows evidence](BLOCK_B_ACCEPTANCE.md)
and [four-platform results](BLOCK_C_ACCEPTANCE.md).

Block D ended **INCOMPLETE**. The partial report records successful integrity
checks. Independent security and transferability assessments remain incomplete.
See the [release strategy](ROADMAP.md#release-strategy).

### Current acceptance matrix

| Environment | Reference development acceptance | Final 1.2.0 |
|---|---|---|
| Linux Mint 27 Cinnamon X11 | dev9 accepted | ACCEPTED |
| Linux Mint 27 Xfce X11 | dev9 accepted | ACCEPTED |
| Windows 11 x64 | Earlier build tested separately | ACCEPTED (targeted 10/10) |
| Windows 10 x64 | Upgrade from 1.1.1 included | ACCEPTED (40/40) |

Reference dev9 acceptance is distinct from final 1.2.0 acceptance.

Final records must identify the tested artifact, its SHA-256,
environment, test scope, actual outcomes and limitations.

The Block C candidate is `datamanie-widget_1.2.0_amd64.deb` (2,407,880 bytes,
289 regular files). SHA-256:

    81c1cefc441db77e6a368863d6c1228b8092db7afe9818b25848eae570b20568

The earlier package used the same filename. Its results apply only to that build.

### Historical Linux acceptance — ACCEPTANCE-01.LINUX (before Block C)

Date: 2026-12-29.

Result: ACCEPTED, 2/2 supported Linux environments.

Accepted artifact:

- Filename: datamanie-widget_1.2.0_amd64.deb
- Version: 1.2.0
- Size: 2398604 bytes
- SHA-256:
  6c6283edd1ad178f3b87cb213d35486897e28a8ac4c5bd61d511474beb0df583
- Installed file inventory: 287 files.
- Two same-environment builds: byte-identical.

Automated source regression:

- 1397/1397 unittest methods passed.
- 5/5 standalone regression scripts passed.
- Permanent Linux regression runner verified.
- No failures, errors or skips in the accepted regression.

Cinnamon X11:

- Upgrade from dev9 accepted.
- Installed file integrity: 287/287.
- Operator-confirmed GUI and runtime checks: 12/12.
- Operator-confirmed lifecycle checks: 8/8.
- Existing settings and account access preserved.
- Actual package removal was not repeated on the host.

Xfce X11:

- Upgrade from dev9 accepted.
- Installed file integrity: 287/287.
- Operator-confirmed runtime and lifecycle checks: 42/42.
- Actual login-triggered autostart accepted.
- Keep-settings uninstall and reinstallation accepted.
- All five retained preference values and types matched.
- Full purge and clean reinstallation accepted.
- Both credential entries removed during uninstall.
- All 287 package files removed during uninstall.
- Other system package records remained unchanged.
- Archived evidence: 88/88 files verified.

Both uninstall modes remove account credentials, browser
profile, cached account data and autostart registration.
Keep-settings uninstall retains five approved preferences.
Full purge removes the complete application profile.

System dependencies are intentionally retained.

Consolidated external acceptance manifest SHA-256:

    90a20b1de317981115d8c11b621cdd170d4ab4dce66eb326cf3c7ed5256cd6bd

The consolidated manifest covers both platform reports and
their evidence manifests.

Limitations:

- GUI and runtime observations are operator-confirmed.
- Credential checks establish presence or absence, not
  equality of credential values.
- Clean reinstallation is not a pristine OS installation.
- The accepted DEB was built from the development worktree
  with input integrity checks, not from a fresh Git clone.
- Same-environment build equality does not establish
  independent cross-environment reproducibility.
- Subsequent documentation and build-tool additions are
  not part of the accepted historical DEB snapshot.
- Linux acceptance does not establish Windows acceptance.
- This acceptance is not an independent security audit.

Block B subsequently completed Windows acceptance.

## Historical records

All original entries below are preserved without modification.
Their version labels, pending tasks, audit counters and release
decisions describe their respective historical checkpoints.

They must not be interpreted as the current development status
or as acceptance evidence for a subsequently modified build.

# Release acceptance — 2026-12-24

User-reported Windows acceptance: About dialog, corrected installation path, old nested directory absent, working widget after upgrade, diagnostic switching, startup after restart, uninstall with retention and reinstall. VM: outdated and missing x64 runtime rejected; official download and installation followed by working widget. These are user tests, not locally executed Windows tests.

Local checks: 48 automated assertions passed; source scan 578 files, six reviewed findings (test fixtures, scanner pattern and keyring label). Distribution ZIP integrity passed, 1,058 entries; no matching MSVC runtime DLLs, private artifact names or exact workstation user path in UTF-8/UTF-16LE member bytes. This is not a full scan of nested compressed executable contents. Installer SHA256 verified separately. No application or installer code changed.

**Historical acceptance record:** The following publication-pending statement describes the pre-release state. Version 1.1.0 was published on 2026-12-24; see [release status](RELEASE_STATUS_1.1.0.md). Exact LGPL source correspondence and replacement testing remain open.

Publication remains pending: verify and make available corresponding Qt/PySide sources and necessary build scripts/patches; see QT_SOURCES.md. Native advisory review is limited, not a guarantee of absence of vulnerabilities. Original CI logs are not independently required. No claim of comprehensive legal or security certification.


## Historical record clarification (2026-12-26)

The preceding acceptance record concerns v1.1.0.
Its publication-pending language is historical and
must not be interpreted as the current release state.

Version 1.1.0 was published on 2026-12-24.
See [historical release status](RELEASE_STATUS_1.1.0.md).

Subsequent v1.1.1 development verification is recorded
in [audit evidence](AUDIT.md) and
[test reports](TEST_REPORT.md).

This historical record does not establish final
acceptance of the v1.1.1 packaged application.

TEST-01 and final publication approval remain pending.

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

The current internal 1.2.0 candidates passed acceptance on
Windows 10, Windows 11, Linux Mint 27 Cinnamon X11 and
Linux Mint 27 Xfce X11.

Linux acceptance was targeted revalidation, not repetition
of every historical acceptance scenario.
