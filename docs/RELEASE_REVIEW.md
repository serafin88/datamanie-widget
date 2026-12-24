# Proportionate release review — 2026-12-24

- Source privacy scan: 577 files inventoried before this report; six findings reviewed (scanner regex, keyring entry name, synthetic test inputs). No actual user secret identified by this scan. Vendor notice contacts excluded from pattern scanning. Binary and image review remains separate.
- Qt advisory: CVE-2026-124650 affects 6.12.1, local crafted color font denial of service, CVSS 4.0. Widget selects installed system fonts and does not explicitly load external font files. Retain version for this RC; update when a compatible fixed release is available. Source: https://www.qt.io/blog/security-advisory-cve-2026-124650-qt
- Prior reference pip-audit result: no known vulnerabilities; not a new scan or a native security clearance. Other native advisories not exhaustively checked.
- LGPL: upstream notices retained; corresponding source hosting still required. See NATIVE_PROVENANCE.md. No requirement for original CI logs as such. Source: https://www.qt.io/development/open-source-lgpl-obligations
- Windows acceptance and final distribution scan remain pending. No changes to application or installer code in this review.

Run `py audit_privacy.py .` before publishing source, and `py audit_privacy.py dist/DatamanieWidget` after building. Findings require review; this is a heuristic text scan, not proof of absence of secrets.
