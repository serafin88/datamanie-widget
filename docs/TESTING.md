# Testing

Version 1.2.0 was published on 2026-12-30. Version 1.3.0 is feature-frozen; consult the official releases page for publication status. Earlier release HOLD statements below describe historical snapshots.

## SETUP-01 — 1.3.0 development

Use disposable profiles and simulated credentials for source tests. Run
the inventory in release_gates.py and all five standalone scripts. Record
skips separately. For packaged tests use isolated Windows accounts and
Mint virtual machines. Capture the event before and after each installation,
verify cancellation and restart, then compare actual startup registration
with the saved choice. Verify user isolation and purge separately.

The current Windows source evidence is C.1.R2 (1,523 tests, 1,239 passed,
284 skipped; five standalone scripts passed). The older INSTANCE-01 and 1.2.0
records below are historical checkpoints. Run the current 35-module inventory
through the controlled build; no separate duplicate pre-build run is required.

## Final 1.3.0 regression

L.5: 1,523 tests, 1,522 passed, one skipped, five standalone scripts passed.
C.7.E and L.6 final builds passed. See [TEST_REPORT.md](TEST_REPORT.md)
for practical scope and limitations.

## INSTANCE-01 — Earlier 1.3.0 Linux regression

INSTANCE-01.E.1.R3: Linux Mint 27 Cinnamon X11, dedicated regression venv,
Qt xcb. 65 Python sources, 32 unittest modules, 1461 tests passed in 27.757 s,
zero failures, errors or skips; five standalone scripts passed. Source syntax,
source integrity and diff whitespace checks passed. Net increase: 22 unittest
cases over 1.2.0. Later Windows regression and development installer acceptance are recorded in TEST_REPORT.md; final packaged acceptance was pending at that checkpoint.
See TEST_REPORT.md for practical acceptance and limitations.

## Current source regression — 1.2.0

The [test contract reference](TEST_CONTRACTS.md) documents release-gate coverage, implementation-sensitive assertions, security invariants, platform prerequisites and targeted regression selection. Review the relevant contracts before changing production code or tests. Keep the reference current when those contracts change. The reference does not replace execution of the applicable release gates.

The supported Linux targets are Linux Mint 27 amd64 with
Cinnamon X11 or Xfce X11. The reference source regression
was performed on Cinnamon X11 with Python 3.14.4.

### Linux regression environment

From the repository root, as an unprivileged user:

```bash
python3 -m venv "$HOME/.venvs/datamanie-widget-regression"
"$HOME/.venvs/datamanie-widget-regression/bin/python" -m pip install \
    --only-binary=:all: \
    -r requirements-linux-regression.lock.txt
"$HOME/.venvs/datamanie-widget-regression/bin/python" -m pip check
```

Use a new virtual environment, not an existing application
environment. The lock records the complete observed package
inventory, including development and audit tools.

PyInstaller is required by the release safeguard tests because
the license collector imports its archive reader. It is not
a runtime dependency of the native Linux DEB.

The Linux lock is separate from the Windows hashed wheel lock.
Version pins alone do not authenticate wheel artifacts or establish
bit-for-bit environment reproducibility.

### Complete Linux source regression

Close any running Datamanie Widget instance first.

```bash
set -o pipefail
"$HOME/.venvs/datamanie-widget-regression/bin/python" \
    -E -s -X utf8 -u -B run_linux_regression.py \
    2>&1 | tee "$HOME/linux-regression.log"
```

Keep the complete output outside the source tree when collecting
release evidence. Check the command exit status and inspect the
unittest summary, including skipped tests.

The runner uses the test inventory from release_gates.py,
checks inventory completeness and source syntax, selects the
native xcb Qt backend, and stops on a failed subprocess.

Block C recorded 1,439/1,439 passing Linux tests across 32 modules and 5/5 standalone scripts.

The earlier REGRESSION-11 inventory had 31 modules and five standalone scripts.

The permanent runner passed its complete verification under
REGRESSION-11/LINUX/06: 1397/1397 unittest methods and
5/5 standalone regression scripts, without failures,
errors or skips.

