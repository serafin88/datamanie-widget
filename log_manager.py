"""Validated diagnostic event formatting without external dependencies."""
from enum import Enum
import math
import re


class LogEvent(Enum):
    SESSION_VALIDATION_FAILED = "error [session_validation_failed]"
    REFRESH_START = "Starting O2 refresh"
    CACHE_WRITE_FAILED = "Cache write failed"
    REFRESH_SUCCESS = "Usage and credit loaded successfully"
    WORKER_SHUTDOWN = "Refresh worker finished during shutdown"
    WORKER_FINISHED = "Refresh worker finished"
    REFRESH_PAUSED = "User paused refresh"
    REFRESH_RESUMED = "User resumed refresh"
    DIAGNOSTICS_ENABLED = "Diagnostic logging enabled"
    DIAGNOSTICS_DISABLED = "Diagnostic logging disabled"
    PREFERENCES_WRITE_FAILED = "error [preferences_write_failed]"
    LOGOUT_RESET_FAILED = "error [session_reset_failed_logout]"
    SELECTION_COMMIT_FAILED = "error [selection_commit_failed]"
    PHONE_FILTER_CHANGED = "Phone filter changed; refresh will restart unless paused"
    CREDENTIALS_RESET_FAILED = "error [session_reset_failed_credentials]"
    CREDENTIALS_CHANGED = "Credentials changed; previous session cleared"
    RESOURCE_CLEANUP_FAILED = "Secondary resource cleanup failure"
    CONTEXT_CLEANUP_FAILED = "Secondary browser context cleanup failure"
    API_RESPONSE_FAILED = "API response could not be processed"
    DPI_TRANSITION = "dpi_transition"
    DPI_START = "dpi_start"
    DPI_END = "dpi_end"
    ERROR = "error"
    SWITCH_VARIANT = "switch_variant"
    WEB_RESPONSE = "web_response"
    DIRECT_RESPONSE = "direct_response"
    RETRY = "retry"
    CRASH = "crash"


_SCALES = (50, 75, 100, 125, 150, 175, 200)
_CATEGORIES = frozenset(("login_origin_blocked", "phone_not_found", "product_not_found", "missing_credentials", "login_unconfirmed", "login_rejected", "captcha_required", "request_blocked", "session_expired", "access_denied", "network_offline", "server_unavailable", "timeout", "invalid_data", "browser_error", "other"))
_SHAPE_KEYS = ("dashboardProducts", "consumptionInfo", "coreProductConsumptionInfo", "consumptionBalances", "balances", "availableAmount", "billingInfo")
_FIELDS = {LogEvent.DPI_TRANSITION: {"old", "new"}, LogEvent.DPI_START: {"scale"}, LogEvent.DPI_END: {"scale"}, LogEvent.ERROR: {"category"}, LogEvent.CRASH: {"category"}, LogEvent.SWITCH_VARIANT: {"variant"}, LogEvent.WEB_RESPONSE: {"shape"}, LogEvent.DIRECT_RESPONSE: {"shape"}, LogEvent.RETRY: {"attempt", "status"}}


def _choice(value, allowed):
    return type(value) is str and value in allowed


def _valid_dpi(value):
    if value is None:
        return True
    if type(value) is not tuple or len(value) != 6:
        return False
    return all(type(v) in (int, float) and 0 <= v <= 1000000 and math.isfinite(v) for v in value[:4]) and all(type(v) is int and 0 <= v <= 1000000 for v in value[4:])


def _valid_shape(value):
    if type(value) is not str or len(value) > 1024:
        return False
    if value == "unexpected response type":
        return True
    prefix = "root keys=["
    separator = "], occurrences="
    if not value.startswith(prefix) or value.count(separator) != 1:
        return False
    top, counts = value[len(prefix):].split(separator)
    if top != "list":
        keys = top.split(",") if top else []
        if keys != [key for key in _SHAPE_KEYS if key in keys]:
            return False
    pattern = "{" + ", ".join(re.escape(repr(key)) + ": (?:0|[1-9][0-9]{0,8})" for key in _SHAPE_KEYS) + "}"
    return re.fullmatch(pattern, counts) is not None


