"""Read native installation events without changing registry or profile state."""
import logging
import os
import stat
import sys
from pathlib import Path

from data_validation import valid_setup_install_id


def windows_installation_id(executable, registry):
    """Accept only the registered installed executable, not arbitrary frozen copies."""
    try:
        exe = Path(executable).resolve(strict=True)
        with registry.OpenKey(registry.HKEY_CURRENT_USER,
                              r'Software\Microsoft\Windows\CurrentVersion\Uninstall\DatamanieWidget_is1',
                              0, registry.KEY_READ | registry.KEY_WOW64_64KEY) as key:
            path, kind = registry.QueryValueEx(key, 'Inno Setup: App Path')
        if kind != registry.REG_SZ or not isinstance(path, str) or not path:
            return None
        root = Path(path)
        if not root.is_absolute() or exe not in (
                (root / 'DatamanieWidget.exe').resolve(),
                (root / 'DatamanieWidgetDebug.exe').resolve()):
            return None
        with registry.OpenKey(registry.HKEY_CURRENT_USER, r'Software\DatamanieWidget',
                              0, registry.KEY_READ | registry.KEY_WOW64_64KEY) as key:
            value, kind = registry.QueryValueEx(key, 'InstallId')
        if kind == registry.REG_SZ and valid_setup_install_id(value):
            return value
    except (OSError, ValueError, TypeError):
        pass
    logging.getLogger(__name__).warning('Installation ID unavailable or invalid.')
    return None


def linux_installation_id(module_path, state_path=Path('/var/lib/datamanie-widget/install-id')):
    """Read a bounded, root-owned installation marker from the native package."""
    if Path(module_path).resolve().parent != Path('/usr/lib/datamanie-widget'):
        return None
    try:
        parent = state_path.parent.lstat()
        if not stat.S_ISDIR(parent.st_mode) or parent.st_uid != 0 or parent.st_mode & 0o022:
            raise ValueError('Unsafe state directory')
        # Reject symlinks and avoid blocking on a substituted FIFO. Validate the
        # opened descriptor rather than trusting a separate file metadata lookup.
        fd = os.open(state_path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        with os.fdopen(fd, 'rb') as stream:
            info = os.fstat(stream.fileno())
            if not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_mode & 0o022 or info.st_nlink != 1:
                raise ValueError('Unsafe installation ID')
            # One extra byte detects trailing data beyond the ID and newline.
            raw = stream.read(34)
        value = raw.decode('ascii').removesuffix('\n')
        if valid_setup_install_id(value):
            return value
    except (OSError, ValueError):
        pass
    logging.getLogger(__name__).warning('Installation ID unavailable or invalid.')
    return None


def installation_id():
    """Dispatch native readers; only verified installed paths may supply an event."""
    if sys.platform == 'win32' and getattr(sys, 'frozen', False):
        import winreg
        return windows_installation_id(sys.executable, winreg)
    if sys.platform == "linux":
        return linux_installation_id(__file__)
    return None
