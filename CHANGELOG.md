# Changelog

## 1.1.0 — release candidate

- Bilingual widget and installer, shared runtime, localized confirmations and English diagnostics.
- MIT project license, reference dependency lock, automated notice collection and bilingual quick guides.
- Runtime logic unchanged from TEST9 except version label. Publication gates remain open.


## 1.0.18 — TEST8

- Localized pre-install cancellation and uninstall preference confirmations. Native Windows dialogs may still use the OS language. Windows compilation and interaction tests pending.

## 1.0.18 — TEST7

- Standardized new diagnostic messages in English; existing log entries are retained.
- Added combined release build and installer distribution checks.
- Retained TEST6 shared runtime and icon.

## 1.0.17 — development

- Added first-run guidance, optional Windows autostart and proportional widget scaling.
- Improved Czech dialogs and error labels; added session-reset failure diagnostics.
- Standardized developer batch scripts and test output in English.
- Fixed widget clipping after dynamic Windows display scaling changes.
- Expanded developer documentation.

Earlier development notes are preserved in [historical Czech documentation](docs/DEVELOPMENT_HISTORY.cs.md). Public release and licensing decisions remain pending.

### Consolidated RC (unreleased)
- Require system MSVC runtime; exclude standalone runtime DLLs.
- Add author, MIT license, repository and LGPL notice to About.
- Flatten installation layout and migrate the recognized legacy autostart entry.
- Include LGPL replacement instructions; Windows validation and exact source correspondence remain pending.
