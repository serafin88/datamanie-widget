# Architecture

Version 1.2.0 was published on 2026-12-30. Version 1.3.0 is feature-frozen; consult the official releases page for publication status. Earlier release HOLD statements below describe historical snapshots.

## SETUP-01 — 1.3.0 development

After acquiring the instance lock, manual startup checks session eligibility
before opening the wizard. Recovery takes precedence. Demo, handoff and
autostart bypass the startup wizard. Menu requests wait for worker completion.

Windows records a fresh InstallId in HKCU at post-install. Linux postinst
replaces /var/lib/datamanie-widget/install-id on configure. Purge removes it.
Each profile acknowledges a valid event in setup_install_id on save.
An installation ID never grants access to an account.

The dialog edits a draft. The commit checks the profile bytes, account
status, event and managed startup entry again before replacing settings.
The OS registration changes first. Rollback requires the original profile
to remain unchanged. The two writes are not atomic together. A partial
change requires inspection of both resources. Sign-in is a separate step.

Retain-settings cleanup preserves only language, theme, scale, interval,
visibility, a complete validated position and a verified startup
recommendation. Both cleanup choices remove account data and the managed
registration. On reinstall, a known absent registration allows the retained
recommendation to be offered; an unknown state never means disabled. A
successful setup save consumes the recommendation. The historical 1.2.0
retention and setup descriptions below are superseded in this respect.

Window icons use the bundled DatamanieWidget.ico. The common message-box
helper sets the window icon independently of the severity symbol. The
standalone setup dialog sets its own icon; duplicate notification does not
require a profile or main widget.

## INSTANCE-01 — 1.3.0 development

Windows uses separate session-local mutexes for live and demo. Linux uses
separate per-user runtime flock files (`datamanie-widget.instance.lock` and
`datamanie-widget.demo.instance.lock`) followed by the corresponding profile
lock. Demo profiles remain temporary. Busy locks do not authorize profile
access or a second widget. Lock files are not unlinked during ownership.

Manual duplicate notification uses Qt system locale (Czech, otherwise English),
not saved profile preferences. Linux skips notification for privileged or
headless launches. Notification exceptions are suppressed; manual and automatic
busy launches return 0, busy handoff returns 2. Lock failures remain distinct.

New automatic startup registrations include `--autostart`; legacy commands
remain recognized. Linux migration runs only after successful live GUI lock
acquisition and only for exact legacy content. Missing entries remain absent;
modified entries are preserved, unsafe or foreign entries rejected. Migration
failure does not prevent normal startup. Windows installer checks the prior
managed registration before changing it. Filesystem exchange and registry
checks are not atomic compare-and-swap transactions; see known limitations.

## Architecture — 1.2.0

Datamanie Widget uses one shared source tree with platform-specific
desktop integration and distribution components.

The approved target environments are Windows 10 and Windows 11 x64,
and Linux Mint 27 amd64 with Cinnamon X11 or Xfce X11.
Other Linux distributions and Wayland are outside the supported scope.

### Shared application components

- `app.py`: PySide6 UI, timers, settings, cache, worker ownership,
  session lifecycle and platform integration dispatch.
- `o2_client.py`: browser communication, authentication orchestration,
  API retrieval and browser resource cleanup.
- `o2_parser.py`: response interpretation and subscription selection.
- `o2_auth.py`: OS keyring credentials, login and origin validation.
- `data_validation.py`: settings, account data and session validation.
- `request_budget.py`: shared request deadlines and cancellation.
- `error_types.py`: shared typed operational error contract.
- `log_manager.py`: bounded diagnostic and crash log management.
- `translations.py` and `translations_en.py`: localized UI text.

The existing worker ownership, generation safety, session barriers,
origin validation and fail-closed behavior remain mandatory.

### Platform integration

| Component | Windows | Linux |
|---|---|---|
| Browser | Installed Microsoft Edge | System Chromium |
| Credential storage | OS keyring | OS keyring / Secret Service |
| Profile | %APPDATA%/DatamanieWidget | ~/.config/datamanie-widget |
| Automatic startup | Current-user Run registry | Managed XDG autostart entry |
| Distribution | Windows installer | Native amd64 DEB |
| Desktop integration | Native Windows / Qt | Qt X11 / xcb |

