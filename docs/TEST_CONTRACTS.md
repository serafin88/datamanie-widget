# Test contracts — Datamanie Widget 1.3.0 and historical reference

Version 1.2.0 was published on 2026-12-30. Version 1.3.0 is feature-frozen; consult the official releases page for publication status. Earlier release HOLD statements below describe historical snapshots.

## SETUP-01 — 1.3.0 development

Acceptance criteria. Results are recorded separately.

Current source inventory: 35 unittest modules and five standalone scripts
listed in release_gates.py. The older 32-module inventory and SETUP-01.B
limited-introduction contract below describe 1.2.0, not the unified wizard.
Current wizard bindings are test_setup_flow.py (action and draft decisions),
test_setup_commit.py (conflict, persistence and rollback), test_setup_install.py
(native event readers), and test_widget_gui.py (real Qt dialog controls with
isolated profile and mocked native/account boundaries). The GUI tests cover
clean cancellation, one-time event acknowledgment, deferred setup, local
translation, Back, warning, icon and final-page acceptance. Sign-in is a
separate optional step after save; opening the guide alone writes nothing.

- S01 — Clean profile, save and defer login. No repeated introduction.
- S02 — Upgrade with an account. Keep identity, cache and credentials.
- S03 — Reset preferences. Preserve pause, diagnostics and account protection.
- S04 — Load legacy and extended retained profiles with optional fields missing.
- S05 — Cancel each page. Preserve settings and leave the installation pending.
- S06 — Check unchanged or invalid events, source, demo, CLI, duplicate and handoff.
- S07 — Start automatically first. Complete setup once through the menu.
- S08 — Reject damaged profiles, partial credentials and reset barriers.
- S09 — Change profile, credentials, registration or installation during editing. Reject stale writes.
- S10 — Inject write, verification and rollback failures. Inspect both resources after restart.
- S11 — Compare legacy, modified and foreign registrations. Preserve foreign entries.
- S12 — Exercise both cleanup paths and retry after credential deletion failure.
- S13 — Check negative coordinates, removed displays, scale limits and tray loss.
- S14 — Check pending workers, pause, backoff, reentry and shutdown.
- S15 — Inspect Czech and English text, keyboard navigation, small screens and Back.
- S16 — Windows 10 and 11. Upgrade, reinstall, change path, silent and delayed launch.
- S17 — Mint Cinnamon and Xfce. Install, configure, reinstall, remove and purge with two users.
- S18 — Run both native suites, five standalone scripts, packaging and bilingual help checks.
- S19 — Verify the bundled window icon on message boxes and setup dialogs; preserve severity symbols.

## INSTANCE-01 — 1.3.0 contract supplement

The historical 1.2.0 inventory below is retained. Current affected modules:

- `test_instance_migration_linux.py`: separate demo runtime lock, cross-process
  contention across distinct temporary profiles, live/demo coexistence,
  reacquisition after exit, missing/unsafe runtime rejection, failure cleanup
  and descriptor balance.
- `test_startup_failure_linux.py`: manual and automatic duplicate dispatch,
  system-locale notification without profile access, notification failure,
  headless/privileged suppression and nonfatal migration/diagnostic failure.
- `test_startup_linux.py`: exact legacy migration, missing/modified/foreign
  entries, symlink rejection, I/O failure and exchange/rollback collision checks.
- `test_native_installation.py`: installed desktop entry includes `--autostart`.

Synthetic collision tests do not establish atomic conditional filesystem or
registry updates. Real GUI delivery, login and packaged acceptance are separate.

