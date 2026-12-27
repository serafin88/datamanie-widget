# Architecture

`app.py` owns the PySide6 UI, refresh and age timers, cached values, settings, single-instance lock and FetchThread. The worker delegates O2 retrieval to `o2_client.py`, which uses Playwright with installed Edge on Windows and a persistent browser profile. `o2_parser.py` interprets decoded API responses and selects subscription candidates using automatic tariff detection and the optional independent phone filter. The UI receives results via thread signals. The browser worker is not destroyed while still running.

`o2_auth.py` handles OS keyring credentials and DOM-based login. Credential entry requires the exact approved HTTPS login origin. Session reset blocks loading until local cleanup succeeds. No plaintext credential fallback is intended.

Windows state is under `%APPDATA%/DatamanieWidget`: settings.json, last_data.json, browser-profile, diagnostic.log and crash.log. Linux has a separate configuration directory; source regression has passed but Linux runtime support is not established for 1.1.1. Autostart uses the current user's Run registry entry and the normal executable. Dynamic Windows DPI handling is described in DPI_WORKAROUND.md.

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

The shared contract defines 14 public error categories: login_origin_blocked, phone_not_found, product_not_found, missing_credentials, login_unconfirmed, login_rejected, session_expired, access_denied, network_offline, server_unavailable, timeout, invalid_data, browser_error and other. Operational exceptions carry a typed classification; InvalidDataError retains ValueError compatibility. Request deadline and transient transport metadata are handled independently of public error labels. Unexpected untyped exceptions map to other, rather than matching words or numbers in their messages. The UI accepts exact category tokens and retains localized labels and fixed guidance. Existing worker identity, generation and session guards remain in force.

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
