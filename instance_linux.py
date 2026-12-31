"""Native Linux single-instance locking.

Live instances acquire the runtime lock before the legacy profile lock.
Demo instances acquire a separate runtime lock before their
isolated temporary profile lock.

Lock files must not be unlinked while they protect an active operation.
The runtime lock remains outside the removable account profile.
"""

import fcntl
import grp
import os
import pwd
import stat
from pathlib import Path


# Runtime directories require private permissions. Existing profile
# directories may be readable by others, but must not be writable
# by another group or user.
def _validate_directory(info, *, runtime=False):
    """Reject unexpected ownership, type or unsafe directory permissions."""
    if not stat.S_ISDIR(info.st_mode):
        raise RuntimeError("Instance lock directory is not a directory")
    if info.st_uid != os.getuid():
        raise RuntimeError("Unexpected instance lock directory owner")
    mode = stat.S_IMODE(info.st_mode)
    if runtime:
        if mode != 0o700:
            raise RuntimeError("Unsafe runtime directory permissions")
    elif mode & 0o022:
        raise RuntimeError("Unsafe profile directory permissions")


def _runtime_directory():
    """Require the native session runtime directory without a fallback."""
    # A fallback directory could create a second independent lock
    # namespace. Live instances must share the session runtime path.
    value = os.environ.get("XDG_RUNTIME_DIR")
    if not value:
        raise RuntimeError("XDG_RUNTIME_DIR is unavailable")
    path = Path(value)
    if not path.is_absolute():
        raise RuntimeError("Runtime directory must be absolute")
    if path.resolve(strict=True) != path:
        raise RuntimeError("Runtime directory contains a symbolic link")
    return path


def _prepare_profile_directory(directory_fd, directory):
    """Restrict supported legacy profile permissions before lock creation."""
    info = os.fstat(directory_fd)

    if not stat.S_ISDIR(info.st_mode):
        raise RuntimeError("Invalid profile directory type")
    if info.st_uid != os.getuid():
        raise RuntimeError("Unexpected profile directory owner")

    mode = stat.S_IMODE(info.st_mode)

    if not mode & 0o022:
        _validate_directory(info)
        return

    # Only migrate known historical directory modes. Never repair
    # arbitrary world-writable directories or shared-group profiles.
    if mode not in (0o775, 0o770):
        raise RuntimeError("Unsafe profile directory permissions")

    uid = os.getuid()
    account = pwd.getpwuid(uid)
    group = grp.getgrgid(info.st_gid)

    if (
        info.st_gid != account.pw_gid
        or info.st_gid != os.getgid()
        or group.gr_name != account.pw_name
        or any(member != account.pw_name for member in group.gr_mem)
        or any(
            entry.pw_gid == info.st_gid and entry.pw_uid != uid
            for entry in pwd.getpwall()
        )
    ):
        raise RuntimeError("Legacy profile group is not private")

    # Verify the directory entry before changing the opened inode.
    # This does not establish historical integrity of profile contents.
    current = directory.lstat()

    if (
        current.st_dev != info.st_dev
        or current.st_ino != info.st_ino
        or current.st_uid != info.st_uid
        or current.st_gid != info.st_gid
        or current.st_mode != info.st_mode
    ):
        raise RuntimeError("Profile directory identity changed")

    os.fchmod(directory_fd, 0o700)

    updated = os.fstat(directory_fd)
    current = directory.lstat()

    if (
        updated.st_dev != info.st_dev
        or updated.st_ino != info.st_ino
        or updated.st_uid != uid
        or updated.st_gid != info.st_gid
        or stat.S_IMODE(updated.st_mode) != 0o700
        or current.st_dev != updated.st_dev
        or current.st_ino != updated.st_ino
        or current.st_mode != updated.st_mode
        or current.st_uid != updated.st_uid
        or current.st_gid != updated.st_gid
    ):
        raise RuntimeError("Profile migration verification failed")

    _validate_directory(updated)