The persistent browser profile remains part of the application
profile. Browser sandbox enforcement is mandatory on both platforms.
No unsandboxed browser fallback or plaintext credential fallback
is provided.

The browser profile password-saving preference remains disabled
through the existing profile-local protection mechanism.

Linux requires an available and unlocked Secret Service provider.
GNOME Keyring is recommended. Automatic desktop login or fingerprint
authentication may leave the credential store locked.

The application does not bypass credential storage protection.

### Linux-specific modules

- `instance_linux.py`: native instance locking and profile directory
  safety checks, including narrowly scoped legacy permission migration.
- `startup_linux.py`: managed XDG automatic startup registration,
  directory and entry validation, and collision checks.
- `tray_linux.py`: native XCB integration for notification-area
  activation on supported X11 sessions.
- `uninstall_linux.py`: native package removal frontend, environment
  checks, localized confirmation and terminal dispatch.

Platform-specific behavior must not weaken shared security boundaries.

### Notification-area integration

The widget provides notification-area integration and supports
showing, hiding and closing the application through its tray controls.

On Linux with Qt xcb, explicit primary tray activation can use the
native XCB backend. It reads the EWMH active-window property and
submits checked activation, raise and map requests.

Recoverable native failures retain the existing Qt behavior.
Successful native requests do not guarantee focus assignment by
the window manager.

Synchronous XCB operations have no independent timeout when the
X server stops responding.

Wayland-specific activation is not implemented.

### Native Linux distribution

The DEB package uses system Python, PySide6 / Qt, Node.js and Chromium.

The private Playwright Python payload and matching JavaScript driver
are installed with the application. Python, Qt, Node.js and Chromium
executables are not bundled.

The installed launcher is /usr/bin/datamanie-widget.
Application runtime files reside under /usr/lib/datamanie-widget.

The Linux launcher uses isolated Python execution and selects the
system Node.js executable through PLAYWRIGHT_NODEJS_PATH.

The Chromium executable is /usr/bin/chromium.
The minimum supported Chromium version remains 159.

Distribution constraints do not establish compatibility with every
future dependency version.

See:

- [System requirements](../packaging/linux/SYSTEM_REQUIREMENTS.md)
- [Distribution policy](../packaging/linux/DISTRIBUTION_POLICY.md)
- [Payload verification](../packaging/linux/PAYLOAD_VERIFICATION.md)
- [Third-party notices](../packaging/linux/THIRD_PARTY_NOTICES_LINUX.md)

### Linux uninstallation

The native package provides a graphical uninstall entry and the
equivalent datamanie-widget --uninstall command.

User-data cleanup runs in the current user's graphical session,
not as root. The running widget must be closed before removal.

Cleanup uses the application instance and session safety boundaries.
Stored credentials must be removed and their absence verified
before system package removal is started.

Both removal choices remove account-specific data and managed
automatic startup registration.

The retain-preferences option preserves only:

- Language.
- Theme.
- Widget scale.
- Refresh interval.
- Widget visibility.

After successful cleanup, the application opens a terminal for
sudo apt-get --no-auto-remove remove or purge datamanie-widget.

No automatic dependency removal is requested.

Cancelling or failing the subsequent APT operation does not restore
deleted user data. Successful terminal launch does not establish
successful package removal.

Direct APT removal does not perform application-level cleanup
of individual user profiles or credential stores.

### Presentation and scaling

The application retains shared validated numeric presentation,
localized formatting and widget scale preferences.

Windows-specific dynamic DPI handling is described in
[DPI_WORKAROUND.md](DPI_WORKAROUND.md).

Linux desktop behavior is accepted only within the tested X11 scope.

### Development acceptance

The reference native package 1.1.1+dev9 passed practical
acceptance on Linux Mint 27 Cinnamon X11 and Xfce X11.

Block B completed Windows regression and acceptance. Block C revalidated the Linux DEB.

Optional compatibility investigations do not extend the supported
platform matrix.

Release status: HOLD.

## Established architectural and security boundaries

The following sections preserve the previously documented
architecture and security controls. Historical version labels,
implementation observations and verification limitations retain
their original scope.

## Validation and account session boundaries (1.1.1)

