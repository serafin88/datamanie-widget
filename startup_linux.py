"""Native Linux per-user autostart using XDG desktop entries."""

from __future__ import annotations

import os
import stat
import sys
from pathlib import Path


ENTRY_NAME = "datamanie-widget.desktop"
OWNER_MARKER = "X-DatamanieWidget-Managed=true"


def _require_native_linux() -> None:
    """Prevent native startup changes on unsupported platforms."""
    if sys.platform != "linux":
        raise RuntimeError("Native Linux autostart is unavailable")
    if Path("/.flatpak-info").exists():
        raise RuntimeError("Flatpak requires a separate autostart backend")


def _config_home() -> Path:
    """Resolve the XDG configuration root, ignoring relative values."""
    configured = os.environ.get("XDG_CONFIG_HOME")
    if configured:
        path = Path(configured)
        if path.is_absolute():
            return path
    return Path.home() / ".config"


def _entry_path() -> Path:
    """Return the dedicated user autostart entry."""
    return _config_home() / "autostart" / ENTRY_NAME


def _validate_directory(info: os.stat_result) -> None:
    """Require a trusted directory owner and restrictive write permissions."""
    if not stat.S_ISDIR(info.st_mode):
        raise RuntimeError("Unsafe autostart directory type")

    if info.st_uid not in (0, os.getuid()):
        raise RuntimeError("Unexpected autostart directory owner")

    if info.st_mode & (stat.S_IWGRP | stat.S_IWOTH):
        raise RuntimeError("Autostart directory is writable by others")


def _open_directory(directory: Path, create: bool = False) -> int | None:
    """Traverse trusted directories without following symbolic links."""
    if not directory.is_absolute() or ".." in directory.parts:
        raise RuntimeError("Unsafe autostart directory path")

    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC
    descriptor = os.open("/", flags)

    try:
        _validate_directory(os.fstat(descriptor))

        for component in directory.parts[1:]:
            try:
                child = os.open(component, flags, dir_fd=descriptor)
            except FileNotFoundError:
                if not create:
                    return None

                try:
                    os.mkdir(component, mode=0o700, dir_fd=descriptor)
                except FileExistsError:
                    pass

                child = os.open(component, flags, dir_fd=descriptor)
            except NotADirectoryError as exc:
                raise RuntimeError("Unsafe autostart directory type") from exc

            try:
                _validate_directory(os.fstat(child))
            except BaseException:
                os.close(child)
                raise

            os.close(descriptor)
            descriptor = child

        result = descriptor
        descriptor = None
        return result

    finally:
        if descriptor is not None:
            os.close(descriptor)


def _check_system_collisions() -> None:
    """Avoid overriding or revealing a system autostart entry."""
    configured = os.environ.get("XDG_CONFIG_DIRS") or "/etc/xdg"

    for value in configured.split(":"):
        root = Path(value)

        if not root.is_absolute():
            continue

        entry = root / "autostart" / ENTRY_NAME

        # Only a missing entry establishes absence.
        # Permission, I/O and malformed-path errors must propagate.
        try:
            os.lstat(entry)
        except FileNotFoundError:
            continue

        raise RuntimeError("System autostart entry collision")


def _open_autostart_directory(create: bool = False) -> int | None:
    """Check system collisions and open the trusted user directory."""
    _check_system_collisions()
    return _open_directory(_entry_path().parent, create)


def _desktop_value(value: str) -> str:
    """Escape a Desktop Entry string value."""
    if any(ord(char) < 32 or ord(char) == 127 for char in value):
        raise RuntimeError("Unsupported control character in startup path")
    return value.replace("\\", "\\\\")


def _exec_argument(value: str) -> str:
    """Quote one Exec argument without invoking a shell."""
    if not value:
        raise RuntimeError("Empty startup argument")

    # Percent signs are interpreted as desktop-entry field codes.
    value = value.replace("%", "%%")

    # Apply Exec quoting before the general desktop-entry escaping.
    value = "".join(
        "\\" + char if char in '\\\"`$' else char
        for char in value
    )
    return _desktop_value('"' + value + '"')


