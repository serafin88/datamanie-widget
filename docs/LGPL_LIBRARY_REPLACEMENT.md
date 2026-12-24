# LGPL library replacement (Windows x64)

Qt, PySide6 and Shiboken6 are used under LGPLv3 for applicable components. You may modify and replace these libraries and reverse engineer the combined work to debug those modifications. The project imposes no signature or hash check on replacement libraries at runtime.

1. Exit both widget executables. Back up the entire installation directory (not the account profile).
2. Build ABI-compatible Windows x64 Qt 6.12.1 shared libraries and matching PySide6/Shiboken6 bindings for the reference Python 3.15.3 environment. Use the upstream build instructions and corresponding source package. Do not mix incompatible Qt versions or plugin builds.
3. Replace matching DLLs, PYDs and plugins under `_internal/PySide6` and `_internal/shiboken6`, preserving their relative paths. Replace related dependencies together where required. Do not overwrite system runtime DLLs.
4. Start the widget in demo mode (`DatamanieWidget.exe --demo`) and test rendering; then test normal operation if desired. Restore the backup if loading fails. Reinstalling/updating may overwrite modified libraries.
5. Alternatively rebuild the MIT application from its source with the modified libraries using `build_windows.bat`.

Build references: https://doc.qt.io/qt-6.12/configure-options.html and https://doc.qt.io/qtforpython-6/building_from_source/windows.html . Complete corresponding source, including necessary build scripts and any applied patches, must be available for the public release. Original CI logs and byte-identical builds are not required as such. Replacement has not yet been tested on Windows.