`data_validation.py` provides JSON object reading, settings validation, account data validation and session authorization rules independently of Qt and network access.

`o2_auth.py` distinguishes missing, present, partial and unavailable credential states without exposing credential values to the validation layer.

`app.py` integrates validation before loading cached account data, accepting worker results, refreshing, persisting preferences and changing account selection. Invalid account state activates a fail-closed session barrier. Blocked sessions hide account data and prevent refresh and ordinary persistent preference changes.

Session reset persists its barrier before destructive cleanup. The barrier is cleared only after the expected credential state and absence of account artifacts have been verified. JSON writes reject non-finite numbers and use temporary-file replacement.

The presentation layer uses validated allowance values, finite percentage calculations, localized formatting and width-aware labels with full-value tooltips. Demo mode uses simulated values and isolated settings.

## Worker lifecycle and generation safety (1.1.1)

The widget owns at most one FetchThread until queued completion has released it. Each worker receives a monotonically increasing generation. Explicit queued Qt connections deliver result, error and completion signals to widget slots.

Result and error slots verify sender identity, generation and widget state. The first eligible terminal signal consumes its generation before session revalidation and result or error acceptance. Stale, foreign and duplicate terminal signals cannot update the display or cache.

Pause, session blocking, reset and shutdown invalidate outstanding generations. Resume defers a replacement refresh while a worker is still owned. Account-changing actions require an idle widget and repeat relevant guards after modal dialogs.

Queued completion verifies worker identity, waits for native thread cleanup, clears ownership and schedules deletion with deleteLater(). A pending refresh may start only after release and only when the current session permits it.

Shutdown marks the widget as closing, invalidates the generation, clears pending refresh and stops refresh, age and DPI timers. A running worker receives a cooperative interruption request. The widget remains hidden until safe worker release, then the application quits. Forced thread termination is not used.

Cooperative interruption does not guarantee immediate cancellation of synchronous Playwright operations.

## Shared request budget and terminal publication

RequestBudget uses a monotonic deadline and cooperative interruption checkpoints. Each worker invocation owns one budget, shared with authentication. Supported operation timeouts are capped by the remaining budget. Polling waits are divided into bounded steps.

The worker run method owns terminal signal publication. The fetch method returns values only after resource cleanup. Cancellation suppresses terminal publication; deadline exhaustion produces a timeout error unless cancellation takes precedence. Primary failures are preserved when ordinary secondary cleanup failures occur.

Response callbacks record terminal cancellation or deadline failures for propagation to the worker. CODE-03D adds deferred response processing, terminal-state propagation and additional cancellation and deadline checkpoints.

The shared request budget provides cooperative cancellation and deadline-aware timeouts where supported. It does not establish a hard wall-clock deadline for synchronous driver communication, JavaScript evaluation, response body retrieval, keyring access or resource cleanup.

## Transient transport failures and refresh backoff

The worker publishes typed deadline, network or server failure metadata before emitting an eligible terminal error. HTTP 500, 502, 503 and 504 are classified as transient server failures. Authentication rejection, rate limiting and JSON errors are not automatically treated as transient transport failures. Successful observed responses can recover a failed direct retrieval.

The widget accepts failure metadata only through its existing worker identity, generation and session guards. Temporary backoff doubles the configured interval for successive transient failures, with the failure counter capped at three and the effective interval capped at 60 minutes. The configured preference remains unchanged. Non-transient failures and pause/resume preserve the temporary state. Successful validated cache persistence, session blocking, session reset and committed account selection clear it.

This mechanism does not provide a hard wall-clock cancellation guarantee.

## O2 client, parser and internal data contract (1.1.1)

`o2_client.py` owns browser communication, response observation, direct API retrieval and resource cleanup. It receives the shared request budget, account selectors, profile root and diagnostic callbacks from the worker. Qt signals and worker ownership remain in `app.py`.

`o2_parser.py` interprets decoded responses independently of Qt, Playwright and network access. `parse_candidate(payload, ref, *, auto, phone)` returns a candidate dictionary, None for an evidenced selection mismatch, or raises a typed invalid-data error for missing or invalid required identity or balance data. Automatic selection requires valid product identity evidence; explicit selection bypasses automatic product matching but still honors an enabled phone filter. The candidate is not an authorization decision or a validated account record; downstream `data_validation.py` remains responsible for account-data validation.