def _launch_arguments() -> tuple[str, ...]:
    """Preserve the active interpreter or installed executable."""
    # Native packages must re-enter through the private runtime bootstrap.
    if Path(__file__).resolve().parent == Path("/usr/lib/datamanie-widget"):
        launcher = Path("/usr/bin/datamanie-widget")
        if not launcher.is_file() or not os.access(launcher, os.X_OK):
            raise RuntimeError("Native application launcher unavailable")
        return (str(launcher),)

    # Do not resolve the interpreter symlink: that could bypass the venv.
    executable = Path(sys.executable)

    if not executable.is_absolute():
        raise RuntimeError("Startup executable must be absolute")

    if not executable.is_file() or not os.access(executable, os.X_OK):
        raise RuntimeError("Startup executable unavailable")

    if getattr(sys, "frozen", False):
        return (str(executable),)

    entry = Path(__file__).resolve().with_name("app.py")
    if not entry.is_file():
        raise RuntimeError("Application entry point unavailable")

    return (
        str(executable),
        "-E",
        "-s",
        "-X",
        "utf8",
        "-u",
        "-B",
        str(entry),
    )


def _entry_content(legacy=False) -> bytes:
    """Generate the canonical managed desktop entry."""
    command = " ".join(
        _exec_argument(argument)
        for argument in (_launch_arguments() + (() if legacy else ("--autostart",)))
    )
    lines = (
        "[Desktop Entry]",
        "Type=Application",
        "Name=Datamanie Widget",
        f"Exec={command}",
        "Terminal=false",
        "Hidden=false",
        "X-GNOME-Autostart-enabled=true",
        OWNER_MARKER,
    )
    return ("\n".join(lines) + "\n").encode("utf-8")


def _entry_identity(info: os.stat_result) -> tuple:
    """Capture identity and metadata used for replacement detection."""
    return (
        info.st_dev,
        info.st_ino,
        info.st_uid,
        info.st_gid,
        info.st_mode,
        info.st_nlink,
        info.st_size,
        info.st_mtime_ns,
        info.st_ctime_ns,
    )


def _validate_entry(info: os.stat_result) -> None:
    """Reject unexpected file types, ownership, permissions and links."""
    if not stat.S_ISREG(info.st_mode):
        raise RuntimeError("Autostart entry is not a regular file")

    if info.st_uid != os.getuid():
        raise RuntimeError("Autostart entry has an unexpected owner")

    if info.st_mode & (stat.S_IWGRP | stat.S_IWOTH):
        raise RuntimeError("Autostart entry is writable by others")

    if info.st_nlink != 1:
        raise RuntimeError("Autostart entry has multiple hard links")


def _validate_managed_content(content: bytes) -> None:
    """Identify a managed entry without treating its marker as authentication.

    File ownership and directory trust are enforced separately.
    Explicit removal permits modified launch settings, but requires
    an unambiguous application identity in the main desktop group.
    """
    try:
        text = content.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise RuntimeError("Invalid autostart entry encoding") from exc

    if any(
        (ord(char) < 32 and char not in "\n\r\t")
        or ord(char) == 127
        for char in text
    ):
        raise RuntimeError("Invalid autostart entry control character")

    required = {
        "Type": "Application",
        "Name": "Datamanie Widget",
        "X-DatamanieWidget-Managed": "true",
    }

    values = {}
    groups = set()
    group = None

    for raw in text.split("\n"):
        line = raw.removesuffix("\r")

        if not line.strip() or line.lstrip().startswith("#"):
            continue

        if line.startswith("[") and line.endswith("]"):
            group = line[1:-1]

            if not group or group in groups:
                raise RuntimeError("Ambiguous autostart entry group")

            groups.add(group)
            continue

        if group is None or "=" not in line:
            raise RuntimeError("Malformed autostart entry")

        key, value = line.split("=", 1)

        if not key or key != key.strip():
            raise RuntimeError("Malformed autostart entry key")

        if key == "X-DatamanieWidget-Managed":
            if group != "Desktop Entry":
                raise RuntimeError("Misplaced autostart ownership marker")

        if group == "Desktop Entry" and key in required:
            if key in values:
                raise RuntimeError("Ambiguous autostart entry identity")

            values[key] = value

    if "Desktop Entry" not in groups or values != required:
        raise RuntimeError("Unmanaged autostart entry")