def format_event(event, **fields):
    """Return a bounded single-line message or None for invalid input."""
    if type(event) is not LogEvent or fields.keys() != _FIELDS.get(event, set()):
        return None
    if event not in _FIELDS:
        return event.value
    if event is LogEvent.DPI_TRANSITION:
        old, new = fields["old"], fields["new"]
        if _valid_dpi(old) and _valid_dpi(new):
            return f"DPI transition old={old} new={new}"
    elif event in (LogEvent.DPI_START, LogEvent.DPI_END):
        scale = fields["scale"]
        if type(scale) is int and scale in _SCALES:
            phase = "start" if event is LogEvent.DPI_START else "end"
            return f"DPI workaround {phase} scale={scale}"
    elif event in (LogEvent.ERROR, LogEvent.CRASH):
        category = fields["category"]
        if _choice(category, _CATEGORIES):
            prefix = "error" if event is LogEvent.ERROR else "Unexpected error"
            return f"{prefix} [{category}]"
    elif event is LogEvent.SWITCH_VARIANT:
        variant = fields["variant"]
        if _choice(variant, ("normal", "diagnostic")):
            return f"Switching to {variant} executable"
    elif event in (LogEvent.WEB_RESPONSE, LogEvent.DIRECT_RESPONSE):
        shape = fields["shape"]
        if _valid_shape(shape):
            prefix = "web" if event is LogEvent.WEB_RESPONSE else "direct"
            return f"{prefix} response: {shape}"
    elif event is LogEvent.RETRY:
        attempt, status = fields["attempt"], fields["status"]
        if type(attempt) is int and 1 <= attempt <= 8 and _choice(status, _CATEGORIES):
            return f"attempt {attempt}/8, status {status}"
    return None


# Bounded storage. All public writes pass through format_event above.
from contextlib import contextmanager
from datetime import datetime
import os
from pathlib import Path
import stat
import threading
import time

DIAGNOSTIC_LIMIT = 512 * 1024
CRASH_LIMIT = 128 * 1024
_LOG_LIMITS = {"diagnostic.log": DIAGNOSTIC_LIMIT, "crash.log": CRASH_LIMIT}
_LOCK_NAME = ".log-storage.lock"
_LOG_LOCK = threading.RLock()
_LOCK_TIMEOUT = 2.0


def _reparse(info):
    return bool(getattr(info, "st_file_attributes", 0) &
                getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400))


def _identity(info):
    if not info.st_ino:
        raise OSError("Unverifiable file identity")
    return info.st_dev, info.st_ino


def _directory(root, *, create):
    root = Path(root)
    if not root.is_absolute() or ".." in root.parts:
        raise OSError("Invalid log directory")
    chain = [*reversed(root.parents), root]
    for part in chain:
        try:
            info = part.lstat()
        except FileNotFoundError:
            if not create:
                return None
            try:
                part.mkdir(mode=0o700)
            except FileExistsError:
                pass
            info = part.lstat()
        if not stat.S_ISDIR(info.st_mode) or _reparse(info):
            raise OSError("Redirected log directory")
    return root


def _regular(path):
    try:
        info = path.lstat()
    except FileNotFoundError:
        return None
    if not stat.S_ISREG(info.st_mode) or _reparse(info) or info.st_nlink != 1:
        raise OSError("Unsafe log file")
    _identity(info)
    return info


def _open_checked(path, flags):
    # No truncation or data write before validating the actual open handle.
    before = _regular(path)
    flags |= getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_BINARY", 0)
    if before is None:
        try:
            fd = os.open(path, flags | os.O_CREAT | os.O_EXCL, 0o600)
        except FileExistsError:
            before = _regular(path)
            if before is None:
                raise OSError("File disappeared during open")
            fd = os.open(path, flags)
    else:
        fd = os.open(path, flags)
    try:
        actual = os.fstat(fd)
        current = _regular(path)
        if (current is None or not stat.S_ISREG(actual.st_mode) or
                actual.st_nlink != 1 or _reparse(actual) or
                _identity(actual) != _identity(current) or
                (before is not None and _identity(actual) != _identity(before))):
            raise OSError("Log file changed during open")
        return fd
    except BaseException:
        os.close(fd)
        raise


def _verify_root(root, identity):
    if _directory(root, create=False) is None or _identity(root.lstat()) != identity:
        raise OSError("Log directory changed")


@contextmanager
def _storage_lock(root, *, create):
    # Keep the lock file: removing it could split cooperating process locks.
    with _LOG_LOCK:
        root = _directory(root, create=create)
        if root is None:
            yield None
            return
        identity = _identity(root.lstat())
        path = root / _LOCK_NAME
        fd = _open_checked(path, os.O_RDWR)
        try:
            if os.fstat(fd).st_size != 0:
                raise OSError("Unexpected lock file content")
            deadline = time.monotonic() + _LOCK_TIMEOUT
            while True:
                try:
                    if os.name == "nt":
                        import msvcrt
                        os.lseek(fd, 0, os.SEEK_SET)
                        msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
                    else:
                        import fcntl
                        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    break
                except OSError:
                    if time.monotonic() >= deadline:
                        raise
                    time.sleep(0.025)
            _verify_root(root, identity)
            current = _regular(path)
            if current is None or _identity(current) != _identity(os.fstat(fd)):
                raise OSError("Log lock replaced")
            yield root, identity
        finally:
            # Closing the descriptor releases the OS lock, including on failure.
            os.close(fd)