`o2_auth.py` provides shared origin validation for the approved login, dashboard and API hosts. Accepted origins require HTTPS, the exact approved hostname, no user information and either the default port or explicit port 443. Malformed or ambiguous URL forms are rejected. Direct browser API fetches check dashboard and target origins and use redirect rejection. Observed API responses with redirect ancestry are rejected before response-body processing.

These controls protect the implemented request and response boundaries; they are not a general browser network confinement mechanism. JavaScript origin and redirect policy checks include static tests, not live browser execution.

The CODE-04 six-module dependency review found no circular static imports. CODE-06 adds the dependency-free shared error contract module `error_types.py`; client, parser, authentication and application boundaries consume typed errors without introducing a Qt dependency into the parser. Client and parser imports are independent of Qt; the parser has no Playwright dependency. The existing PyInstaller entry point and installer distribution layout remain unchanged. Actual packaged module inclusion and runtime behavior require final build verification.

## Demo crash-report boundary (1.1.1)

The production `main()` demo branch reports ordinary `Exception` failures escaping `run_gui()` through `_report_uncaught(*sys.exc_info())` while the temporary demo root is still active, then returns 1. The existing `finally` restores ROOT, CONFIG and CACHE; the temporary directory context removes demo state. Normal demo returns and non-demo exception handling remain unchanged. This boundary does not cover arbitrary BaseException failures, forced process termination or direct construction of a demo Widget outside the production entry point.

## Typed error classification and selection evidence (1.1.1)

The shared contract defines 14 public error categories: login_origin_blocked, phone_not_found, product_not_found, missing_credentials, login_unconfirmed, login_rejected, session_expired, access_denied, network_offline, server_unavailable, timeout, invalid_data, browser_error and other. Operational exceptions carry a typed classification; InvalidDataError retains ValueError compatibility. Request deadline and transient transport metadata are handled independently of public error labels. Unexpected untyped exceptions map to other, rather than matching words or numbers in their messages. At the browser navigation boundary, an explicit Chromium net::ERR_INTERNET_DISCONNECTED token on the first exception line is classified as network_offline, with or without the Playwright operation prefix. Cancellation and request deadlines retain priority. DNS failures and tokens appearing only in the call log do not establish an offline condition. The UI accepts exact category tokens and retains localized labels and fixed guidance. Existing worker identity, generation and session guards remain in force.

A confirmed mismatch requires meaningful product or phone identity, not merely absence of a match. Missing or malformed identity and invalid balance data are distinct from an explicitly different subscription. For a matching phone with a different product, the producer reports product_not_found; confirmed different phones report phone_not_found. Ambiguous responses cannot by themselves establish a mismatch. Successful matching responses can recover earlier endpoint failures.

HTTP classification requires an exact integer status, excluding Boolean and floating-point values; recognized authentication, access and server failures retain priority. Unknown status and generic failures remain generic rather than masquerading as mismatches. JSON failures map to invalid_data. Public category and retry eligibility remain separate: a server label alone is insufficient to trigger backoff, and mixed non-transient failures can prevent transient retry metadata. No hard deadline or full live failure classification guarantee is implied.

The gear menu offers a normal rediscovery command (not a toggle), using the existing guarded selection transaction to restore automatic discovery while retaining the optional phone filter. It is absent from demo mode. No new manual subscription-selection UI is introduced.

## Bounded log storage and inspection (SEC-04)

`log_manager.py` owns `format_event`, `write_event`, `clear_logs` and `inspect_log`. Typed events accept exact field sets and validated values; response summaries expose only allowlisted structural keys and counts. Crash reporting uses fixed error categories, not exception text or tracebacks. Debug mode intentionally forces diagnostics; demo routing uses its isolated root.

Diagnostic and crash files have respective limits of 512 KiB and 128 KiB, with two rotated generations each (1.875 MiB combined managed log capacity). Oversized legacy files are removed on accepted writes; existing content is not retroactively sanitized. A thread lock and cooperating process lock coordinate storage operations. Clearing preserves the lock and unrelated state; partial deletion may occur on failure, and subsequent writes may recreate logs.

