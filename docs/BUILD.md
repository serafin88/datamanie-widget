# Build documentation

## Build reference — 1.3.0

This section documents the current native Linux build.
The Windows build instructions and historical audit records
are preserved below.

Version 1.3.0 is the release candidate; the historical 1.2.0 hashes below identify only the previous release. See [release status](ROADMAP.md#release-strategy).

For 1.3.0 run the complete Windows controlled build before native Linux
acceptance. Use a fresh short physical source path (not just a substituted
drive), verified source snapshot and a new external virtual environment.
The pre-build gate creates release-source-inputs.json exclusively inside that
environment. Do not reuse it, delete the existing evidence or run a standalone
post-installer gate as evidence of all earlier stages. The final installer must
carry version 1.3.0 and match its newly generated build manifest.

## Accepted 1.3.0 artifacts and source inputs

The following values identify accepted build outputs, not a promise of
bit-identical rebuilds.

| Artifact / evidence | SHA-256 |
|---|---|
| DatamanieWidget-Setup-1.3.0.exe (53,437,407 bytes) | `cc57fc5763f85563323a038c4cdbea93f85a5a45ca38ef131ebc13a56ab19e42` |
| Windows build-manifest.json | `caa5c2504c12572bfacff52eb8eec4a0d42fbb80c19ca03d1cc155a3d92e7117` |
| datamanie-widget_1.3.0_amd64.deb (2,418,912 bytes) | `4667f6c339fe86cfcea99c69c344c1ef960f11a43d90a56a7d4d86055ca68641` |
| Windows source archive C7E (679 files) | `cba2ca9a17b845fa702e1aa8180633b76b09fa454fcd1c11ee52abf6eb2f6771` |
| Linux source archive final-audit (679 files) | `e67be57330fee1ee019c8bdf2ca52a5cd0e8e48be39a33ed0946f655a798126b` |

Windows C.7.E used the controlled workflow and verified Inno Setup 6.7.3.
Linux L.6 used SOURCE_DATE_EPOCH=1798755151, the pinned private Playwright
payload (240 manifest entries) and the dedicated build environment. The
source archives were compared file-by-file: the Linux archive differs from
the Windows archive only in BUILD.md, DISTRIBUTION_POLICY.md,
SYSTEM_REQUIREMENTS.md and the Linux manual page. Subsequent release
documentation edits do not change executable code, help or packaging scripts.
The published source tree is not claimed to be byte-identical to either
build snapshot; preserve both exact build inventories and the final Git tree.
The installed documentation therefore reflects its respective build snapshot.

## Native Linux build

### Supported build and runtime environment

The reference build environment is Linux Mint 27 (Adrien),
amd64, using the native system Python and Qt packages.

The accepted runtime environments are:

- Linux Mint 27 Cinnamon, X11, amd64.
- Linux Mint 27 Xfce, X11, amd64.

Other distributions, Wayland sessions, Snap Chromium and
alternative package formats are outside the approved scope.

Build as a normal user, never as root. Use a fresh source
snapshot and a dedicated external build workspace.

The reference system tools include:

- System Python 3.14.4.
- System PySide6 and Qt 6.10.2. The accepted 1.3.0 build used a dedicated Python 3.14.4 virtual environment with PySide6 6.12.1.
- dpkg-deb 1.23.7.
- Standard Linux filesystem and checksum utilities.

Install the required build tools through the native package
manager where necessary:

    sudo apt install python3 python3-pyside6.qtgui dpkg coreutils

Consult packaging/linux/control.in and
packaging/linux/SYSTEM_REQUIREMENTS.md for runtime
dependencies and their minimum versions.

Do not reduce dependency requirements merely to make
installation succeed on an unsupported distribution.

### Acquire the approved upstream wheel

The private Linux Playwright payload is reconstructed from
this exact upstream artifact:

    playwright-1.66.1-py3-none-manylinux1_x86_64.whl

Expected SHA-256:

    e7914239af3b60589b8f6c19ee6fb04a9d65ee094d1be30e7e839f5e71440aa7

Acquire the wheel from the official Playwright distribution
on PyPI. The wheel may be downloaded on a separate system
and transferred to the build workspace.

Use the PyPI release page:

https://pypi.org/project/playwright/1.66.1/#files

Select the exact filename above. Do not substitute another
platform wheel or a source distribution.

Verify the downloaded artifact before reconstruction:

    sha256sum playwright-1.66.1-py3-none-manylinux1_x86_64.whl

The recorded hash identifies the reviewed artifact.
It is not independent authentication of the upstream publisher.

### Reconstruct the private Playwright payload

The repository contains the reconstruction tool:

    packaging/linux/prepare_payload.py

It uses only the Python standard library. It does not install,
import or execute Playwright, Node.js or Chromium.

From the source root, with an existing external workspace,
run the following command using absolute input and output paths:

    /usr/bin/python3 -E -s -B packaging/linux/prepare_payload.py \
        --wheel /absolute/path/to/playwright-1.66.1-py3-none-manylinux1_x86_64.whl \
        --output-dir /absolute/path/to/workspace/payload

The output directory must not exist. Its parent must exist
and must be controlled exclusively by the build operator.

The tool verifies the wheel identity, validates archive paths
and file types, retains the original upstream file contents
and reconstructs the approved metadata.

Exactly two original wheel files are excluded:

- playwright/driver/node
- playwright-1.66.1.dist-info/RECORD

The bundled Node.js is replaced by the system Node.js at
/usr/bin/node. The original RECORD is regenerated.

The resulting payload contains:

- 238 unchanged upstream files.
- One regenerated RECORD.
- One PROVENANCE.json.
- One PAYLOAD.sha256.

All eight reviewed license and notice files are retained.

The total payload inventory is 241 files, with 240 entries
in PAYLOAD.sha256. The manifest does not include itself.

RECORD uses lexical string ordering, UTF-8, LF line endings
and a final self-entry without checksum or size.

PAYLOAD.sha256 uses path component ordering, lowercase
SHA-256 digests, two spaces before each relative path
and LF line endings.

PROVENANCE.json uses sorted JSON keys, two-space indentation
and a final LF.

Expected regenerated RECORD SHA-256:

    986f92da964ac40f659fb2dc93f4081c863776950bce88ccd028b85fd3dec229

Expected PROVENANCE.json SHA-256:

    d078b1c63cdf471178ca048cb79fed8558e08c864c91478619b7461fb2e24ec1

Expected PAYLOAD.sha256 SHA-256:

    134de4b95f0c774b35fc7809b1265c155d28fc1e8290a58b259d0ccdb4904fe2

Verify the reconstructed payload:

    cd /absolute/path/to/workspace/payload
    sha256sum -c PAYLOAD.sha256
    sha256sum PAYLOAD.sha256

The reconstruction requires no historical development
directory or previously generated payload.

Do not bypass checksum validation when updating Playwright.
A new upstream version requires review of the wheel,
retained files, exclusions, licenses and output identities.

### Source regression

Before building a new candidate, execute the Linux regression
suite in a separate development environment using:

    requirements-linux-regression.lock.txt
    run_linux_regression.py

See TESTING.md for the environment preparation and execution
procedure.

Regression-only dependencies must not enter the native
runtime package.

### Build the native DEB

Return to the source root.

Create an empty external output directory and run:

    /usr/bin/python3 -E -s -B packaging/linux/build_deb.py \
        --payload /absolute/path/to/workspace/payload \
        --output-dir /absolute/path/to/workspace/build-1 \
        --version 1.3.0 \
        --source-date-epoch 1798502400

The reference epoch corresponds to 2026-12-29 00:00:00 UTC.

The builder verifies the approved private payload, assembles
the native package, generates the application icons and
documentation, normalizes archive permissions and creates
the DEB using dpkg-deb.

It does not install the package, invoke privileged helpers
or publish a release.

The expected output filename is:

    datamanie-widget_1.3.0_amd64.deb

The Block C candidate is `datamanie-widget_1.2.0_amd64.deb` (2,407,880 bytes,
289 regular files). SHA-256:

    81c1cefc441db77e6a368863d6c1228b8092db7afe9818b25848eae570b20568

The earlier package used the same filename. Its results apply only to that build.

The historical pre-Block C package had SHA-256:

    6c6283edd1ad178f3b87cb213d35486897e28a8ac4c5bd61d511474beb0df583

Use the Block C digest to verify the selected candidate. The earlier digest identifies only the historical artifact.
It is not a universal expected hash for subsequent builds
from modified documentation or source snapshots.

### Package verification

Inspect the resulting package before installation:

    dpkg-deb --info datamanie-widget_1.3.0_amd64.deb
    dpkg-deb --contents datamanie-widget_1.3.0_amd64.deb
    sha256sum datamanie-widget_1.3.0_amd64.deb

Extract the package into a new temporary directory for
independent verification.

Verify the complete installed file inventory, runtime
source contents, private payload, licenses, archive
ownership, permissions and dependency metadata.

The Block C package contains 289 regular files. The earlier build contained 287.

The private Playwright payload must not contain the bundled
Node.js executable. The native package must not contain
regression tooling in its installed data archive. The control archive
contains the executable postinst and postrm maintainer scripts.
They manage only the system installation marker; they do not
start the GUI or clean user profiles.

See:

- ../packaging/linux/DISTRIBUTION_POLICY.md
- ../packaging/linux/PAYLOAD_VERIFICATION.md
- ../packaging/linux/THIRD_PARTY_NOTICES_LINUX.md

### Repeated build verification

Repeat the build into a second empty output directory using
identical source inputs, payload, toolchain and epoch.

Compare both packages using cmp and SHA-256.

Two builds of the accepted 1.2.0 candidate produced
byte-identical DEB archives in the same environment.

The accepted reference build used the development worktree
with before-and-after input integrity checks. It did not use
a fresh Git clone.

Independent clean-clone reproduction remains unverified.

### Runtime acceptance

Install the verified package through APT on a supported
test system. Do not bypass package dependency checks.

Verify package integrity with:

    dpkg -V datamanie-widget

An empty successful result means that dpkg reported no
verification differences. It is not a complete security audit.

The final 1.2.0 reference package passed acceptance on both
supported Linux desktop environments.

The following uninstall and recovery checks apply to the earlier Linux acceptance.
Actual keep-settings uninstall, full purge, reinstallation,
credential removal and login-triggered autostart were
verified on Xfce.

System dependencies are intentionally retained on uninstall.
The application does not invoke automatic dependency removal.

### Reconstruction and acceptance evidence

DOCVER-02.B.4 reconstructed the payload twice directly from
the approved upstream wheel.

Both results matched the reference payload in all 241 files.
All 240 manifest entries passed verification.

The tool rejected an incorrect wheel and an existing output
directory. These tests are not exhaustive adversarial ZIP
archive validation.

The reconstruction tool was added after the accepted DEB
build. It does not enter the production runtime package.

Block C recorded 1,439/1,439 passing Linux tests across 32 modules and 5/5 standalone scripts.
The earlier Linux run passed 1,397/1,397 tests and 5/5 standalone scripts.

Linux final acceptance: 2/2 supported environments accepted.

Windows acceptance passed in Block B. Block D ended incomplete. Publication remains on HOLD.

---

## Windows build and historical records

The following original documentation is retained for its
historical build procedures and audit evidence. Historical
status statements must be interpreted in their dated context.

# Windows build

### Localized HTML help

The runtime help assets are `help/cs.html` and `help/en.html`.
PyInstaller includes them under `_internal/help`; the Linux
package installs them under `/usr/lib/datamanie-widget/help`.

The Windows pre-installer runtime validator requires both
files at their expected paths and checks SHA-256 identity
against the source assets. Linked paths are rejected.

The Linux builder copies the assets through its existing
runtime inventory and verified file-copy mechanism.

Pandoc 3.15 was used during development to convert the
Markdown user guides into HTML. Conversion used sandboxed
GFM input with raw HTML disabled, HTML5 output and no wrapping.
The resulting HTML was adapted for standalone offline use.

Pandoc is not a runtime dependency or a mandatory release
build dependency. Release builds consume the reviewed HTML
assets directly. Byte-for-byte regeneration of the adapted
HTML from Markdown alone has not been established.

Maintain both language versions of the Markdown guides and
their corresponding HTML assets when user-facing behavior
changes.

### Windows installer path length

A controlled Windows build reached the installer compilation
stage but failed in Inno Setup with a long absolute path.
The same distribution compiled successfully through a shorter
temporary drive mapping, with its file hashes unchanged.

Use a short absolute source snapshot path or a temporary
unused drive mapping when necessary. Keep the virtual
environment outside the source snapshot. Run the applicable
release gates before removing the mapping.

Do not disable security protections or bypass release gates.

## Controlled release build (DIST-01)

Reference toolchain: Windows x64, CPython 3.15.3 x64,
pip 26.3, PyInstaller 6.22.3 and Inno Setup 6.7.3.

Use a fresh source snapshot without existing build, dist or
installer-output directories. Keep the original working tree
and historical build evidence unchanged.

Acquire the approved Windows wheels into a dedicated wheelhouse.
The version lock is requirements-windows.lock.txt.
The artifact lock is requirements-windows.hashed.txt, including
pip and SHA-256 hashes for all 22 approved wheel artifacts.

The recorded hashes identify locally acquired artifacts.
They are not independent upstream authentication.

From the fresh source snapshot, run:

    .\build_release.bat "BASE_PYTHON_EXE" --wheelhouse "WHEELHOUSE_DIR" --venv "NEW_EXTERNAL_VENV_DIR" --iscc "ISCC_EXE"

Replace the placeholders with absolute paths. The virtual
environment must not exist and must be outside the source tree.

The controlled release script creates an isolated environment,
installs offline using the hashed lock, verifies the exact
package inventory and runs pip check.

Mandatory release gates cover source regressions, privacy,
runtime distribution guards, license collection and final
build-manifest generation. Unapproved privacy findings block
the build. Reviewed exceptions are bound to exact file hashes.

Windows GUI tests use the native Windows Qt platform.
The final installer and build-manifest.json are produced under
installer-output.

Developer-only application build:

    .\build_windows.bat "VENV_PYTHON_EXE"

Developer-only installer build:

    .\build_installer.bat "VENV_PYTHON_EXE" --iscc "ISCC_EXE"

These individual commands do not replace the complete release
orchestration and must not be used alone as release approval.

Keep both application executables and their shared _internal
directory intact. Native notices must be supplied in
native-notices after review.

The controlled build is not proof of byte-identical
reproducibility, independent upstream authenticity or
complete binary privacy.

GitHub Actions provides a separate static regression workflow.
Remote execution of the DIST-01 workflow remains NOT_RUN.

Independent installer extraction and final packaged Windows
acceptance remain separate verification steps. Bind the final
published artifact and manifest to the approved release tag
after all release gates are accepted.

See RELEASE_CHECKLIST.md, AUDIT.md and TEST_REPORT.md.

The consolidated candidate installs directly into `%LOCALAPPDATA%\Programs\DatamanieWidget` by default. See [RC validation](RC_VALIDATION.md) for the required Windows checks and [LGPL replacement](LGPL_LIBRARY_REPLACEMENT.md) for library replacement instructions.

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

## Block B - Windows acceptance at closure

The final Windows 1.2.0 candidate passed the controlled build,
applicable automated regression and packaged acceptance on
Windows 10 and Windows 11. See [Block B acceptance](BLOCK_B_ACCEPTANCE.md)
for exact artifact identities, results and verification limitations.

Earlier pending Windows acceptance statements are historical.
Block C subsequently completed Linux revalidation. Block D ended incomplete.
Release status: HOLD.


## Block B - Final Windows build reference

The final controlled Windows 1.2.0 build completed using a fresh short-path source snapshot and a new external virtual environment. All mandatory release gates passed. A short physical workspace path avoids the earlier Inno Setup path-length failure; a substituted drive may be expanded by Python path resolution.

The final build used 22 hash-locked wheels, 669 source files and 888 distribution files. The installer size is 53406844 bytes. Exact artifact identities and archive references are recorded in [BLOCK_B_ACCEPTANCE.md](BLOCK_B_ACCEPTANCE.md).

The final installer and build manifest are immutable evidence. Subsequent documentation changes are not part of that build snapshot. Windows byte-identical reproducibility, independent final installer extraction and clean-clone reproduction are not established by this build.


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

The current Linux DEB contains 289 regular files and has
SHA-256:

    81c1cefc441db77e6a368863d6c1228b8092db7afe9818b25848eae570b20568

Two builds using the same environment, reconstructed payload
and source date epoch produced byte-identical packages.
Independent clean-clone reproduction remains pending.