def _paths(root):
    return tuple((root / (name + suffix), limit)
                 for name, limit in _LOG_LIMITS.items()
                 for suffix in ("", ".1", ".2"))


def _preflight(root, identity):
    _verify_root(root, identity)
    return [(path, limit, _regular(path)) for path, limit in _paths(root)]


def _remove(path, expected, root, identity):
    _verify_root(root, identity)
    current = _regular(path)
    if current is None or _identity(current) != _identity(expected):
        raise OSError("Log file changed before deletion")
    path.unlink()


def _move(source, target, root, identity):
    _verify_root(root, identity)
    original = _regular(source)
    if original is None:
        raise OSError("Rotation source missing")
    _regular(target)
    os.replace(source, target)
    moved = _regular(target)
    if moved is None or _identity(moved) != _identity(original):
        raise OSError("Rotation identity mismatch")


def _rotate(path, root, identity):
    first = path.with_name(path.name + ".1")
    second = path.with_name(path.name + ".2")
    if _regular(first) is not None:
        _move(first, second, root, identity)
    else:
        oldest = _regular(second)
        if oldest is not None:
            _remove(second, oldest, root, identity)
    _move(path, first, root, identity)


def _append(root, name, record):
    limit = _LOG_LIMITS[name]
    if len(record) > limit:
        return False
    with _storage_lock(root, create=True) as locked:
        root, identity = locked
        entries = _preflight(root, identity)
        # Discard oversized legacy files rather than retaining unbounded archives.
        # All six names are checked before any cleanup is attempted.
        for path, cap, info in entries:
            if info is not None and info.st_size > cap:
                _remove(path, info, root, identity)
        path = root / name
        info = _regular(path)
        if info is not None and info.st_size + len(record) > limit:
            _rotate(path, root, identity)
        _verify_root(root, identity)
        fd = _open_checked(path, os.O_WRONLY | os.O_APPEND)
        try:
            if os.fstat(fd).st_size + len(record) > limit:
                raise OSError("Log size changed before write")
            view = memoryview(record)
            while view:
                written = os.write(fd, view)
                if written <= 0:
                    raise OSError("Incomplete log write")
                view = view[written:]
        finally:
            os.close(fd)
        if any(info is not None and info.st_size > cap
               for _, cap, info in _preflight(root, identity)):
            raise OSError("Log size exceeded")
    return True


def write_event(root, event, *, console=False, **fields):
    """Write a validated diagnostic/crash event; report file success as bool.

    Console output contains only the same validated message, even if file I/O
    fails. No exception detail is emitted and no recursive logging is used.
    """
    if type(console) is not bool:
        return False
    try:
        message = format_event(event, **fields)
        if (type(message) is not str or len(message) > 1024 or
                not message or not all(32 <= ord(ch) < 127 for ch in message)):
            return False
        name = "crash.log" if event is LogEvent.CRASH else "diagnostic.log"
        record = (datetime.now().isoformat(sep=" ", timespec="seconds")
                  + " " + message + "\n").encode("utf-8")
    except Exception:
        return False
    with _LOG_LOCK:
        try:
            success = _append(root, name, record)
        except Exception:
            success = False
        if console:
            try:
                if event is LogEvent.CRASH:
                    print(message, flush=True)
                else:
                    print("O2 diagnostics:", message, flush=True)
            except Exception:
                pass
        return success


def clear_logs(root):
    """Delete only the six named regular files; do not remove the lock file.

    A false result can mean a partial deletion after a filesystem failure.
    A concurrent cooperating writer may create a new log after this returns.
    """
    try:
        with _storage_lock(root, create=False) as locked:
            if locked is None:
                return True
            root, identity = locked
            entries = _preflight(root, identity)
            for path, _, info in entries:
                if info is not None:
                    _remove(path, info, root, identity)
            return all(info is None for _, _, info in _preflight(root, identity))
    except Exception:
        return False


def inspect_log(root, name):
    """Inspect an existing log without creating files or directories.

    Return its path and validated directory/file snapshots.
    Raise FileNotFoundError for a missing log and OSError for an
    unsafe path. The caller must repeat inspection before opening.
    This does not guarantee atomicity with an external launcher.
    """
    if type(name) is not str or name not in _LOG_LIMITS:
        raise OSError("Invalid log name")

    root = _directory(root, create=False)
    if root is None:
        raise FileNotFoundError("Log directory missing")

    root_info = root.lstat()
    if not stat.S_ISDIR(root_info.st_mode) or _reparse(root_info):
        raise OSError("Unsafe log directory")

    identity = _identity(root_info)
    path = root / name
    info = _regular(path)

    if info is None:
        raise FileNotFoundError("Log file missing")

    _verify_root(root, identity)
    return path, root_info, info