Storage rejects unsafe paths, reparse points and multiply linked files. `inspect_log(root, name)` accepts only the two active log names, does not create storage, validates ancestors and returns path and directory/file snapshots. The GUI repeats inspection after localized confirmation and rejects changed snapshots. Missing files and launch failures are handled separately. External launch is not atomic with inspection; protection against arbitrary concurrent same-user tampering is not guaranteed. Linux asynchronous opener exit failures are not detected by spawn-error handling.

## Application-controlled Qt text rendering (DEP-01)

The central Widget.label factory sets QLabel text format to Qt.TextFormat.PlainText before assigning content. All four explicit QMessageBox construction sites select the same plain-text format.

The safe_tooltip(text) helper centralizes tooltip formatting. Empty input returns an empty string. CRLF and CR are normalized to LF; html.escape with quote=True escapes input text; a fixed Qt wrapper and controlled line-break markup provide multiline display. All eleven application tooltip setters use this helper.

The application uses installed system font families, Segoe UI on Windows and DejaVu Sans on Linux. No explicit external font-loading API is used in the reviewed production modules. Static guardrails protect the reviewed font and text-format boundaries, with GUI regression covering plain text, literal tooltip content, line breaks and empty content.

The fixed tooltip wrapper still uses Qt's text-formatting machinery. Implicit Qt-created labels, system font discovery, font fallback and native parser behavior are outside the central plain-text guarantee. These changes do not replace or patch Qt 6.12.1 and do not establish native CVE unreachability.

## Qt Network distribution boundary (DEP-02)

Qt Widgets provides the application GUI; Playwright and its browser
provide O2 communication. The Windows packaging configuration excludes
PySide6.QtNetwork and seven associated native files from both binary
and data collection tables.

The recursive distribution guard rejects the seven excluded basenames
case-insensitively. Existing MSVC and software OpenGL renderer guards
remain active.

This is a distribution boundary, not a general network sandbox.
It does not remove Python networking, Playwright networking, OpenSSL,
operating-system networking or the external browser runtime.

Recorded static imports, clean experimental packaging, demo observations
and limited existing-account live refresh support the exclusion.
Complete dynamic-loading reachability has not been established.

## Block B - Windows acceptance at closure

The final Windows 1.2.0 candidate passed the controlled build,
applicable automated regression and packaged acceptance on
Windows 10 and Windows 11. See [Block B acceptance](BLOCK_B_ACCEPTANCE.md)
for exact artifact identities, results and verification limitations.

Earlier pending Windows acceptance statements are historical.
Block C subsequently completed Linux revalidation. Block D ended incomplete.
Release status: HOLD.


## Block B - Windows integration and shared user guidance

### Windows notification area

tray_windows.py implements Windows-only foreground tracking using SetWinEventHook with EVENT_SYSTEM_FOREGROUND and WINEVENT_OUTOFCONTEXT. The tracker belongs to the GUI thread and retains its native callback for the hook lifetime. Recognized shell notification-area windows preserve the logical widget activation state; unrelated foreground windows clear it. Shell classification checks window class and ownership against the primary taskbar process. Unknown state is handled conservatively.

The tracker does not install keyboard or mouse hooks, inject code, collect window titles or persist foreground history. Native initialization failures retain Qt fallback behavior. Shutdown disables tracking and attempts to remove the hook. Failed native cleanup retains callback ownership. Existing closing, modal and persistent visibility guards remain applicable.

Windows 10 and Windows 11 notification-area acceptance passed. Rapid clicks may be classified by Qt as double clicks; non-Trigger activation reasons remain ignored.

### Setup guide and local help

The shared first-run guide presents localized plain-text guidance and the My O2 access warning. Manual reentry is available through application settings outside demo mode. Opening the guide does not itself reset credentials or retained preferences. The complete retained-settings recovery workflow remains deferred.

The Help action selects the local Czech or English HTML asset according to the application language and opens it in the default browser. Help is available in demo mode and requires no additional runtime dependency. Windows payload integrity is enforced by the pre-installer runtime validator. Block C verified both packaged help files and exercised both languages on Cinnamon and Xfce.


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

The shared setup guide and both local HTML help assets passed
targeted packaged acceptance on Cinnamon X11 and Xfce X11.
Historical native Linux tray and startup module identities
remain unchanged.
