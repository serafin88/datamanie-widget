# Testing

Run `py test_security.py` and `py test_error_labels.py`. CLEANUP passed 8 origin checks, 12 error category/sanitization checks and 7 additional diagnostic checks. These are focused checks, not a comprehensive security audit.

Windows regression: verify first run without credentials, login, live data, refresh, pause, offline recovery, independent phone filter, logout, session reset failure and recovery, normal/debug switching, autostart, themes, scale persistence and dynamic DPI. CLEANUP passed live data, menu and DPI 100 -> 150 -> 100%. See DPI_WORKAROUND.md for the TEST9 matrix. Documentation-only changes should preserve the Python AST after removing docstrings. A final Windows build and regression remain required. Windows 10 and Linux tests are pending.