> **Release context (2026-12-30).** The static inventory below predates the final [regression results](TEST_REPORT.md). Its coverage limits still apply. See [release strategy](ROADMAP.md#release-strategy).

Status: development reference; release HOLD. This document describes the test snapshot, not a new acceptance result.

## Authority and scope

`release_gates.py` defines 32 unittest modules and five standalone scripts. `run_linux_regression.py` consumes the same inventory without executing Windows orchestration. The reviewed archive contains 44 source/document files; SHA-256 `0e9aafb71c8381cc308652685867ccaf6301c37884a78311bfa3165ffb82a081`. All 44 manifest entries verified. Production files are not included in this archive: bindings below describe test-side references, not independently verified production implementations. Test names are static declarations, not executed-case counts (subtests, inheritance and generated cases may differ).

## Execution and evidence

Use the locked dedicated environment in BUILD.md and TESTING.md. Windows reference: CPython 3.15.3 x64, native Qt windows backend; Linux reference: Python 3.14.4, native xcb, unprivileged X11 session, dedicated venv. Close running widget. Run from repository root with `-E -s -X utf8 -u -B`; use `-m unittest -v module` for selected unittest modules and execute standalone scripts directly. Never use optimized Python: standalone assertions are essential. Windows gate compiles root Python sources, runs unittest then standalone scripts, with 300-second subprocess timeout and fail-fast. Linux runner additionally checks exact test inventory, compiles packaging/linux Python sources and compares source hashes before/after, even on failure. Preserve stdout/stderr and exit code; report skips separately. Native Linux skips on Windows are not PASS. Windows symbolic-link cases may require elevated privileges; use isolated targeted runs, never change system policy merely to pass. No actual account access, live credential writes or real startup registration in synthetic tests. Real native integration and packaged acceptance remain separate.

## Critical contracts and change rules

- SEC-01: exactly one persistent Chromium launch in o2_client.fetch_account_data; FetchThread.run delegates through _fetch using shared budget; guarded browser_options passed as kwargs. Review launch options, origin checks, cancellation and credential access together. SEC-02: dangerous account-mutating CLI entrypoints remain disabled.
- DEP-01: no explicit external font-loading APIs (QFontDatabase, QRawFont, FontLoader, addApplicationFont, addApplicationFontFromData) in the ten enumerated application modules. System font loading and native Qt vulnerabilities are outside this guard. Direct QLabel construction must be argument-free, assigned to a simple name, immediately followed by `.setTextFormat(Qt.TextFormat.PlainText)`; set parent afterwards. Direct QMessageBox construction also requires immediate PlainText. Every direct constructor must be covered. Do not enable RichText to format notices; use separate plain labels and fonts.
- DEP-01 tooltips: all ordinary setters use exactly one `safe_tooltip` argument. Three reviewed exceptions have exact call AST and normalized source SHA-256: `_init_tray` (`self._tray.setToolTip(APP_NAME)`), `_update_tray` (`tray.setToolTip(text)`), `update_credit_presentation` (`widget.setToolTip(tooltip)`). APP_NAME must have one assignment to Datamanie Widget. Fingerprints include decorators and method lines, normalize CRLF/CR to LF, and are independent of AST dump formatting. Review full changed method and exact call before updating a fingerprint; never refresh blindly. Formatting changes can trigger this guard without changing behavior.
- DEP-02: distribution filters, native notices, image plugins and license collection are guarded by synthetic fixtures; actual packaged payload still requires release gates and acceptance.
- HELP-01: local bundled cs.html/en.html selected by widget language, actual local QUrl, mocked desktop opener, failure warning, shutdown guard; demo help allowed. SETUP-01.B limited reentry: initial invocation persists welcome_seen; manual invocation does not; Yes opens credential editor, No does not; demo and closing block both. Five plain labels, bold notice heading, CAPTCHA text, default No and non-auto-default Yes are checked. Actual Escape and visual appearance remain manual checks. Menu exact hierarchy: Nastavení aplikace / Application settings; Průvodce nastavením… / Setup guide…; Help directly before About; diagnostic and crash log commands end in U+2026. Menu signal must pass initial=False, not Qt checked state. Tests mock exec and browser/credential callbacks; do not infer full wizard recovery support.
- Tray: shared tests extract production AST methods and supply fake Qt/native dependencies; Windows tracker tests mock foreground backend and verify shell preservation, other/unknown clearing, reset, hook cleanup and fallback; Linux tests mock X11 native calls. Real shell, XCB, DPI and shutdown acceptance remain separate.
- Privacy: exact path, line, category and file hash approvals; changed source requires review, not blanket renewal. Source inventory, distribution inventory, notices and manifest verification are distinct from source regression.

## Targeted regression matrix

| Change | Run modules/scripts (prefix test_) |
|---|---|
| Authentication/origin/credentials | auth_protection, o2_origin, request_auth, request_budget, credentials_lifecycle, session_integration, request_worker, worker_lifecycle, demo_isolation, security, security_regressions |
| Request cancellation or worker | request_budget, request_auth, request_worker, worker_lifecycle, auth_protection, credentials_lifecycle, credit_integration |
| Parser/data/credit | o2_parser, data_validation, credit_balances, credit_enrichment, credit_integration, credit_presentation, widget_values, widget_gui, localization |
| GUI/menu/help/setup | widget_gui, widget_values, localization, demo_isolation, security_regressions, tray |
| Tray/backend | tray, tray_linux, tray_windows, widget_gui, worker_lifecycle, security_regressions |
| Logging/privacy | log_manager, error_labels, source_inventory, release_gates, security_regressions, demo_isolation |
| Startup/install/uninstall | startup_cli, startup_dispatch, startup_linux, startup_failure_linux, native_installation, instance_migration_linux, uninstall_cli_linux, uninstall_frontend_linux, uninstall_icon_linux, uninstall_linux, widget_gui, demo_isolation |
| Packaging/gates/licenses | release_gates, source_inventory, native_installation, security_regressions; then relevant actual build gates |

Matrix is a minimum starting point, not permission to omit other affected tests. Full platform regression is mandatory at release gates. Before changes inspect actual test bindings, fixtures and exact expectations; prepare test changes together with implementation. Preserve historical evidence. Update this document when inventory, bindings, prerequisites or assertions change.

## Per-module contract inventory

The following static inventory lists every gate entry, direct imports, explicit test declarations, source extraction/patch references and platform skip expressions. It is an index into authoritative test code, not a substitute for reading assertions. Names of mocks are test-side references and may include fixture members.

### `test_data_validation.py`

Regression tests for the dependency-free data validation module.

Direct imports: `import unittest`; `from pathlib import Path`; `from tempfile import TemporaryDirectory`; `from data_validation import read_json_object, validate_settings, validate_session_settings, SESSION_BLOCK_REASONS, validate_account_data, validate_refresh_session, validate_session_write`.

Declared test functions/methods (146):

- `test_valid_object`, `test_empty_object`, `test_unicode_object`, `test_empty_file`, `test_malformed_json`, `test_array_root`, `test_numeric_root`, `test_string_root`
- `test_boolean_root`, `test_null_root`, `test_duplicate_keys`, `test_nested_duplicate_keys`, `test_nan_constant`, `test_positive_infinity`, `test_negative_infinity`, `test_invalid_utf8`
- `test_missing_file`, `test_directory_instead_of_file`, `test_default_settings`, `test_missing_settings`, `test_invalid_settings`, `test_unknown_status`, `test_non_object_settings`, `test_initial_language`
- `test_invalid_language`, `test_valid_theme`, `test_invalid_theme`, `test_valid_scale`, `test_invalid_scale`, `test_valid_interval`, `test_invalid_interval`, `test_valid_boolean_preferences`
- `test_invalid_paused`, `test_invalid_diagnostics`, `test_invalid_welcome_seen`, `test_valid_coordinates`, `test_coordinate_boundaries`, `test_incomplete_coordinates`, `test_invalid_coordinates`, `test_reset_pending`
- `test_reset_not_pending`, `test_invalid_reset_flag`, `test_valid_dashboard_reference`, `test_invalid_dashboard_reference`, `test_valid_phone`, `test_invalid_phone`, `test_unknown_keys_removed`, `test_input_not_modified`
- `test_first_run`, `test_clean_unconfigured`, `test_configured_account`, `test_configured_with_artifacts`, `test_explicit_selection`, `test_missing_config_with_credentials`, `test_missing_config_with_artifacts`, `test_invalid_config`
- `test_non_object_config`, `test_incomplete_config`, `test_invalid_reference`, `test_invalid_phone`, `test_partial_credentials`, `test_unavailable_credentials`, `test_unknown_credential_state`, `test_orphaned_artifacts`
- `test_pending_reset`, `test_invalid_reset_flag`, `test_all_known_reasons_preserved`, `test_unknown_reason_normalized`, `test_inactive_reason_cleared`, `test_invalid_config_priority`, `test_invalid_flag_priority`, `test_existing_barrier_priority`
- `test_selector_priority`, `test_credential_priority`, `test_preferences_preserved`, `test_input_not_modified`, `test_valid_record`, `test_numeric_normalization`, `test_empty_allowance_remaining`, `test_full_allowance_remaining`
- `test_fractional_allowance`, `test_non_object_record`, `test_empty_record`, `test_missing_required_fields`, `test_zero_total`, `test_negative_total`, `test_boolean_total`, `test_invalid_total_types`
- `test_nonfinite_total`, `test_overflowing_total`, `test_maximum_finite_total`, `test_negative_remaining`, `test_remaining_above_total`, `test_boolean_remaining`, `test_invalid_remaining_types`, `test_nonfinite_remaining`
- `test_overflowing_remaining`, `test_unknown_credit`, `test_numeric_credit_string`, `test_negative_credit`, `test_boolean_credit`, `test_invalid_credit_types`, `test_nonfinite_or_overflowing_credit`, `test_aware_timestamp`
- `test_naive_timestamp`, `test_utc_timestamp`, `test_invalid_timestamp_format`, `test_invalid_timestamp_type`, `test_iso_expiry_precedence`, `test_legacy_expiry`, `test_legacy_expiry_with_spaces`, `test_unknown_expiry`
- `test_missing_expiry`, `test_invalid_iso_expiry`, `test_invalid_legacy_expiry`, `test_invalid_iso_never_falls_back`, `test_no_usable_account_values`, `test_missing_optional_allowance`, `test_valid_reference`, `test_invalid_reference`
- `test_valid_phone_filter`, `test_invalid_phone_filter`, `test_unknown_fields_removed`, `test_input_not_modified`, `test_ready_account`, `test_ready_with_artifacts`, `test_ready_explicit_selection`, `test_clean_unconfigured`
- `test_first_run`, `test_missing_config`, `test_invalid_config`, `test_incomplete_config`, `test_invalid_selector`, `test_partial_credentials`, `test_unavailable_credentials`, `test_unknown_credentials`
- `test_orphaned_artifacts`, `test_external_reference_change`, `test_external_phone_change`, `test_external_preferences_change`, `test_disk_barrier`, `test_memory_barrier`, `test_memory_barrier_priority`, `test_unknown_memory_reason`
- `test_invalid_memory_flag`, `test_inputs_not_modified`

### `test_log_manager.py`

Permanent regression tests for bounded and sanitized logging.

Direct imports: `import contextlib`; `import io`; `import os`; `import tempfile`; `import unittest`; `from pathlib import Path`; `from unittest.mock import patch`; `from log_manager import LogEvent as E, format_event, write_event, clear_logs, DIAGNOSTIC_LIMIT, CRASH_LIMIT`.

Skip conditions: `self.skipTest('Symbolic link unavailable: ' + type(exc).__name__)`.

Declared test functions/methods (47):

- `test_all_event_types`, `test_unknown_events`, `test_unexpected_fields`, `test_missing_fields`, `test_error_categories`, `test_invalid_categories`, `test_retry_categories_and_attempts`, `test_invalid_retry_attempts`
- `test_invalid_retry_status`, `test_valid_scales`, `test_invalid_scales`, `test_invalid_dpi`, `test_switch_variants`, `test_invalid_response_shapes`, `test_invalid_event_has_no_side_effects`, `test_invalid_console_flag`
- `test_diagnostic_and_crash_routing`, `test_console_matches_validated_record`, `test_rotation_and_retention`, `test_oversized_legacy_files`, `test_clear_scope_and_idempotence`, `test_clear_missing_root`, `test_non_directory_root`, `test_nonregular_log_rejected`
- `test_hardlinked_log_rejected`, `test_symlink_log_rejected`, `test_storage_failure_is_nonfatal`, `test_concurrent_thread_writes`, `test_concurrent_process_writes`, `test_busy_process_lock_and_recovery`, `test_rotation_failure_prevents_overflow`, `test_partial_clear_failure`
- `test_resume_after_clear`, `test_symlink_root_rejected`, `test_unexpected_lock_content_rejected`, `test_inspect_regular_logs`, `test_inspect_missing_root`, `test_inspect_missing_file`, `test_inspect_invalid_names`, `test_inspect_invalid_root`
- `test_inspect_nonregular_paths`, `test_inspect_hardlink_rejected`, `test_inspect_file_symlink_rejected`, `test_inspect_root_symlink_rejected`, `test_inspect_ancestor_symlink_rejected`, `test_inspect_changed_file_snapshot`, `test_inspect_replaced_file_snapshot`

### `test_o2_origin.py`

Direct imports: `import unittest`; `from types import SimpleNamespace`; `from o2_auth import is_trusted_origin, require_login_origin`.

Declared test functions/methods (28):

- `test_https_default_port`, `test_https_explicit_port`, `test_uppercase_host`, `test_http_rejected`, `test_other_scheme_rejected`, `test_other_port_rejected`, `test_invalid_port_rejected`, `test_out_of_range_port_rejected`
- `test_empty_port_rejected`, `test_username_rejected`, `test_password_rejected`, `test_empty_userinfo_rejected`, `test_host_suffix_rejected`, `test_host_prefix_rejected`, `test_trailing_dot_rejected`, `test_host_in_userinfo_rejected`
- `test_host_in_query_rejected`, `test_relative_url_rejected`, `test_whitespace_rejected`, `test_control_character_rejected`, `test_backslash_rejected`, `test_malformed_url_rejected`, `test_nonstring_rejected`, `test_empty_url_rejected`
- `test_unapproved_expected_host_rejected`, `test_cross_origin_rejected`, `test_login_guard_valid`, `test_login_guard_invalid`

### `test_o2_parser.py`

Permanent tests for the standalone O2 response parser.

Direct imports: `import unittest`; `from datetime import datetime`; `from o2_parser import _walk_containers, response_shape, parse_data, discover_refs, normalize_phone, phone_numbers, is_datamanie`.

Declared test functions/methods (45):

- `test_nested_containers`, `test_scalar_ignored`, `test_depth_limit`, `test_depth_boundary`, `test_invalid_type`, `test_schema_count`, `test_private_values_excluded`, `test_valid_balance`
- `test_nested_balance`, `test_prefer_100_gib`, `test_zero_remaining`, `test_full_remaining`, `test_negative_remaining`, `test_remaining_above_total`, `test_zero_total`, `test_no_usable_account_values`
- `test_invalid_root`, `test_missing_balance`, `test_wrong_unit`, `test_expiry`, `test_missing_expiry`, `test_timestamp_timezone`, `test_reference_discovery`, `test_duplicate_reference`
- `test_invalid_reference`, `test_local_number`, `test_international_number`, `test_invalid_length`, `test_foreign_number`, `test_phone_discovery`, `test_string_product_code`, `test_numeric_product_code`
- `test_unrelated_tariff`, `test_auto_matching_tariff`, `test_auto_wrong_tariff`, `test_manual_wrong_tariff_allowed`, `test_matching_phone`, `test_nonmatching_phone`, `test_missing_phone`, `test_disabled_phone_filter`
- `test_manual_phone_filter_retained`, `test_reference_preserved`, `test_input_not_modified`, `test_missing_total_preserves_remaining`, `test_rejection_precedes_parsing`

### `test_request_auth.py`

Regression tests for shared authentication deadlines and cancellation.

Direct imports: `import inspect`; `import unittest`; `from o2_auth import login_automatically`; `from request_budget import RequestBudget, RequestCancelled, RequestDeadlineExceeded`.

Declared test functions/methods (15):

- `test_successful_authentication`, `test_shared_budget_caps_operations`, `test_cancel_before_authentication`, `test_cancel_after_tab_wait`, `test_deadline_after_tab_wait`, `test_locator_lookup_propagates_cancellation`, `test_disallowed_origin_blocks_credentials`, `test_enter_fallback_uses_remaining_budget`
- `test_missing_optional_tabs_are_tolerated`, `test_cancel_during_fill`, `test_deadline_during_fill`, `test_cancel_during_submit_click`, `test_cancel_during_enter_fallback`, `test_origin_change_blocks_further_credentials`, `test_budget_is_mandatory_keyword_only`

### `test_request_budget.py`

Deterministic regression tests for request deadlines and cancellation.

Direct imports: `import unittest`; `from request_budget import RequestBudget, RequestCancelled, RequestDeadlineExceeded`.

Declared test functions/methods (30):

- `test_initial_checkpoint`, `test_initial_remaining`, `test_operation_cap`, `test_overall_cap`, `test_elapsed_time`, `test_deadline_not_reset`, `test_checkpoint_cancelled`, `test_timeout_cancelled`
- `test_cancellation_priority`, `test_exact_deadline`, `test_expired_remaining`, `test_submillisecond_timeout`, `test_invalid_total_budget`, `test_invalid_operation_cap`, `test_independent_budgets`, `test_distinct_exceptions`
- `test_zero_wait`, `test_default_quantum`, `test_custom_quantum`, `test_short_wait`, `test_cancel_before_wait`, `test_cancel_during_wait`, `test_zero_wait_cancelled`, `test_wait_deadline_cap`
- `test_first_quantum_capped`, `test_submillisecond_wait`, `test_slow_waiter`, `test_invalid_wait_duration`, `test_invalid_wait_quantum`, `test_repeated_waits`

### `test_request_worker.py`

Regression tests for worker deadlines, cancellation and resource cleanup.

Additional offline navigation contracts (BLOCK B.10.D.9):

- `test_frozen_navigation_offline_category`: recognizes an explicit offline token without the Playwright operation prefix.
- `test_frozen_offline_preserves_cancellation`: cancellation retains priority.
- `test_frozen_offline_preserves_deadline`: the request deadline retains priority.
- `test_offline_token_suffix_and_call_log_remain_other`: rejects extended tokens and tokens present only in subsequent call-log lines.

These tests exercise the integrated production worker and navigation path.


Direct imports: `import ast`; `import unittest`; `from pathlib import Path`; `from unittest.mock import patch`; `from request_budget import RequestCancelled, RequestDeadlineExceeded`; `from log_manager import LogEvent, format_event`; `from o2_parser import response_shape as actual_response_shape`.

Explicit bindings: `IntegratedContext.__init__`, `Path.replace`.

Declared test functions/methods (190):

- `test_normal_context_enter_and_exit`, `test_context_cleanup_failure_after_success`, `test_context_preserves_cancellation`, `test_context_preserves_deadline`, `test_context_preserves_ordinary_error`, `test_context_cannot_suppress_primary_failure`, `test_normal_explicit_close`, `test_explicit_close_failure_after_success`
- `test_explicit_close_preserves_cancellation`, `test_explicit_close_preserves_deadline`, `test_explicit_close_preserves_ordinary_error`, `test_secondary_diagnostics_omit_private_details`, `test_unrelated_exception_cannot_suppress_cleanup_failure`, `test_unrelated_exception_cannot_skip_final_checkpoint`, `test_success_publishes_one_result`, `test_cancel_before_fetch`
- `test_cancel_during_fetch`, `test_cancel_before_publication`, `test_deadline_publishes_one_timeout_error`, `test_deadline_before_publication`, `test_ordinary_exception_publishes_one_error`, `test_ordinary_exception_during_cancellation_is_silent`, `test_cancellation_suppresses_pending_deadline_error`, `test_exactly_one_shared_budget`
- `test_repeated_invocations_own_independent_budgets`, `test_cleanup_failure_prevents_result_publication`, `test_valid_response_collected`, `test_foreign_hostname_ignored`, `test_unselected_reference_ignored`, `test_cancel_before_response_read`, `test_deadline_before_response_read`, `test_cancel_during_response_read`
- `test_deadline_during_response_read`, `test_first_terminal_exception_preserved`, `test_subsequent_responses_ignored`, `test_ordinary_response_failure_is_recoverable`, `test_cancellation_precedes_response_failure`, `test_cancelled_discovery_does_not_collect_references`, `test_main_checkpoint_propagates_recorded_exception`, `test_diagnostics_omit_private_payload_and_error_details`
- `test_result_published_after_both_cleanup_operations`, `test_navigation_cancellation`, `test_navigation_offline_category`, `test_navigation_dns_error_remains_other`, `test_navigation_offline_preserves_cancellation`, `test_navigation_offline_preserves_deadline`, `test_callback_cancellation`, `test_navigation_deadline`
- `test_callback_deadline`, `test_context_close_failure_prevents_result`, `test_deadline_survives_context_close_failure`, `test_cancellation_survives_context_close_failure`, `test_playwright_exit_failure_prevents_result`, `test_cancellation_during_cleanup`, `test_worker_enters_authentication_once`, `test_authentication_receives_original_budget`
- `test_navigation_consumes_authentication_budget`, `test_successful_authentication_result_after_cleanup`, `test_authentication_cancellation`, `test_authentication_deadline`, `test_rejected_authentication`, `test_missing_credentials_prevent_browser_startup`, `test_successful_request_uses_operation_cap`, `test_remaining_budget_caps_timeout`
- `test_pre_request_cancellation`, `test_pre_request_deadline`, `test_cancellation_during_evaluate`, `test_deadline_during_evaluate`, `test_local_timeout_preserves_shared_budget`, `test_json_error_contract`, `test_network_error_contract`, `test_foreign_origin_prevents_evaluation`
- `test_navigation_retry_uses_remaining_budget`, `test_navigation_retry_limit`, `test_unexpected_exception_propagates`, `test_cancellation_during_retry_wait`, `test_response_event_does_not_read_body`, `test_finished_event_does_not_read_body`, `test_incomplete_response_is_not_drained`, `test_failed_response_is_discarded`
- `test_duplicate_response_events_are_ignored`, `test_duplicate_completion_events_are_ignored`, `test_unknown_completion_event_is_ignored`, `test_distinct_requests_with_identical_url_are_retained`, `test_completion_order_is_preserved`, `test_fast_response_does_not_wait_for_slow_response`, `test_initial_completed_response`, `test_late_completed_response`
- `test_final_wait_completed_response`, `test_incomplete_response_remains_bounded`, `test_failed_response_permits_early_exit`, `test_cancellation_during_pending_response_wait`, `test_deadline_during_pending_response_wait`, `test_cancellation_during_completed_response_read`, `test_deadline_during_completed_response_read`, `test_fast_response_succeeds_while_slow_response_is_pending`
- `test_http_403_without_queued_responses_stops_immediately`, `test_http_403_with_pending_response_stops_immediately`, `test_http_403_with_completed_response_stops_immediately`, `test_missing_reference_without_queued_responses_stops_immediately`, `test_missing_reference_with_pending_response_permits_recovery`, `test_datamanie_not_found_with_completed_response_permits_recovery`, `test_http_503_retains_bounded_retry_behavior`, `test_generic_failure_with_idle_stop_stops_immediately`
- `test_invalid_data_with_pending_response_permits_recovery`, `test_public_category_does_not_imply_idle_stop`, `test_unrecognized_http_status_is_not_product_absence`, `test_invalid_http_status_types`, `test_malformed_response_envelope`, `test_parser_failure_is_invalid_data`, `test_partial_allowance_is_successful`, `test_confirmed_selection_mismatch`
- `test_mixed_mismatch_and_failed_endpoint`, `test_valid_response_overrides_earlier_failure`, `test_transport_metadata_and_public_category`, `test_invalid_status_does_not_override_transport_error`, `test_http_error_priority`, `test_missing_reference_is_generic_idle_stop`, `test_ambiguous_payload_is_invalid_data`, `test_missing_or_invalid_phone_evidence`
- `test_invalid_product_identity_types`, `test_supported_product_identity_formats`, `test_product_mismatch_with_phone_filter`, `test_combined_mismatch_category_is_order_independent`, `test_ambiguous_response_prevents_confirmed_absence`, `test_matching_phone_mismatch_with_http_failure_or_recovery`, `test_explicit_selection_preserves_product_filter_bypass`, `test_base_interval_without_failures`
- `test_exponential_backoff`, `test_failure_count_saturation`, `test_interval_cap`, `test_base_interval_not_shortened`, `test_invalid_backoff_arguments`, `test_budget_deadline_is_transient`, `test_typed_error_preserves_category_and_message`, `test_untyped_messages_do_not_classify`
- `test_cancellation_is_not_transient`, `test_invalid_typed_error_category`, `test_server_status_classification`, `test_network_and_timeout_classification`, `test_nontransient_http_statuses`, `test_malformed_api_response`, `test_combined_transient_priority`, `test_combined_mixed_failure_is_not_transient`
- `test_empty_combined_response_is_not_transient`, `test_server_failure_metadata_precedes_signal`, `test_network_failure_metadata_precedes_signal`, `test_typed_timeout_metadata_precedes_signal`, `test_budget_deadline_publishes_typed_metadata`, `test_untyped_failure_clears_previous_metadata`, `test_cancellation_publishes_no_terminal_signal`, `test_interrupted_transient_failure_is_not_published`
- `test_success_clears_previous_metadata`, `test_http_500`, `test_http_502`, `test_http_503`, `test_http_504`, `test_network`, `test_timeout`, `test_json_error`
- `test_http_401`, `test_http_403`, `test_http_429`, `test_observed_recovery`, `test_direct_recovery`, `test_cancel_during_transport`, `test_deadline_during_transport`, `test_mixed_server_json_is_not_transient`
- `test_mixed_server_network_prefers_network`, `test_mixed_network_timeout_prefers_deadline`, `test_observed_http_rejected`, `test_observed_nonstandard_port_rejected`, `test_observed_userinfo_rejected`, `test_observed_redirect_rejected`, `test_observed_explicit_https_port_accepted`, `test_direct_http_page_rejected`
- `test_direct_page_port_rejected`, `test_direct_page_userinfo_rejected`, `test_direct_invalid_endpoint_rejected`, `test_direct_explicit_https_port_accepted`, `test_javascript_redirect_policy`, `test_javascript_origin_guards`, `test_new_profile`, `test_existing_profile_without_preferences`
- `test_missing_preference_preserves_existing_data`, `test_enabled_preference_is_disabled`, `test_disabled_preference_preserves_original_bytes`, `test_invalid_preferences_fail_closed`, `test_replace_failure_preserves_original`, `test_unrelated_profile_files_preserved`

### `test_session_integration.py`

Regression tests for credential handling and session integration.

Direct imports: `import sys`; `import unittest`; `from unittest.mock import Mock, call, patch`; `from pathlib import Path`; `from tempfile import TemporaryDirectory`; `from types import SimpleNamespace`; `import app`; `from o2_auth import credential_state`.

Explicit bindings: `Path.lstat`, `Path.unlink`, `app.Qt`, `app.Widget`, `app.account_artifacts_present`, `app.credential_state`, `app.diagnostic`, `app.initial_language`, `app.load_session_settings`, `app.read_json_object`, `app.shutil`, `app.shutil.rmtree`, `app.sys`, `app.sys.platform`, `app.uninstall_cleanup`, `app.write_json`.

Declared test functions/methods (124):

- `test_missing_credentials`, `test_present_credentials`, `test_missing_email`, `test_missing_password`, `test_empty_email`, `test_whitespace_email`, `test_empty_password`, `test_invalid_email_type`
- `test_invalid_password_type`, `test_keyring_import_failure`, `test_email_read_failure`, `test_password_read_failure`, `test_credential_store_identifiers`, `test_read_only_access`, `test_no_account_artifacts`, `test_cache_artifact`
- `test_browser_profile_artifact`, `test_inaccessible_artifact`, `test_first_run`, `test_valid_existing_config`, `test_missing_config_with_account`, `test_invalid_config_preserved`, `test_block_reason_persisted`, `test_barrier_survives_reload`
- `test_barrier_write_failure`, `test_demo_does_not_read_credentials`, `test_demo_does_not_inspect_artifacts`, `test_demo_does_not_persist_barrier`, `test_nonfinite_json_rejected`, `test_failed_json_write_preserves_original`, `test_external_configuration_preserved`, `test_missing_configuration`
- `test_invalid_configuration_preserved`, `test_newly_invalid_configuration_preserved`, `test_existing_barrier_reason_preserved`, `test_unknown_previous_reason_replaced`, `test_write_failure_preserves_configuration`, `test_demo_isolation`, `test_repeated_activation`, `test_worker_interruption_order`
- `test_finished_worker_not_interrupted`, `test_barrier_persisted_before_ui_update`, `test_configured_account_write`, `test_unconfigured_account_write`, `test_first_run_write`, `test_active_barrier_prevents_write`, `test_disk_barrier_prevents_write`, `test_external_reference_preserved`
- `test_external_phone_preserved`, `test_invalid_configuration_preserved`, `test_partial_credentials_block_write`, `test_unavailable_credentials_block_write`, `test_orphaned_session_blocks_write`, `test_ordinary_write_failure_does_not_block`, `test_demo_write_isolated`, `test_demo_invalid_configuration_preserved`
- `test_begin_reset`, `test_complete_logout`, `test_complete_credential_change`, `test_barrier_before_artifact_removal`, `test_initial_write_failure`, `test_cache_removal_failure`, `test_profile_removal_failure`, `test_final_write_failure`
- `test_partial_credentials_prevent_completion`, `test_unavailable_credentials_prevent_completion`, `test_unexpected_credentials_prevent_completion`, `test_remaining_artifacts_prevent_completion`, `test_completion_without_begin_rejected`, `test_demo_reset_isolation`, `test_valid_reference_change`, `test_valid_phone_change`
- `test_enable_autodetection`, `test_invalid_reference_rejected`, `test_invalid_phone_rejected`, `test_demo_rejected`, `test_blocked_session_rejected`, `test_running_worker_rejected`, `test_external_selection_change`, `test_existing_disk_barrier`
- `test_unavailable_credentials`, `test_cache_removal_failure`, `test_configuration_write_failure`, `test_cache_removed_before_selection_commit`, `test_valid_auto_result`, `test_valid_explicit_result`, `test_demo_result_ignored`, `test_blocked_result_ignored`
- `test_paused_result_ignored`, `test_unconfigured_result_ignored`, `test_invalid_root_rejected`, `test_invalid_total_rejected`, `test_invalid_remaining_rejected`, `test_nonfinite_credit_rejected`, `test_invalid_timestamp_rejected`, `test_reference_mismatch_rejected`
- `test_phone_mismatch_rejected`, `test_cache_write_failure`, `test_authorized_auto_refresh`, `test_authorized_explicit_refresh`, `test_demo_refresh_ignored`, `test_paused_refresh_ignored`, `test_running_worker_prevents_refresh`, `test_blocked_refresh_ignored`
- `test_clean_unconfigured_refresh`, `test_external_selection_blocks_refresh`, `test_unavailable_credentials_block_refresh`, `test_complete_cleanup`, `test_keep_preferences`, `test_invalid_configuration_cleanup`, `test_initial_write_failure`, `test_startup_removal_failure`
- `test_credential_removal_failure`, `test_credential_verification_failure`, `test_profile_removal_failure`, `test_remaining_artifacts_prevent_completion`, `test_final_preference_write_failure`, `test_busy_instance`, `test_unsupported_platform`, `test_barrier_survives_reload`
- `test_barrier_prevents_preferences_and_refresh`, `test_barrier_rejects_late_result`, `test_reset_clears_persistent_barrier`, `test_reauthentication_restores_refresh`

### `test_widget_gui.py`

Direct imports: `import sys`; `import unittest`; `from datetime import datetime, timedelta, timezone`; `from pathlib import Path`; `from tempfile import TemporaryDirectory`; `from unittest.mock import patch`; `import app`; `import translations`.

Explicit bindings: `QDesktopServices.openUrl`, `QDialog.exec`, `app.ErrorKind`, `app.FetchThread`, `app.QApplication`, `app.QMenu`, `app.QMessageBox`, `app.QMessageBox.exec`, `app.QTimer`, `app.QTimer.singleShot`, `app.Qt`, `app.Widget`, `app.__file__`, `app.credential_state`, `app.diagnostic`, `app.display_percent`, `app.get_credentials`, `app.initial_language`, `app.message_box`, `app.number`, `app.safe_tooltip`, `app.set_startup`, `app.show_warning`, `app.startup_enabled`, `app.startup_supported`, `app.sys`, `app.sys.platform`, `app.tr`, `app.write_json`, `translations._language`, `translations.session_block_message`, `w._closing`, `w.edit_credentials`, `w.first_run_guide`, `w.open_help`, `w.persist_preferences`.

Declared test functions/methods (49):

- `test_valid_cached_data`, `test_invalid_cache`, `test_partial_cache_preserves_valid_values`, `test_cache_reference_mismatch`, `test_cache_phone_mismatch`, `test_unconfigured_widget`, `test_protection_footer_cs_all_scales`, `test_protection_footer_en_all_scales`
- `test_paused_widget`, `test_persistent_barrier_hides_cache`, `test_runtime_barrier_clears_display`, `test_localized_block_details`, `test_localized_warning`, `test_demo_isolation`, `test_progress_geometry`, `test_zero_and_full_allowance`
- `test_maximum_finite_allowance`, `test_average_tooltip_cleared`, `test_block_tooltip_cleared_after_reset`, `test_dynamic_total_allowance`, `test_fractional_allowance`, `test_allowance_elision`, `test_allowance_full_tooltips`, `test_allowance_tooltips_cleared_on_normal_data`
- `test_allowance_tooltips_cleared_on_block`, `test_allowance_scale_rebuild`, `test_allowance_localization`, `test_dep01_widget_labels_plain_text`, `test_dep01_message_box_plain_text`, `test_dep01_tooltip_literal_content`, `test_dep01_tooltip_line_breaks`, `test_dep01_tooltip_empty`
- `test_startup_shared_label`, `test_startup_checked_state`, `test_startup_query_error`, `test_startup_unsupported_hidden`, `test_startup_demo_hidden`, `test_startup_toggle_enable`, `test_startup_toggle_disable`, `test_startup_toggle_error`
- `test_startup_toggle_demo_isolation`, `test_startup_action_signal`, `test_help_localized_local_url`, `test_help_open_failure`, `test_help_missing_file`, `test_help_shutdown_guard`, `test_setup_guide_dialog_contract`, `test_setup_guide_demo_and_shutdown_guards`
- `test_help_setup_menu_contract`

### `test_widget_values.py`

Direct imports: `import sys`; `import unittest`; `from datetime import datetime, timedelta, timezone`; `from types import SimpleNamespace`; `from unittest.mock import Mock, patch`; `import app`; `import translations`; `from data_validation import SESSION_BLOCK_REASONS`.

Explicit bindings: `app.Widget`, `app.datetime`, `translations._language`, `translations.session_block_message`, `translations.set_language`.

Declared test functions/methods (28):

- `test_daily_average`, `test_zero_usage`, `test_expired_period`, `test_invalid_expiry`, `test_missing_values`, `test_average_overflow`, `test_fresh_data`, `test_freshness_boundary`
- `test_stale_data`, `test_unknown_age`, `test_future_timestamp`, `test_expired_data_short_circuit`, `test_all_reasons_in_czech`, `test_all_reasons_in_english`, `test_unknown_reason_fallback`, `test_language_switch_is_reversible`
- `test_aware_timestamp`, `test_offset_timestamp`, `test_naive_local_timestamp`, `test_future_timestamp`, `test_invalid_timestamp`, `test_missing_timestamp`, `test_expired_iso_period`, `test_active_iso_period`
- `test_legacy_expired_date`, `test_legacy_current_date`, `test_legacy_future_date`, `test_unknown_expiry`

### `test_worker_lifecycle.py`

Direct imports: `import unittest`; `from types import SimpleNamespace`; `from unittest.mock import Mock, patch`; `import app`.

Explicit bindings: `QTimer.singleShot`, `app.CACHE`, `app.CONFIG`, `app.FetchThread`, `app.QApplication`, `app.TransientFailureKind`, `app.Widget`, `app.diagnostic`, `app.read_json_object`, `app.safe_tooltip`, `app.write_json`.

Declared test functions/methods (48):

- `test_generation_allocation`, `test_generation_invalidation`, `test_current_result_accepted`, `test_current_error_accepted`, `test_invalidated_result_rejected`, `test_invalidated_error_rejected`, `test_foreign_worker_rejected`, `test_missing_sender_rejected`
- `test_duplicate_terminal_signal_rejected`, `test_session_revalidation_rejects_result`, `test_session_revalidation_rejects_error`, `test_closing_rejects_callbacks`, `test_completion_releases_worker`, `test_foreign_completion_ignored`, `test_pending_refresh_starts_after_release`, `test_paused_completion_does_not_restart`
- `test_pause_invalidates_running_worker`, `test_resume_defers_until_worker_release`, `test_resume_without_worker_refreshes`, `test_finished_owned_worker_prevents_refresh`, `test_closing_prevents_refresh`, `test_owned_worker_prevents_session_reset`, `test_close_without_worker`, `test_close_retains_running_worker`
- `test_shutdown_completion_quits_after_release`, `test_shutdown_during_resume_prevents_timer_restart`, `test_real_pause_resume`, `test_real_shutdown`, `test_real_typed_backoff_saturates`, `test_real_untyped_error_preserves_backoff`, `test_real_valid_result_resets_backoff`, `test_real_cache_failure_preserves_backoff`
- `test_real_pause_rejects_stale_typed_error`, `test_real_session_block_resets_backoff`, `test_real_session_reset_clears_backoff`, `test_real_account_selection_resets_backoff`, `test_typed_failures_increase_and_saturate_backoff`, `test_untyped_error_preserves_backoff`, `test_duplicate_terminal_error_is_ignored`, `test_stale_worker_error_is_ignored`
- `test_foreign_worker_error_is_ignored`, `test_rejected_session_preserves_backoff`, `test_inactive_widget_cannot_restart_timer`, `test_valid_current_result_resets_backoff`, `test_invalid_result_preserves_backoff`, `test_cache_write_failure_preserves_backoff`, `test_pause_resume_preserves_backoff`, `test_interval_change_recalculates_backoff`

### `test_release_gates.py`

Permanent regression coverage for release safeguards.

Direct imports: `import hashlib`; `import json`; `from pathlib import Path`; `import tempfile`; `import unittest`; `from unittest.mock import patch`; `import collect_licenses`; `import release_gates`; `import shutil`; `import verify_runtime`.

Explicit bindings: `collect_licenses.DIST`, `collect_licenses.verify_optional_tomli_absent`, `release_gates.inventory`, `release_gates.same_file`, `release_gates.verify_privacy`; `verify_runtime.verify_help_payload`; `Path.is_symlink`.

Declared test functions/methods (16):

- `test_inventory_hash`, `test_inventory_empty_rejected`, `test_inventory_detects_change`, `test_notice_mismatch_rejected`, `test_missing_notice_rejected`, `test_unapproved_privacy_finding_rejected`, `test_private_artifact_rejected`, `test_clean_privacy_passes`
- `test_tomli_native_payload_rejected`, `test_tomli_flat_payload_rejected`

- `test_help_payload_valid`, `test_help_payload_missing_distribution`, `test_help_payload_missing_source`, `test_help_payload_modified`, `test_help_payload_wrong_location`, `test_help_payload_link_rejected`

Help distribution contract: both localized HTML files must exist at their exact `_internal/help` paths and match their source SHA-256 digests. Missing, modified, misplaced or linked files are rejected. Linked path components and junctions are rejected by the validator. Negative fixtures cover both languages. Link detection is simulated in the unit test to avoid requiring Windows elevation; actual filesystem-link behavior is not established by that fixture. The existing pre-installer runtime gate executes this validator before installer creation.


### `test_auth_protection.py`

Regression tests for remote authentication protection.

All browser observations and elapsed time are simulated.
No real browser, network connection or credentials are required.

Direct imports: `import unittest`; `from error_types import ErrorKind, OperationError`; `from o2_auth import detect_auth_protection, require_no_auth_protection, wait_for_manual_verification`; `from request_budget import RequestBudget, RequestCancelled, RequestDeadlineExceeded`.

Explicit bindings: `app.CACHE`, `app.FetchThread`, `app.Widget`, `app.read_json_object`, `app.write_json`, `w.refresh`, `w.sender`.

Declared test functions/methods (86):

- `test_normal_login_page`, `test_normal_dashboard`, `test_visible_captcha`, `test_visible_rejection_heading`, `test_visible_rejection_detail`, `test_rejection_takes_precedence`, `test_hidden_markers_ignored`, `test_second_visible_match_detected`
- `test_locator_inspection_is_bounded`, `test_untrusted_origins_not_inspected`, `test_closed_page_not_inspected`, `test_navigation_invalidates_observation`, `test_locator_failure_does_not_invent_protection`, `test_cancellation_during_inspection_propagates`, `test_deadline_during_inspection_propagates`, `test_guard_allows_normal_page`
- `test_guard_raises_typed_captcha`, `test_guard_raises_typed_rejection`, `test_dashboard_redirect_completes_wait`, `test_login_without_challenge_does_not_complete`, `test_dashboard_with_challenge_does_not_complete`, `test_rejection_terminates_wait`, `test_rejection_during_wait`, `test_untrusted_origin_terminates_wait`
- `test_closed_window_terminates_wait`, `test_window_closed_during_wait`, `test_cancellation_during_wait_propagates`, `test_manual_timeout_is_not_transient_error`, `test_shared_budget_identity`, `test_existing_callbacks_observe_manual_deadline`, `test_ordinary_remaining_time_restored`, `test_manual_window_cannot_be_repeated`
- `test_nested_manual_window_rejected`, `test_manual_deadline_and_restoration`, `test_expired_ordinary_budget_cannot_be_extended`, `test_cancellation_preserved`, `test_unrelated_failure_restores_ordinary_budget`, `test_context_exit_enforces_manual_deadline`, `test_initial_captcha_prevents_interaction`, `test_initial_rejection_prevents_interaction`
- `test_captcha_before_tab_click_prevents_interaction`, `test_rejection_before_tab_click_prevents_interaction`, `test_headless_captcha_is_terminal`, `test_headless_rejection_is_terminal`, `test_visible_rejection_does_not_start_verification`, `test_visible_verification_uses_shared_budget_once`, `test_visible_verification_timeout_is_terminal`, `test_visible_verification_cancellation_propagates`
- `test_normal_api_response_preserved`, `test_captcha_before_api`, `test_rejection_before_api`, `test_captcha_after_api_prevents_retry`, `test_rejection_after_api_prevents_retry`, `test_optional_api_preserves_captcha`, `test_optional_api_preserves_rejection`, `test_optional_api_timeout_is_bounded`
- `test_untrusted_api_origin_not_evaluated`, `test_login_page_not_used_for_api`, `test_api_cancellation_propagates`, `test_api_deadline_propagates`, `test_normal_result_is_returned`, `test_captcha_before_enrichment`, `test_rejection_before_enrichment`, `test_captcha_after_enrichment`
- `test_rejection_after_enrichment`, `test_unconfirmed_result_origin_rejected`, `test_redirect_during_enrichment_rejects_result`, `test_typed_enrichment_error_is_preserved`, `test_worker_preserves_captcha`, `test_worker_preserves_request_rejection`, `test_worker_preserves_login_rejection`, `test_captcha_stops_automatic_refresh`
- `test_request_rejection_stops_automatic_refresh`, `test_login_rejection_stops_automatic_refresh`, `test_automatic_refresh_cannot_bypass_hold`, `test_pause_resume_does_not_release_hold`, `test_pending_refresh_discarded_on_protection`, `test_explicit_recovery_does_not_overlap_worker`, `test_failed_explicit_recovery_preserves_hold`, `test_new_protection_updates_existing_hold`
- `test_visible_recovery_restores_browser_preference`, `test_invalid_result_does_not_release_hold`, `test_account_mismatch_does_not_release_hold`, `test_cache_failure_does_not_release_hold`, `test_valid_result_releases_hold_and_restarts_timer`, `test_stale_worker_error_cannot_activate_hold`

### `test_credentials_lifecycle.py`

Regression coverage for exclusive credential editing.

Direct imports: `import unittest`; `from types import SimpleNamespace`; `from unittest.mock import Mock, patch`; `import app`.

Explicit bindings: `app.FetchThread`, `app.QApplication`, `app.QDialog`, `app.QDialogButtonBox`, `app.QLineEdit`, `app.Widget`, `app.diagnostic`.

Declared test functions/methods (38):

- `test_idle_cancel`, `test_idle_save`, `test_active_request_interrupts_worker`, `test_duplicate_requests`, `test_worker_released_before_dialog`, `test_finished_but_still_owned_worker`, `test_duplicate_finished_signal`, `test_foreign_finished_signal`
- `test_shutdown_prevents_dialog`, `test_session_block_prevents_dialog`, `test_cancel_preserves_deferred_refresh`, `test_save_replaces_deferred_refresh`, `test_cancel_preserves_auth_hold`, `test_cancel_preserves_pause`, `test_modal_reentry_is_ignored`, `test_pending_refresh_guard`
- `test_active_refresh_guard`, `test_refresh_guard_released_after_cancel`, `test_exception_releases_modal_guard`, `test_demo_prevents_credential_edit`, `test_explicit_save_during_auth_hold`, `test_idle_cancel`, `test_idle_save`, `test_real_worker_release_before_dialog`
- `test_duplicate_requests_open_one_dialog`, `test_modal_timer_refresh_guard`, `test_active_worker_save`, `test_auth_hold_cancel`, `test_generation_change_prevents_save`, `test_deferred_refresh_after_cancel`, `test_shutdown_during_dialog_prevents_save`, `test_empty_fields`
- `test_missing_email`, `test_missing_password`, `test_whitespace_email`, `test_corrected_input_saved`, `test_generation_change_rejects_save`, `test_shutdown_rejects_save`

### `test_instance_migration_linux.py`

Regression tests for native Linux legacy profile migration.

Direct imports: `import os`; `import stat`; `import sys`; `import tempfile`; `import unittest`; `from contextlib import ExitStack`; `from pathlib import Path`; `from types import SimpleNamespace`; `from unittest.mock import patch`.

Explicit bindings: `self.backend.grp.getgrgid`, `self.backend.os.fchmod`, `self.backend.os.fstat`, `self.backend.pwd.getpwall`, `self.backend.pwd.getpwuid`.

Skip conditions: `self.skipTest('Unprivileged Linux user required')`; `unittest.skipUnless(sys.platform == 'linux', 'Native Linux profile migration')`.

Declared test functions/methods (24):

- `test_01_migrate_0775`, `test_02_migrate_0770`, `test_03_preserve_0700`, `test_04_preserve_0755`, `test_05_reject_0777`, `test_06_reject_0702`, `test_07_reject_0730`, `test_08_reject_special_mode`
- `test_09_reject_shared_group_members`, `test_10_reject_shared_primary_group`, `test_11_reject_group_name_mismatch`, `test_12_reject_foreign_owner`, `test_13_reject_runtime_migration`, `test_14_reject_profile_symlink`, `test_15_reject_symlink_ancestor_before_creation`, `test_16_fchmod_failure`
- `test_17_fchmod_no_effect`, `test_18_directory_identity_mismatch`, `test_19_busy_legacy_lock`, `test_20_busy_runtime_prevents_migration`, `test_21_migration_is_idempotent`, `test_22_descriptor_balance`, `test_23_new_profile_creation`, `test_24_demo_isolation`

### `test_source_inventory.py`

Regression tests for the static source inventory generator.

Repository mutations are confined to disposable Git fixtures.
Production application modules are never imported or executed.

Direct imports: `import hashlib`; `import json`; `import os`; `import subprocess`; `import tempfile`; `import unittest`; `from pathlib import Path`; `import generate_source_inventory as inventory`.

Explicit bindings: `inventory.analyze_python`, `inventory.canonical_json`, `inventory.collect_inventory`, `inventory.collect_maps`, `inventory.localization_map`, `inventory.markdown_cell`, `inventory.output_location`, `inventory.prepare_artifacts`, `inventory.public_module`, `inventory.publish_inventory`, `inventory.repository_files`, `inventory.source_identity`, `inventory.translation_entries`, `inventory.verify_inventory`.

Skip conditions: `self.skipTest('Symbolic links unavailable')`.

Declared test functions/methods (31):

- `test_tracked_file_discovery`, `test_untracked_file_discovery`, `test_ignored_file_exclusion`, `test_missing_tracked_file`, `test_file_checksum`, `test_lexical_symbol_names`, `test_source_is_not_executed`, `test_sensitive_literal_omission`
- `test_translation_unicode_decoding`, `test_translation_source_restriction`, `test_dynamic_translation_exclusion`, `test_localization_reference`, `test_test_candidate_map`, `test_third_party_separation`, `test_source_identity_changes_with_content`, `test_source_identity_changes_with_new_file`
- `test_source_identity_changes_with_git_state`, `test_deterministic_artifacts`, `test_json_round_trip`, `test_artifact_manifest`, `test_markdown_table_escaping`, `test_publish_and_verify`, `test_existing_snapshot_preserved`, `test_output_inside_source_rejected`
- `test_output_ancestor_rejected`, `test_modified_artifact_rejected`, `test_missing_artifact_rejected`, `test_extra_artifact_rejected`, `test_stale_snapshot_rejected`, `test_symlink_source_rejected`, `test_symlink_artifact_rejected`

### `test_startup_failure_linux.py`

Regression tests for sanitized Linux startup failure reporting.

Direct imports: `import io`; `import os`; `import sys`; `import unittest`; `from contextlib import ExitStack, redirect_stderr, redirect_stdout`; `from types import SimpleNamespace`; `from unittest.mock import Mock, patch`; `import app`.

Explicit bindings: `app.APP_NAME`, `app.QApplication`, `app.QMessageBox`, `app.QMessageBox.warning`, `app.Widget`, `app.acquire_single_instance`, `app.os`, `app.os.geteuid`, `app.os.getuid`, `app.run_gui`, `app.sys`, `app.sys.platform`, `sys.stderr.write`.

Skip conditions: `unittest.skipUnless(sys.platform == 'linux', 'Native Linux startup failure handling')`.

Declared test functions/methods (20):

- `test_01_permission_error`, `test_02_os_error`, `test_03_runtime_error`, `test_04_account_lookup_error`, `test_05_headless_failure`, `test_06_wayland_session`, `test_07_root_rejected`, `test_08_effective_uid_mismatch`
- `test_09_existing_application`, `test_10_application_creation_failure`, `test_11_warning_failure`, `test_12_stderr_failure`, `test_13_existing_instance`, `test_14_busy_handoff`, `test_15_windows_behavior_unchanged`, `test_16_unrelated_exception_propagates`
- `test_17_successful_startup`, `test_18_gui_failure_releases_instance`, `test_19_demo_failure`, `test_20_console_preference_does_not_hide_failure`

### `test_startup_linux.py`

Regression tests for native Linux per-user autostart.

Direct imports: `import os`; `import sys`; `import tempfile`; `import unittest`; `from pathlib import Path`; `from unittest.mock import patch`; `import startup_linux as backend`.

Explicit bindings: `backend.ENTRY_NAME`, `backend.OWNER_MARKER`, `backend.Path`, `backend.Path.exists`, `backend.__file__`, `backend._check_system_collisions`, `backend._config_home`, `backend._entry_content`, `backend._entry_path`, `backend._exec_argument`, `backend._launch_arguments`, `backend._open_autostart_directory`, `backend._open_directory`, `backend._read_entry`, `backend._validate_directory`, `backend._validate_entry`, `backend._validate_managed_content`, `backend.linux_startup_enabled`, `backend.os`, `backend.os.getuid`, `backend.os.link`, `backend.os.lstat`, `backend.os.open`, `backend.set_linux_startup`, `backend.sys`, `backend.sys.platform`, `sys.executable`, `sys.frozen`.

Skip conditions: `unittest.skipUnless(sys.platform == 'linux', 'Native Linux collision policy')`; `unittest.skipUnless(sys.platform == 'linux', 'Native Linux filesystem operations')`; `unittest.skipUnless(sys.platform == 'linux', 'Native Linux managed entry policy')`; `unittest.skipUnless(sys.platform == 'linux', 'Native Linux managed file lifecycle')`.

Declared test functions/methods (112):

- `test_spaces`, `test_percent`, `test_unicode`, `test_reserved_characters`, `test_backslash`, `test_control_characters`, `test_empty_argument`, `test_unsupported_platform`
- `test_flatpak_guard`, `test_missing_entry`, `test_enable`, `test_disable`, `test_disable_missing`, `test_enable_idempotent`, `test_entry_permissions`, `test_entry_content`
- `test_interpreter_identity`, `test_frozen_launch`, `test_missing_executable`, `test_relative_executable`, `test_relative_xdg_fallback`, `test_empty_xdg_fallback`, `test_foreign_entry_preserved`, `test_modified_managed_entry`
- `test_modified_active_entry_status`, `test_modified_exec_entry_status`, `test_modified_entry_explicit_recovery`, `test_modified_managed_removal`, `test_entry_symlink`, `test_dangling_entry_symlink`, `test_directory_collision`, `test_fifo_collision`
- `test_unexpected_owner`, `test_unexpected_entry_owner`, `test_size_limit`, `test_group_writable_entry`, `test_world_writable_entry`, `test_hard_linked_entry`, `test_group_writable_config`, `test_group_writable_autostart`
- `test_world_writable_config`, `test_world_writable_autostart`, `test_config_symlink`, `test_autostart_symlink`, `test_config_file_collision`, `test_parent_traversal`, `test_untrusted_ancestor`, `test_system_collision`
- `test_system_collision_preserves_user_entry`, `test_dangling_system_symlink`, `test_multiple_system_directories`, `test_relative_system_directory_ignored`, `test_publish_failure_cleanup`, `test_publish_collision`, `test_replacement_before_removal`, `test_identical_content_replacement_before_removal`
- `test_directory_descriptor_pinning`, `test_descriptor_cleanup_success`, `test_descriptor_cleanup_failure`, `test_descriptor_cleanup_missing_directory`, `test_missing_entry`, `test_permission_error`, `test_io_error`, `test_not_directory`
- `test_symlink_loop`, `test_existing_entry`, `test_multiple_system_directories`, `test_lookup_failure_blocks_all_operations`, `test_canonical`, `test_modified_hidden`, `test_modified_exec`, `test_crlf`
- `test_comments`, `test_missing_marker`, `test_duplicate_marker`, `test_false_marker`, `test_marker_in_comment`, `test_marker_outside_main_group`, `test_marker_before_group`, `test_marker_only`
- `test_duplicate_main_group`, `test_missing_main_group`, `test_wrong_type`, `test_duplicate_type`, `test_missing_type`, `test_wrong_name`, `test_duplicate_name`, `test_missing_name`
- `test_invalid_utf8`, `test_nul_character`, `test_malformed_line`, `test_whitespace_key`, `test_canonical_lifecycle`, `test_modified_hidden_recovery`, `test_modified_exec_recovery`, `test_crlf_recovery`
- `test_comment_recovery`, `test_missing_marker_preserved`, `test_duplicate_marker_preserved`, `test_false_marker_preserved`, `test_commented_marker_preserved`, `test_misplaced_marker_preserved`, `test_marker_only_preserved`, `test_duplicate_group_preserved`
- `test_foreign_name_preserved`, `test_duplicate_name_preserved`, `test_foreign_type_preserved`, `test_duplicate_type_preserved`, `test_invalid_utf8_preserved`, `test_nul_character_preserved`, `test_malformed_line_preserved`, `test_whitespace_key_preserved`

### `test_tray.py`

Isolated tests for the production notification-area integration.

Direct imports: `import ast`; `import sys`; `from pathlib import Path`; `from types import SimpleNamespace`; `import unittest`; `from unittest.mock import Mock, call`.

Declared test functions/methods (59):

- `test_initialization_without_system_tray`, `test_initialization_with_invalid_icon`, `test_successful_initialization`, `test_windows_tracker_active_minimizes_widget`, `test_windows_tracker_inactive_raises_widget`, `test_windows_tracker_failure_uses_qt_fallback`, `test_primary_click_restores_widget`, `test_other_activation_reasons_do_not_restore`
- `test_repeated_click_toggles_temporary_visibility`, `test_restore_ignored_during_shutdown`, `test_hide_preserves_background_activity`, `test_hide_ignored_during_shutdown`, `test_hide_ignored_while_modal_dialog_is_open`, `test_hide_ignored_without_tray`, `test_hide_ignored_with_invisible_tray`, `test_hide_ignored_when_system_tray_unavailable`
- `test_hidden_widget_recovers_after_tray_loss`, `test_tooltip_contains_remaining_data`, `test_zero_remaining_data_is_displayed`, `test_unknown_remaining_data_is_not_displayed`, `test_missing_values_are_not_displayed`, `test_blocked_session_does_not_expose_cached_values`, `test_unconfigured_session_does_not_expose_cached_values`, `test_stale_data_warning`
- `test_error_marks_remaining_data_as_stale`, `test_demo_values_do_not_show_stale_warning`, `test_unchanged_tooltip_is_not_rewritten`, `test_tooltip_not_updated_during_shutdown`, `test_update_without_tray_is_safe`, `test_translation_reuses_existing_tray`, `test_translation_without_tray_is_safe`, `test_idle_shutdown_removes_tray_and_quits`
- `test_active_worker_shutdown_defers_application_exit`, `test_shutdown_without_tray_is_safe`, `test_primary_click_preserves_persistent_hide`, `test_inactive_visible_widget_is_raised`, `test_primary_click_ignored_during_modal_dialog`, `test_explicit_hide_persists_preference`, `test_explicit_show_clears_preference`, `test_failed_hide_does_not_persist_preference`
- `test_saved_hide_restored_without_persistence`, `test_saved_hide_does_not_hide_unconfigured_widget`, `test_saved_hide_does_not_hide_blocked_widget`, `test_saved_hide_without_tray_preserves_recovery`, `test_temporary_minimization_recovers_after_tray_loss`, `test_temporary_minimization_preserves_background_activity`, `test_temporary_minimization_requires_available_tray`, `test_protection_hold_marks_tray_data_as_stale`
- `test_blocked_session_hides_protection_and_account_values`, `test_x11_active_state_overrides_qt_inactive_state`, `test_x11_inactive_state_overrides_qt_active_state`, `test_x11_hidden_restore_maps_before_activation`, `test_x11_activity_failure_uses_qt_state`, `test_x11_activation_failure_uses_qt_restore`, `test_wayland_retains_original_qt_path`, `test_automatic_restore_retains_original_qt_path`
- `test_x11_modal_guard_precedes_native_interaction`, `test_x11_shutdown_guard_precedes_native_interaction`, `test_x11_persistent_hide_precedes_native_interaction`

### `test_tray_linux.py`

Isolated regression tests for the optional X11 tray backend.

Native calls are mocked so these tests can run without an X server
and without loading Linux libraries on Windows.

Direct imports: `import ctypes as C`; `import unittest`; `from contextlib import contextmanager`; `from unittest.mock import Mock, patch, call`; `import tray_linux as tray`.

Explicit bindings: `backend.activate`, `backend.active_window`, `tray.AtomReply`, `tray.ClientMessage`, `tray.Cookie`, `tray.NativeError`, `tray.PropertyReply`, `tray.Screen`, `tray.ScreenIterator`, `tray.XcbBackend`, `tray._backend`, `tray.activate`, `tray.is_active`, `tray.sys`, `tray.sys.platform`.

Declared test functions/methods (29):

- `test_unsupported_platforms`, `test_non_linux_platform`, `test_invalid_window_identifiers`, `test_active_window_matches`, `test_active_window_differs`, `test_no_active_window`, `test_activation_success`, `test_library_failure_falls_back`
- `test_native_operation_failure_falls_back`, `test_native_abi_layout`, `test_connection_lifecycle`, `test_connection_failure_releases_connection`, `test_missing_connection`, `test_missing_setup_releases_connection`, `test_invalid_screen_releases_connection`, `test_body_exception_releases_connection`
- `test_checked_request_success`, `test_protocol_error_is_released`, `test_lost_connection_is_rejected`, `test_existing_atom_reply_is_released`, `test_missing_atom_is_rejected`, `test_active_window_property`, `test_invalid_property_metadata`, `test_invalid_property_length`
- `test_missing_property_data`, `test_activation_sequence_and_payload`, `test_all_checked_requests_consumed_after_error`, `test_flush_failure_releases_connection`, `test_invalid_native_activation_identifier`

### `test_tray_windows.py`

Portable regression tests for Windows foreground tracking.

Direct imports: `import unittest`; `from unittest.mock import Mock, patch`; `import tray_windows as tray`.

Explicit bindings: `backend.assert_not_called`, `tray.EVENT_SYSTEM_FOREGROUND`, `tray.ForegroundTracker`, `tray.WindowsBackend`, `tray._retained_hooks`, `tray.create_tracker`, `tray.sys`, `tray.sys.platform`, `tray.threading`, `tray.threading.get_ident`.

Declared test functions/methods (22):

- `test_initial_active_widget`, `test_shell_preserves_active_widget`, `test_other_application_clears_state`, `test_shell_does_not_restore_stale_activity`, `test_widget_reactivation`, `test_unknown_window_clears_state`, `test_reset_clears_shell_activity`, `test_current_foreground_is_rechecked`
- `test_callback_failure_disables_tracking`, `test_foreground_failure_disables_tracking`, `test_repeated_cleanup`, `test_failed_cleanup_retains_callback`, `test_wrong_thread_activity_unavailable`, `test_valid_widget`, `test_null_window`, `test_invalid_window`
- `test_verified_shell_owner`, `test_unrelated_window`, `test_spoofed_window_class`, `test_missing_shell_owner`, `test_missing_process_identity`, `test_non_windows_does_not_load_native_api`

### `test_uninstall_cli_linux.py`

Regression tests for native uninstall CLI dispatch and language.

Direct imports: `import contextlib`; `import io`; `import os`; `import sys`; `import tempfile`; `import unittest`; `from pathlib import Path`; `from unittest.mock import patch`; `import app`; `import uninstall_linux`.

Explicit bindings: `app.await_previous_instance`, `app.clear_credentials`, `app.main`, `app.os`, `app.os.geteuid`, `app.os.getuid`, `app.run_gui`, `app.set_startup`, `app.sys`, `app.sys.platform`, `app.uninstall_cleanup`, `sys.argv`, `sys.excepthook`, `uninstall_linux.run_uninstall`, `uninstall_linux.subprocess.Popen`.

Skip conditions: `self.skipTest('Unprivileged Linux session required')`; `unittest.skipUnless(sys.platform == 'linux', 'Native Linux CLI')`.

Declared test functions/methods (34):

- `test_czech`, `test_english`, `test_missing_settings`, `test_missing_language`, `test_unknown_language`, `test_invalid_language_type`, `test_invalid_json`, `test_duplicate_language`
- `test_invalid_settings_object`, `test_invalid_utf8`, `test_english_with_reset_barrier`, `test_conflict_demo`, `test_conflict_visible_browser`, `test_conflict_install_startup`, `test_conflict_remove_startup`, `test_conflict_cleanup`
- `test_conflict_keep_preferences`, `test_conflict_handoff`, `test_root_rejected`, `test_effective_uid_mismatch`, `test_windows_rejects_uninstall`, `test_darwin_rejects_uninstall`, `test_linux_help`, `test_windows_help`
- `test_existing_cleanup`, `test_existing_keep_preferences`, `test_existing_windows_cleanup`, `test_frontend_exit_code`, `test_normal_gui`, `test_existing_startup_install`, `test_existing_startup_remove`, `test_linux_abbreviations`
- `test_windows_abbreviations`, `test_darwin_abbreviations`

### `test_uninstall_frontend_linux.py`

Regression tests for the native Linux uninstall frontend.

Direct imports: `import os`; `import subprocess`; `import sys`; `import unittest`; `from unittest.mock import Mock, patch`; `from PySide6.QtCore import QTimer`; `from PySide6.QtWidgets import QApplication, QMessageBox`; `import uninstall_linux as module`.

Explicit bindings: `module.MESSAGES`, `module.choose_preferences`, `module.environment_supported`, `module.launch_removal`, `module.os`, `module.os.geteuid`, `module.os.getuid`, `module.removal_command`, `module.run_uninstall`, `module.show_uninstall_warning`, `module.subprocess`, `module.subprocess.Popen`, `module.sys`, `module.sys.platform`.

Skip conditions: `self.skipTest('Unprivileged Linux session required')`; `unittest.skipUnless(sys.platform == 'linux', 'Native Linux frontend')`.

Declared test functions/methods (26):

- `test_cancel`, `test_keep_preferences`, `test_remove_everything`, `test_operation_order`, `test_unavailable_environment`, `test_busy_widget`, `test_cleanup_failure`, `test_terminal_failure_remove`
- `test_terminal_failure_purge`, `test_english_dialog`, `test_unknown_language`, `test_unsupported_platform`, `test_root_rejected`, `test_effective_uid_mismatch`, `test_remove_arguments`, `test_purge_arguments`
- `test_terminal_remove`, `test_terminal_purge`, `test_development_environment_rejected`, `test_localization_parity`, `test_czech_keep`, `test_czech_remove`, `test_czech_cancel`, `test_english_keep`
- `test_english_remove`, `test_english_cancel`

### `test_uninstall_icon_linux.py`

Regression tests for the native Linux uninstall dialog icon.

Direct imports: `import hashlib`; `import sys`; `import unittest`; `from pathlib import Path`; `from unittest.mock import patch`.

Explicit bindings: `frontend.choose_preferences`, `frontend.environment_supported`, `frontend.launch_removal`.

Skip conditions: `unittest.skipUnless(sys.platform == 'linux', 'Native Linux uninstall dialog')`.

Declared test functions/methods (4):

- `test_czech_warning_icons`, `test_english_warning_icons`, `test_czech_dialog_icon`, `test_english_dialog_icon`

### `test_uninstall_linux.py`

Regression tests for native Linux instance locking and cleanup.

Direct imports: `import json`; `import os`; `import stat`; `import subprocess`; `import sys`; `import unittest`; `from contextlib import ExitStack`; `from pathlib import Path`; `from tempfile import TemporaryDirectory`; `from unittest.mock import Mock, patch`.

Explicit bindings: `app.clear_credentials`, `app.credential_state`, `app.set_startup`, `app.set_windows_startup`, `os.geteuid`, `os.getuid`, `self.app.shutil.rmtree`, `self.app.write_json`.

Skip conditions: `self.skipTest('Native widget requires an unprivileged user')`; `unittest.skipUnless(sys.platform == 'linux', 'Native Linux instance locking requires Linux')`.

Declared test functions/methods (40):

- `test_complete_cleanup`, `test_keep_preferences`, `test_barrier_precedes_sensitive_operations`, `test_busy_instance`, `test_startup_failure`, `test_credential_deletion_diagnostic`, `test_credential_verification_diagnostic`, `test_credential_deletion_reporting_failure`
- `test_credential_verification_reporting_failure`, `test_credential_success_has_no_failure_diagnostic`, `test_unknown_credential_diagnostic_is_ignored`, `test_credential_diagnostic_flush_failure`, `test_credential_failure`, `test_credential_verification_failure`, `test_external_symlink_preserved`, `test_unavailable_runtime_directory`
- `test_lock_metadata`, `test_cross_process_exclusion`, `test_demo_independence`, `test_legacy_conflict_releases_runtime_lock`, `test_runtime_lock_survives_profile_removal`, `test_runtime_lock_symlink_rejected`, `test_legacy_lock_hardlink_rejected`, `test_unsafe_runtime_permissions`
- `test_descriptor_balance`, `test_initial_barrier_write_failure`, `test_profile_removal_failure`, `test_remaining_artifacts_prevent_completion`, `test_final_preference_write_failure`, `test_invalid_configuration_cleanup`, `test_root_execution_rejected`, `test_mismatched_effective_uid_rejected`
- `test_unsupported_startup_environment`, `test_unsafe_profile_permissions`, `test_runtime_directory_symlink`, `test_profile_directory_symlink`, `test_lock_fifo_rejected`, `test_lock_directory_rejected`, `test_unsafe_lock_permissions`, `test_cleanup_excludes_concurrent_process`

### `test_credit_balances.py`

Regression tests for prepaid credit association and parsing.

Direct imports: `import unittest`; `from copy import deepcopy`; `from o2_parser import resolve_credit_account, parse_credit_balances`.

Declared test functions/methods (24):

- `test_exact_association`, `test_missing_customers`, `test_missing_products`, `test_other_subscription`, `test_identical_snapshots`, `test_conflicting_association`, `test_missing_identity_component`, `test_wrong_customer_source`
- `test_unknown_customer`, `test_standard_and_bonus`, `test_zero_balances`, `test_negative_balances`, `test_decimal_balances`, `test_missing_standard`, `test_missing_bonus`, `test_invalid_amount_isolated`
- `test_invalid_expiry_isolated`, `test_wrong_currency`, `test_wrong_account`, `test_duplicate_account`, `test_duplicate_standard_balance`, `test_malformed_payload`, `test_no_account_identifiers_in_result`, `test_input_not_modified`

### `test_credit_enrichment.py`

Regression tests for optional prepaid credit enrichment.

Direct imports: `import ast`; `import unittest`; `from pathlib import Path`; `from urllib.parse import urlencode, urlparse, parse_qs`; `from o2_parser import resolve_credit_account, parse_credit_balances`; `from request_budget import RequestCancelled, RequestDeadlineExceeded`; `from test_credit_balances import IDENTITY, REF, STANDARD_EXPIRY, BONUS_EXPIRY, customers, products, balances`.

Declared test functions/methods (18):

- `test_observed_balances`, `test_identical_observed_snapshots`, `test_conflicting_observed_snapshots`, `test_partial_observed_balance`, `test_zero_and_negative_balances`, `test_missing_association`, `test_insufficient_budget`, `test_direct_request`
- `test_direct_request_policy`, `test_association_changed_during_request`, `test_wrong_subscription_response`, `test_optional_http_failure`, `test_optional_browser_failure`, `test_pre_request_cancellation`, `test_cancellation_during_request`, `test_deadline_during_request`
- `test_original_values_preserved`, `test_no_association_identifiers_in_result`

### `test_credit_integration.py`

Integrated worker tests for prepaid credit enrichment.

Direct imports: `import unittest`; `from unittest.mock import patch`; `from urllib.parse import urlparse, parse_qs`; `import test_request_worker as harness`; `from test_credit_balances import IDENTITY, REF, STANDARD_EXPIRY, BONUS_EXPIRY, customers, products, balances`.

Explicit bindings: `harness.IntegratedContext.__init__`, `harness.IntegratedProbe`.

Declared test functions/methods (27):

- `test_observed_credit_requires_no_extra_request`, `test_direct_credit_request`, `test_missing_association_prevents_request`, `test_conflicting_observed_balances`, `test_optional_http_failure_preserves_result`, `test_optional_401_preserves_successful_tile`, `test_optional_403_preserves_successful_tile`, `test_wrong_account_preserves_unclassified_result`
- `test_cancellation_prevents_publication`, `test_deadline_prevents_successful_publication`, `test_credit_only_direct_recovery`, `test_credit_only_observed_recovery`, `test_credit_only_zero_is_valid`, `test_credit_only_regular_candidate_has_priority`, `test_credit_only_missing_association`, `test_credit_only_invalid_identity`
- `test_credit_only_wrong_account`, `test_credit_only_empty_result_rejected`, `test_credit_only_main_authentication_failure`, `test_credit_only_cancellation`, `test_credit_only_deadline`, `test_credit_only_automatic_valid_identity`, `test_credit_only_automatic_tariff_mismatch`, `test_credit_only_explicit_reference_without_marker`
- `test_credit_only_explicit_reference_without_association`, `test_credit_only_ambiguous_candidates_rejected`, `test_credit_only_bonus_without_standard_balance`

### `test_credit_presentation.py`

Regression tests for credit validation and localized presentation.

Direct imports: `import unittest`; `from unittest.mock import patch`; `import translations`; `from data_validation import validate_account_data`; `from test_credit_balances import REF, STANDARD_EXPIRY, BONUS_EXPIRY`.

Explicit bindings: `translations._language`, `translations.display_credit_balances`.

Declared test functions/methods (21):

- `test_complete_record`, `test_zero_credit`, `test_negative_credit`, `test_decimal_credit`, `test_invalid_standard_amount`, `test_invalid_bonus_amount`, `test_invalid_standard_expiry`, `test_invalid_bonus_expiry`
- `test_unknown_remaining_allowance`, `test_inconsistent_allowance`, `test_bonus_only_record`, `test_legacy_credit_remains_unclassified`, `test_current_record_preserves_classification`, `test_validation_is_idempotent`, `test_czech_credit_formatting`, `test_english_credit_formatting`
- `test_unclassified_fallback`, `test_zero_unclassified_fallback`, `test_negative_unclassified_fallback`, `test_classified_credit_takes_precedence`, `test_partial_classification_takes_precedence`

### `test_native_installation.py`

Regression coverage for the native Linux installation layout.

Direct imports: `import ast`; `import os`; `import sys`; `import unittest`; `from pathlib import Path`; `from unittest.mock import patch`; `import app`; `import startup_linux as backend`.

Explicit bindings: `Path.is_file`, `Path.resolve`, `app.__file__`, `app.os`, `app.os.startfile`, `app.show_warning`, `app.subprocess`, `app.subprocess.Popen`, `backend.__file__`, `backend._entry_content`, `backend._exec_argument`, `backend._launch_arguments`, `backend.os`, `backend.os.access`, `sys.executable`, `sys.frozen`, `sys.platform`.

Declared test functions/methods (9):

- `test_installed_launcher`, `test_missing_launcher_fails_closed`, `test_nonexecutable_launcher_fails_closed`, `test_installed_desktop_entry`, `test_installed_mode_does_not_require_frozen`, `test_installed_linux_documentation`, `test_source_linux_documentation`, `test_windows_frozen_documentation`
- `test_installed_documentation_open_failure`

### `test_startup_cli.py`

Offline regression tests for platform-neutral startup CLI dispatch.

The real command-line entry point and platform dispatch are exercised.
Platform detection and startup backends are substituted so these tests
never modify the Windows registry or Linux autostart configuration.

Direct imports: `import io`; `import sys`; `import unittest`; `from contextlib import ExitStack, redirect_stdout, redirect_stderr`; `from pathlib import Path`; `from unittest.mock import patch`; `import app`; `import startup_linux`.

Explicit bindings: `Path.exists`, `app.main`, `app.set_windows_startup`, `app.sys`, `app.sys.platform`, `app.windows_startup_enabled`, `backend.assert_called_once_with`, `backend.side_effect`, `startup_linux.linux_startup_enabled`, `startup_linux.set_linux_startup`, `sys.argv`.

Declared test functions/methods (25):

- `test_windows_install`, `test_windows_remove`, `test_linux_install`, `test_linux_remove`, `test_flatpak_install_rejected`, `test_flatpak_remove_rejected`, `test_unsupported_install_rejected`, `test_unsupported_remove_rejected`
- `test_windows_install_oserror`, `test_windows_remove_oserror`, `test_windows_install_runtimeerror`, `test_windows_remove_runtimeerror`, `test_linux_install_oserror`, `test_linux_remove_oserror`, `test_linux_install_runtimeerror`, `test_linux_remove_runtimeerror`
- `test_windows_demo_install_rejected`, `test_windows_demo_remove_rejected`, `test_linux_demo_install_rejected`, `test_linux_demo_remove_rejected`, `test_flatpak_demo_install_rejected`, `test_flatpak_demo_remove_rejected`, `test_windows_combined_startup_order`, `test_linux_combined_startup_order`
- `test_platform_neutral_help`

### `test_startup_dispatch.py`

Offline regression tests for startup platform dispatch.

The production dispatch functions are exercised directly.
Native startup backends and platform detection are substituted.
No real startup registration or registry access is permitted.

Direct imports: `import unittest`; `from contextlib import ExitStack, contextmanager`; `from pathlib import Path`; `from unittest.mock import patch`; `import app`; `import startup_linux`.

Explicit bindings: `Path.exists`, `app.set_startup`, `app.set_windows_startup`, `app.startup_enabled`, `app.startup_supported`, `app.sys`, `app.sys.platform`, `app.windows_startup_enabled`, `backend.assert_called_once_with`, `backend.assert_not_called`, `startup_linux.linux_startup_enabled`, `startup_linux.set_linux_startup`.

Declared test functions/methods (20):

- `test_windows_supported`, `test_linux_supported`, `test_windows_query_enabled`, `test_windows_query_disabled`, `test_linux_query_enabled`, `test_linux_query_disabled`, `test_windows_enable`, `test_windows_disable`
- `test_linux_enable`, `test_linux_disable`, `test_windows_query_oserror`, `test_windows_query_runtimeerror`, `test_linux_query_oserror`, `test_linux_query_runtimeerror`, `test_windows_set_oserror`, `test_windows_set_runtimeerror`
- `test_linux_set_oserror`, `test_linux_set_runtimeerror`, `test_flatpak_unavailable`, `test_unsupported_platform_unavailable`

### `test_demo_isolation.py`

Runtime regression tests for CODE-05 demo isolation.

Direct imports: `import sys`; `from pathlib import Path`; `from contextlib import ExitStack, redirect_stderr`; `from io import StringIO`; `from unittest.mock import patch`; `import app`; `import o2_client`.

Explicit bindings: `app.CACHE`, `app.CONFIG`, `app.QApplication`, `app.QMenu`, `app.ROOT`, `app.Widget`, `app.__file__`, `app.fetch_account_data`, `app.main`, `app.read_json_object`, `app.run_gui`, `app.subprocess`, `app.subprocess.Popen`, `app.tr`, `sys.argv`.

Declared test functions/methods (3):

- `test_demo`, `test_cli`, `test_crash_isolation`

### `test_error_labels.py`

Dependency-free tests for UI error labels; run with: py test_error_labels.py

Direct imports: `import ast`; `import re`; `from error_types import ErrorKind, OperationError, error_kind`; `from request_budget import RequestDeadlineExceeded`; `from o2_client import TransientRequestError`; `from pathlib import Path`.

Standalone top-level assertions; execute as script.


### `test_localization.py`

Dependency-free checks for presentation formats and language switching.

Direct imports: `from datetime import datetime`; `from translations import set_language, display_number, display_date, display_credit, display_percent, tr`.

Standalone top-level assertions; execute as script.


### `test_security.py`

Direct imports: `from types import SimpleNamespace`; `from o2_auth import require_login_origin`.

Standalone top-level assertions; execute as script.


### `test_security_regressions.py`

Source-level guardrails for security, dependency and license policies.

Cover SEC-01, SEC-02, DEP-01, DEP-02 and license collection.
Distribution checks use synthetic inputs; packaged runtime acceptance
remains separately verified.

Direct imports: `import ast`; `from pathlib import Path`; `import hashlib`; `import subprocess`; `import sys`; `import tempfile`; `from types import SimpleNamespace`.

Standalone top-level assertions; execute as script.


## Completeness and limitations

All 37 gate entries are represented exactly once. Static inventory does not establish semantic completeness of every assertion or production call graph. Production-side verification, actual packaged assets and cross-platform regression remain pending. No test was executed to create this document.

## Distribution guard fixture dependency

The standalone `test_security_regressions.py` exercises
`verify_runtime.py` through two synthetic distribution trees:
the DEP-02 distribution guard scenarios and the unused Qt image
plugin guard scenarios.

Both fixtures must provide the required Czech and English help
assets under `_internal/help/`, matching the corresponding source
assets byte for byte. The isolated validator copy also requires
the matching source-side `help/` directory.

When the runtime validator gains a new mandatory payload
requirement, update every positive synthetic distribution fixture
and preserve all existing negative scenarios and diagnostics.

These checks do not replace verification of the actual packaged
distribution.