def _read_entry(directory: int, name: str = ENTRY_NAME) -> tuple[bytes, tuple] | None:
    """Read a managed entry relative to the trusted directory."""
    try:
        info = os.stat(
            name, dir_fd=directory, follow_symlinks=False
        )
    except FileNotFoundError:
        return None

    _validate_entry(info)
    identity = _entry_identity(info)

    flags = (
        os.O_RDONLY | os.O_NOFOLLOW |
        os.O_NONBLOCK | os.O_CLOEXEC
    )

    descriptor = os.open(name, flags, dir_fd=directory)

    with os.fdopen(descriptor, "rb") as handle:
        current = os.fstat(handle.fileno())
        _validate_entry(current)

        if _entry_identity(current) != identity:
            raise RuntimeError("Autostart entry changed during access")

        content = handle.read(65537)

        if _entry_identity(os.fstat(handle.fileno())) != identity:
            raise RuntimeError("Autostart entry changed during reading")

    if len(content) > 65536:
        raise RuntimeError("Autostart entry exceeds the size limit")

    _validate_managed_content(content)

    return content, identity


def linux_startup_enabled() -> bool:
    """Check the actual managed entry rather than a cached preference."""
    _require_native_linux()
    directory = _open_autostart_directory()

    if directory is None:
        return False

    try:
        current = _read_entry(directory)
        if current is None:
            return False

        if current[0] not in (_entry_content(), _entry_content(legacy=True)):
            raise RuntimeError(
                "Managed autostart entry differs from expected content"
            )

        return True
    finally:
        os.close(directory)


def setup_registration():
    """Only exact current or legacy entries are editable by the wizard."""
    _require_native_linux()
    directory = _open_autostart_directory()
    if directory is None:
        return ()
    try:
        entry = _read_entry(directory)
        if entry is None:
            return ()
        if entry[0] not in (_entry_content(), _entry_content(legacy=True)):
            raise RuntimeError("Unexpected startup entry")
        return entry
    finally:
        os.close(directory)


def set_linux_startup(enabled: bool, *, previous=None, legacy=False) -> None:
    """Enable or disable the dedicated native Linux startup entry."""
    _require_native_linux()
    expected = (_entry_content(legacy=True) if legacy else _entry_content()) if enabled else None
    directory = _open_autostart_directory(create=enabled)

    if directory is None:
        return

    try:
        current = _read_entry(directory)
        # Wizard transactions supply an exact snapshot, including verified absence.
        if previous is not None and (current or ()) != previous:
            raise RuntimeError("Registration changed")

        if not enabled:
            if current is not None:
                # Detect replacement before unlinking. Linux does not
                # provide an atomic compare-and-unlink operation.
                latest = _read_entry(directory)

                if latest != current:
                    raise RuntimeError("Autostart entry changed before removal")

                os.unlink(ENTRY_NAME, dir_fd=directory)

            return

        if current is not None:
            if current[0] in (expected, _entry_content(legacy=True)):
                return

            raise RuntimeError(
                "Existing managed entry differs; disable it before enabling"
            )

        temporary = ".datamanie-startup-" + os.urandom(16).hex()

        flags = (
            os.O_WRONLY | os.O_CREAT | os.O_EXCL |
            os.O_NOFOLLOW | os.O_CLOEXEC
        )

        descriptor = os.open(
            temporary, flags, 0o600, dir_fd=directory
        )

        try:
            with os.fdopen(descriptor, "wb") as handle:
                handle.write(expected)
                handle.flush()
                os.fsync(handle.fileno())

            # Publish without replacing an existing destination.
            os.link(
                temporary,
                ENTRY_NAME,
                src_dir_fd=directory,
                dst_dir_fd=directory,
                follow_symlinks=False,
            )

        finally:
            os.unlink(temporary, dir_fd=directory)

    finally:
        os.close(directory)