The observed dependency lock is not hash-authenticated.
Independent clean-clone environment preparation and
regression reproduction remain audit requirements.

An exit status of zero does not establish that skipped tests
were executed. Report skips separately.

### Windows source regression

Use the approved Windows release environment and the source
regression orchestration in release_gates.py. The Windows
hashed wheel lock and build procedure remain authoritative.
See [BUILD.md](BUILD.md).

### Acceptance boundaries

Source regression does not replace native package acceptance,
live authentication, actual installer execution, browser sandbox
verification or independent security review.

The Linux development environment differs from the native DEB
system dependency environment. Windows-specific mocked tests
executed on Linux do not establish native Windows compatibility.

See [TEST_REPORT.md](TEST_REPORT.md) for accepted results and
[ROADMAP.md](ROADMAP.md) for the current release status.

---

## Historical testing records

The following original records describe earlier checkpoints.
Their counts, pending tasks and release status are historical,
not the current 1.2.0 acceptance state.

# Testing

Run `py test_security.py` and `py test_error_labels.py`. CLEANUP passed 8 origin checks, 12 error category/sanitization checks and 7 additional diagnostic checks. These are focused checks, not a comprehensive security audit.

Windows regression: verify first run without credentials, login, live data, refresh, pause, offline recovery, independent phone filter, logout, session reset failure and recovery, normal/debug switching, autostart, themes, scale persistence and dynamic DPI. CLEANUP passed live data, menu and DPI 100 -> 150 -> 100%. See DPI_WORKAROUND.md for the TEST9 matrix. Documentation-only changes should preserve the Python AST after removing docstrings. A final Windows build and regression remain required. Windows 10 and Linux tests are pending.

## Current source-level regression suite (1.1.1)

Run the following commands from the source directory using the reference development environment:

```powershell
$previousQt = $env:QT_QPA_PLATFORM
try {
    $env:QT_QPA_PLATFORM = 'windows'
    foreach ($test in @('test_data_validation.py', 'test_session_integration.py', 'test_widget_values.py', 'test_widget_gui.py')) {
        py -3.15 $test
        if ($LASTEXITCODE -ne 0) { throw $test }
    }
    foreach ($test in @('test_request_budget.py', 'test_request_auth.py', 'test_request_worker.py', 'test_o2_parser.py', 'test_o2_origin.py', 'test_log_manager.py')) {
        py -3.15 $test
        if ($LASTEXITCODE -ne 0) { throw $test }
    }
    $env:QT_QPA_PLATFORM = 'offscreen'
    py -3.15 test_worker_lifecycle.py
    if ($LASTEXITCODE -ne 0) { throw 'test_worker_lifecycle.py' }
    $env:QT_QPA_PLATFORM = 'windows'
    foreach ($test in @('test_demo_isolation.py', 'test_error_labels.py', 'test_localization.py', 'test_security.py', 'test_security_regressions.py')) {
        py -3.15 $test
        if ($LASTEXITCODE -ne 0) { throw $test }
    }
} finally {
    $env:QT_QPA_PLATFORM = $previousQt
}
```

The eleven unittest modules contain 714 permanent test cases:

| Module | Cases | Scope |
|---|---:|---|
| test_data_validation.py | 144 | JSON, settings, account data and authorization |
| test_session_integration.py | 124 | Credentials, barriers, persistence, selection, refresh, results and cleanup |
| test_widget_values.py | 28 | Numeric values, timestamps and localization |
| test_widget_gui.py | 29 | Real Qt controls, session states, geometry, allowance labels, plain-text and escaped-tooltip boundaries |
| test_worker_lifecycle.py | 48 | Worker generations, ownership, terminal signals, pause/resume, shutdown and transient backoff |
| test_request_budget.py | 30 | Monotonic deadlines, cancellation, timeout caps and polling waits |
| test_request_auth.py | 15 | Shared budget, authentication checkpoints and origin guards |
| test_request_worker.py | 181 | Cleanup, terminal publication, response callbacks, transport classification and simulated worker integration |
| test_o2_parser.py | 44 | Independent response interpretation and subscription selection |
| test_o2_origin.py | 28 | Strict HTTPS origin validation and login origin guards |
| test_log_manager.py | 47 | Typed events, storage, rotation, locking, clearing and safe inspection |
| Total | 714 | Permanent unittest cases |

