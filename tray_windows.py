"""Optional Windows notification-area foreground tracking.

Track only the logical activation state of the widget across
notification-area focus transitions. No window titles, process paths,
input events or foreground history are collected or persisted.

The hook must be installed and removed on the GUI thread.
"""

import ctypes as C
from ctypes import wintypes as W
import sys
import threading


EVENT_SYSTEM_FOREGROUND = 0x0003
WINEVENT_OUTOFCONTEXT = 0x0000

SHELL_CLASSES = frozenset({
    "Shell_TrayWnd",
    "Shell_SecondaryTrayWnd",
    "NotifyIconOverflowWindow",
    "TopLevelWindowForOverflowXamlIsland",
})

# Keep callbacks alive if native hook removal fails.
_retained_hooks = []


class NativeError(RuntimeError):
    """Recoverable Windows native API failure."""


class WindowsBackend:
    """Minimal Win32 bindings for foreground classification."""

    def __init__(self):
        if sys.platform != "win32":
            raise NativeError("Unsupported platform")

        self.user32 = C.WinDLL("user32", use_last_error=True)

        self.callback_type = C.WINFUNCTYPE(
            None,
            W.HANDLE,
            W.DWORD,
            W.HWND,
            W.LONG,
            W.LONG,
            W.DWORD,
            W.DWORD,
        )

        self.foreground = self.bind(
            "GetForegroundWindow", W.HWND, []
        )
        self.is_window = self.bind(
            "IsWindow", W.BOOL, [W.HWND]
        )
        self.get_class = self.bind(
            "GetClassNameW", C.c_int,
            [W.HWND, W.LPWSTR, C.c_int],
        )
        self.find_window = self.bind(
            "FindWindowW", W.HWND,
            [W.LPCWSTR, W.LPCWSTR],
        )
        self.get_window_process = self.bind(
            "GetWindowThreadProcessId", W.DWORD,
            [W.HWND, C.POINTER(W.DWORD)],
        )
        self.set_hook = self.bind(
            "SetWinEventHook", W.HANDLE,
            [
                W.DWORD, W.DWORD, W.HMODULE,
                self.callback_type,
                W.DWORD, W.DWORD, W.DWORD,
            ],
        )
        self.unhook = self.bind(
            "UnhookWinEvent", W.BOOL, [W.HANDLE]
        )

    def bind(self, name, result, arguments):
        function = getattr(self.user32, name)
        function.restype = result
        function.argtypes = arguments
        return function

    def class_name(self, hwnd):
        buffer = C.create_unicode_buffer(256)
        if not self.get_class(hwnd, buffer, len(buffer)):
            return None
        return buffer.value

    def process_id(self, hwnd):
        pid = W.DWORD()
        if not self.get_window_process(hwnd, C.byref(pid)):
            return None
        return pid.value or None

    def classify(self, hwnd, widget_hwnd):
        """Classify a live HWND without retaining foreign identifiers."""
        if not hwnd or not self.is_window(hwnd):
            return "unknown"

        if hwnd == widget_hwnd:
            return "widget"

        name = self.class_name(hwnd)
        if name is None:
            return "unknown"

        if name not in SHELL_CLASSES:
            return "other"

        # A matching class name alone does not establish shell ownership.
        # Compare against the live primary taskbar process.
        shell = self.find_window("Shell_TrayWnd", None)
        if not shell or not self.is_window(shell):
            return "unknown"

        shell_pid = self.process_id(shell)
        window_pid = self.process_id(hwnd)

        if not shell_pid or not window_pid:
            return "unknown"

        if shell_pid != window_pid:
            return "other"

        return "shell"

    def install(self, callback):
        # Out-of-context delivery avoids injecting a callback DLL into
        # foreign processes and uses the installing thread's event loop.
        handle = self.set_hook(
            EVENT_SYSTEM_FOREGROUND,
            EVENT_SYSTEM_FOREGROUND,
            None,
            callback,
            0,
            0,
            WINEVENT_OUTOFCONTEXT,
        )
        if not handle:
            raise NativeError("Foreground hook installation failed")
        return handle

    def remove(self, handle):
        return bool(self.unhook(handle))


class ForegroundTracker:
    """Preserve widget activity across verified shell transitions."""

    def __init__(self, backend, widget_hwnd):
        self._backend = backend
        self._widget_hwnd = widget_hwnd
        self._owner_thread = threading.get_ident()
        self._logical_active = False
        self._enabled = False
        self._handle = None
        # Keep a strong reference for the entire native hook lifetime.
        self._callback = backend.callback_type(self._on_foreground)

    def start(self):
        if threading.get_ident() != self._owner_thread:
            raise NativeError("Invalid hook owner thread")

        if self._handle is not None:
            raise NativeError("Foreground hook already installed")

        self._handle = self._backend.install(self._callback)
        self._enabled = True

        try:
            self._observe(self._backend.foreground())
        except Exception:
            self.close()
            raise

    def _observe(self, hwnd):
        category = self._backend.classify(
            int(hwnd or 0), self._widget_hwnd
        )

        # Only verified shell transitions preserve previous activity.
        # Unknown and unrelated windows conservatively clear it.
        if category == "widget":
            self._logical_active = True
        elif category != "shell":
            self._logical_active = False

        return self._logical_active

    def _on_foreground(
        self, handle, event, hwnd, obj, child, thread, timestamp
    ):
        if not self._enabled:
            return

        if event != EVENT_SYSTEM_FOREGROUND:
            return

        try:
            self._observe(hwnd)
        except Exception:
            # Never propagate a Python exception through a native callback.
            self._logical_active = False
            self._enabled = False

    def is_active(self):
        """Return True, False or None when tracking is unavailable."""
        if not self._enabled:
            return None

        if threading.get_ident() != self._owner_thread:
            return None

        try:
            return self._observe(self._backend.foreground())
        except Exception:
            self._logical_active = False
            self._enabled = False
            return None

    def reset(self):
        """Invalidate activity after an explicit visibility transition."""
        self._logical_active = False

    def close(self):
        """Disable callbacks and release the hook on its owner thread."""
        self._enabled = False
        self._logical_active = False

        if self._handle is None:
            return True

        removed = False

        if threading.get_ident() == self._owner_thread:
            try:
                removed = self._backend.remove(self._handle)
            except Exception:
                removed = False

        # Native removal may fail. Keep the disabled tracker and its
        # callback alive so a remaining hook cannot reference freed code.
        if not removed:
            if self not in _retained_hooks:
                _retained_hooks.append(self)
            return False

        self._handle = None

        if self in _retained_hooks:
            _retained_hooks.remove(self)

        return True


def create_tracker(widget_hwnd):
    """Create an optional tracker without loading Win32 on other systems."""
    if sys.platform != "win32":
        return None

    if type(widget_hwnd) is not int:
        return None

    if not 0 < widget_hwnd < (1 << (C.sizeof(C.c_void_p) * 8)):
        return None

    tracker = None

    try:
        backend = WindowsBackend()

        if not backend.is_window(widget_hwnd):
            return None

        tracker = ForegroundTracker(backend, widget_hwnd)
        tracker.start()
        return tracker

    except (OSError, AttributeError, NativeError, ValueError):
        if tracker is not None:
            tracker.close()
        return None