def _exchange_entries(directory, temporary):
    """Atomically swap two existing names. Never fall back to blind replacement."""
    import ctypes

    swap = getattr(ctypes.CDLL(None, use_errno=True), "renameat2", None)
    if swap is None:
        raise RuntimeError("Atomic autostart exchange unavailable")
    swap.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_int,
                     ctypes.c_char_p, ctypes.c_uint]
    swap.restype = ctypes.c_int
    if swap(directory, os.fsencode(temporary), directory,
            os.fsencode(ENTRY_NAME), 2):  # RENAME_EXCHANGE
        err = ctypes.get_errno()
        raise OSError(err, os.strerror(err))


def migrate_linux_startup() -> bool:
    """Upgrade only the exact old command while holding the live instance lock."""
    _require_native_linux()
    directory = _open_autostart_directory()
    if directory is None:
        return False

    def identity(name):
        return _entry_identity(os.stat(name, dir_fd=directory, follow_symlinks=False))

    try:
        current = _read_entry(directory)
        if current is None or current[0] != _entry_content(legacy=True):
            return False
        expected = _entry_content()
        temporary = ".datamanie-migrate-" + os.urandom(16).hex()
        fd = os.open(temporary, os.O_CREAT | os.O_EXCL | os.O_WRONLY |
                     os.O_CLOEXEC | os.O_NOFOLLOW, 0o600, dir_fd=directory)
        with os.fdopen(fd, "wb") as stream:
            swapped = False
            cleanup = None
            try:
                stream.write(expected)
                stream.flush()
                os.fsync(fd)
                prepared = _entry_identity(os.fstat(fd))
                if (_read_entry(directory) != current or
                        identity(temporary) != prepared):
                    raise RuntimeError("Autostart changed before migration")
                _exchange_entries(directory, temporary)
                swapped = True
                # Rename advances ctime. Pin both post-exchange snapshots before
                # reading either entry and compare full identities thereafter.
                displaced = identity(temporary)
                active = identity(ENTRY_NAME)
                try:
                    old = _read_entry(directory, temporary)
                    new = _read_entry(directory)
                    if (displaced[:-1] != current[1][:-1] or
                            active[:-1] != prepared[:-1] or
                            old != (current[0], displaced) or
                            new != (expected, active) or
                            identity(ENTRY_NAME) != active or
                            identity(temporary) != displaced):
                        raise RuntimeError("Autostart changed during migration")
                except Exception:
                    # Do not publish a second replacement during rollback.
                    if (active[:-1] == prepared[:-1] and
                            identity(ENTRY_NAME) == active and
                            identity(temporary) == displaced):
                        _exchange_entries(directory, temporary)
                        restored = identity(temporary)
                        if restored[:-1] == prepared[:-1]:
                            cleanup = restored
                    raise
                cleanup = displaced
                return True
            finally:
                # A directory fd pins the parent, not the name. Linux has no
                # conditional unlink. Preserve anything that visibly changed.
                if not swapped:
                    cleanup = _entry_identity(os.fstat(fd))
                if cleanup is not None:
                    if identity(temporary) != cleanup:
                        raise RuntimeError("Migration temporary changed before cleanup")
                    os.unlink(temporary, dir_fd=directory)
    finally:
        os.close(directory)