Five additional regression scripts cover demo isolation, error classification, localization and security boundaries. The complete suite contains 16 test files.

Run each test file in a separate Python process. Use the native Windows Qt backend for GUI presentation tests and the offscreen backend for worker lifecycle tests. Offscreen font and window-operation warnings do not establish a visual regression. The lifecycle suite contains 38 mock-based tests and ten real Widget/QThread integration tests with isolated state and simulated workers.

The accepted DEP-01 checkpoint was 1589 (1565 functional and 24 negative static security). The Qt Network checkpoint was 1595 (1565 functional and 30 negative static security). The current conservative cumulative count is 1598 (1565 functional and 33 negative static security). DEP-02 contributes six distribution-filter and three license-collector negative static mutations. The historical SEC-04 checkpoint contributed 47 new permanent methods and reached 1580 validations. DEP-01 contributes five new GUI methods and four negative static scenarios. Repeated runs and potentially overlapping targeted checks are excluded. This is not an exhaustive unique-scenario count.

Session integration and GUI tests use temporary directories, simulated credentials and mocked worker access. They do not require a live O2 account or production browser profile. GUI tests exercise actual PySide6 controls.

Synthetic data and structural security checks must not be interpreted as verification of live O2 responses, actual packaged Chromium sandbox behavior or installer execution. Final runtime and distribution regression remains required.

The request-budget, authentication and request-worker tests use controlled clocks, synthetic data and mocked operations. Worker integration tests exercise extracted production methods with simulated Playwright resources; they do not establish live browser or network behavior.

The static security regression guard was challenged with 20 historical negative scenarios and four additional DEP-01 negative scenarios, for 24 negative static validations at the DEP-01 checkpoint. DEP-02 distribution filtering added six, bringing the checkpoint total to 30. License collector policy adds three, bringing the current total to 33. These are not additional permanent unittest cases.

CODE-04 adds 44 parser tests, 28 origin tests and 12 worker communication-security tests. The worker tests include static JavaScript origin and redirect policy assertions. The local CI configuration includes parser, worker and origin suites. Remote CI has not yet been executed for these changes.

CODE-05 extends `test_demo_isolation.py` with four crash-isolation scenarios (demo/live, normal/failure). Synthetic exceptions and fake live sentinel files verify crash-report scope, exit status, path restoration and temporary-directory cleanup. The negative control fails at the crash-root assertion on the original implementation; the fixed implementation passes all four scenarios. These four previously validated scenarios are not counted again when run as permanent regression coverage. At the CODE-05 checkpoint the unittest count remained 639.

CODE-06 introduces 23 permanent worker methods (14 client classification and nine mismatch-evidence methods), reconciles existing test contracts without increasing their method count, and extends the existing error-label and demo/menu regression scripts. Tests exercise exact category tokens, typed exceptions, separate transient metadata, malformed status values, confirmed versus ambiguous identity, and mixed endpoint outcomes. The menu regression verifies the rediscovery command in Czech and English, without a checkbox or demo exposure. Applied regression 662/662 methods and 15/15 files passed; see the evidence in TEST_REPORT.md.

Live validation is separate: the maintainer reported successful source-level refresh and rediscovery on one existing account, with and without a correct phone filter. Fresh authentication from a clean profile, multiple accounts, fixed references, all live failure paths, final packaging remain outside this CODE-06 acceptance.

SEC-04 final source regression: Linux 709/709; Windows 704/709 with five symbolic-link methods NOT_RUN (six raw skip records). Both accepted 16/16 files. Separate Windows junction tests passed 18/18 with native confirmations and mocked external launcher. Remote CI and packaged validation remain pending.

### DEP-01 source mitigation regression