def _acquire_lock(directory, name, *, runtime=False):
    """Acquire one validated advisory lock or return None when busy."""
    # Anchor subsequent file operations to the opened directory.
    # Reject a symbolic link at the directory's final component.
    directory_fd = os.open(
        directory,
        os.O_RDONLY | os.O_DIRECTORY |
        os.O_NOFOLLOW | os.O_CLOEXEC,
    )
    fd = None
    try:
        if runtime:
            _validate_directory(
                os.fstat(directory_fd), runtime=True
            )
        else:
            _prepare_profile_directory(
                directory_fd, directory
            )
        # Nonblocking open avoids waiting on a substituted FIFO.
        # NOFOLLOW rejects final-component symbolic links, while
        # CLOEXEC prevents inheritance across executable launches.
        fd = os.open(
            name,
            os.O_CREAT | os.O_RDWR | os.O_NONBLOCK |
            os.O_NOFOLLOW | os.O_CLOEXEC,
            0o600,
            dir_fd=directory_fd,
        )
        # Validate the opened object rather than trusting its pathname.
        # A regular, private, singly linked file is required.
        info = os.fstat(fd)
        if (
            not stat.S_ISREG(info.st_mode)
            or info.st_uid != os.getuid()
            or info.st_nlink != 1
            or stat.S_IMODE(info.st_mode) != 0o600
        ):
            raise RuntimeError("Unsafe instance lock file")
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return None

        # flock protects an inode, not a pathname. Check that the
        # directory entry still identifies the locked object.
        # This is not protection against arbitrary same-UID races.
        current = os.stat(
            name, dir_fd=directory_fd,
            follow_symlinks=False,
        )
        if (
            current.st_dev != info.st_dev
            or current.st_ino != info.st_ino
            or current.st_nlink != 1
        ):
            raise RuntimeError("Instance lock identity changed")

        # Transfer descriptor ownership to the caller only after all
        # checks succeed. The failure path closes local descriptors.
        result = fd
        fd = None
        return result
    finally:
        try:
            if fd is not None:
                os.close(fd)
        finally:
            os.close(directory_fd)


def acquire_linux_instance(root, demo=False):
    """Return a release callback or None when the instance scope is busy."""
    if os.getuid() == 0 or os.geteuid() != os.getuid():
        raise RuntimeError("Unsafe instance execution identity")

    root = Path(root)
    if not root.is_absolute():
        raise RuntimeError("Profile directory must be absolute")

    descriptors = []
    transferred = False

    try:
        # Acquire the external lock first so a competing live instance
        # cannot recreate the account profile during its removal.
        # The runtime lock file must survive profile deletion.
        runtime_name = (
            "datamanie-widget.demo.instance.lock"
            if demo else "datamanie-widget.instance.lock"
        )
        fd = _acquire_lock(
            _runtime_directory(),
            runtime_name,
            runtime=True,
        )
        if fd is None:
            return None
        descriptors.append(fd)

        # Reject existing symbolic-link ancestors before mkdir.
        # This remains a pathname check, not a race-free traversal.
        if root.resolve(strict=False) != root:
            raise RuntimeError("Profile directory contains a symbolic link")

        root.mkdir(mode=0o700, parents=True, exist_ok=True)

        if root.resolve(strict=True) != root:
            raise RuntimeError("Profile directory contains a symbolic link")

        # Retain compatibility with older versions that acquire only
        # the profile lock. They must not be launched after that
        # legacy lock is unlinked during uninstallation.
        fd = _acquire_lock(root, "instance.lock")
        if fd is None:
            return None
        descriptors.append(fd)

        # Release the profile lock before the runtime lock. Removing
        # descriptors from the list also makes repeated release calls
        # harmless after the first successful release.
        def release():
            """Release all held descriptors in reverse acquisition order."""
            error = None
            while descriptors:
                try:
                    os.close(descriptors.pop())
                except OSError as exc:
                    if error is None:
                        error = exc
            if error is not None:
                raise error

        transferred = True
        return release

    finally:
        # A busy legacy lock or acquisition failure must not leave
        # the previously acquired runtime lock held by this caller.
        if not transferred:
            while descriptors:
                os.close(descriptors.pop())
