# Consolidated RC validation

Local checks: 8 origin, 12 error category, 7 diagnostic sanitization, 21 localization assertions passed. Python syntax compilation passed. Windows installer compilation and execution not performed here.

Windows acceptance: clean install with runtime absent (reject and offer official link), runtime installed (accept), normal/debug demo and live refresh, upgrade from nested layout with autostart enabled and disabled, verify shortcuts and no stale binaries, verify retained preferences and credentials on upgrade, uninstall both preference choices, verify no credentials/session/cache remain. Repeat Windows 10 and 11. Verify replacement of compatible LGPL libraries. Do not publish until DEP-04 and other release gates are closed.

Qt upstream obligations: https://www.qt.io/development/open-source-lgpl-obligations and https://www.qt.io/faq/qt-open-source-licensing . Exact 6.12.1 build correspondence remains unverified. The source archives are not in this candidate. No claim of completed native vulnerability or privacy audit is made.