Five additional GUI methods verify central label plain-text format, explicit message-box plain-text format, literal tooltip content, line-break preservation and empty-tooltip behavior. Tooltip document checks use synthetic text and resource-isolation assertions; they do not prove actual native tooltip rendering or CVE exploit resistance.

The static security guard additionally checks explicit font-loading API restrictions and the reviewed text-format call sites. Four isolated negative mutations were rejected as expected: external font import, unprotected tooltip, removed label plain-text setting and message-box rich-text mode.

The accepted DEP-01 Windows unittest regression contains 714 methods: 709 PASS and five NOT_RUN, represented by six historical symbolic-link skip records. The five new GUI methods passed. The static security regression also passed. Four other additional regression scripts were not rerun at this checkpoint.

Linux regression after DEP-01 changes, packaged runtime, actual native exploit reproduction and remote CI remain NOT_RUN. The earlier SEC-04 Linux and Windows results remain historical evidence.

### DEP-02 distribution regression

The existing test_security_regressions.py script now verifies the
PyInstaller module exclusion, binary and data collection filters,
and recursive native distribution guard.

Thirteen synthetic scenarios cover missing and clean distributions,
existing MSVC and renderer rejection, each of the seven Qt Network
basenames, case-insensitive rejection and a non-target filename.

Six isolated negative mutations were rejected: missing QtNetwork
module exclusion, permitted Qt6Network.dll, bypassed binary filter,
bypassed data filter, disabled Qt Network guard and permitted
software OpenGL renderer.

The applied static regression passed. The full functional unittest
suite was not rerun at this checkpoint. The permanent suite remains
714 unittest methods and five additional regression scripts.

Experimental packaging and limited existing-profile live O2 checks
passed separately. Synthetic checks do not replace final packaged
runtime or installer testing.


### DEP-02 license collector regression

The existing test_security_regressions.py script verifies required
native package names in the license collector and the historical
Mesa/LLVM notice exclusions.

The positive control and three negative mutations passed:
missing tomli, missing Mesa exclusion and missing LLVM exclusion.
The complete static regression script passed after application.

An isolated collector run separately verified the exact tomli
MIT license and preserved all 322 existing distribution files.
The static policy assertions do not prove complete licensing
compliance or actual final installer contents.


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

## Block B - Windows acceptance at closure

The final Windows 1.2.0 candidate passed the controlled build,
applicable automated regression and packaged acceptance on
Windows 10 and Windows 11. See [Block B acceptance](BLOCK_B_ACCEPTANCE.md)
for exact artifact identities, results and verification limitations.

Earlier pending Windows acceptance statements are historical.
Block C subsequently completed Linux revalidation. Block D ended incomplete.
Release status: HOLD.


## Block B - Final Windows regression reference

The final controlled build executed 32 unittest modules and five standalone regression scripts. Unittest reported 1439 tests, including 259 skips, with zero failures and zero errors. The 1180 executed tests and all five standalone scripts passed. Platform-specific skips are not counted as successful executions.

The Windows foreground tracker has permanent regression coverage. Linux native installation fixtures use controlled synthetic path resolution on Windows. Protected-method fingerprints use normalized source text rather than interpreter-dependent AST serialization. The runtime distribution guard requires both localized help assets at their expected paths with matching source hashes.

The navigation error regression covers the explicit offline token without the Playwright operation prefix, cancellation and deadline priority, and rejection of misleading suffix or call-log tokens. See TEST_CONTRACTS.md for individual test contracts.

Manual acceptance results and remaining verification limitations are recorded in [BLOCK_B_ACCEPTANCE.md](BLOCK_B_ACCEPTANCE.md). Block C completed targeted Linux revalidation.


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

Current Linux regression: 32 unittest modules, 1439/1439
successful test executions, zero failures, errors or skips,
and five successful standalone regression scripts.

Current Windows regression: 1439 reported tests, including
1180 successful executions and 259 skips, with zero failures
or errors. All five standalone regression scripts passed.

The existing test contracts remain unchanged.
