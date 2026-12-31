"""Regression tests for native Linux per-user autostart."""

import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import startup_linux as backend


class DesktopEntryTests(unittest.TestCase):
    """Platform-independent desktop entry encoding and guards."""

    def test_spaces(self):
        self.assertEqual(
            backend._exec_argument("/path with spaces/app"),
            '"/path with spaces/app"',
        )

    def test_percent(self):
        self.assertEqual(
            backend._exec_argument("100%"),
            '"100%%"',
        )

    def test_unicode(self):
        self.assertEqual(
            backend._exec_argument("Příliš žluťoučký"),
            '"Příliš žluťoučký"',
        )

    def test_reserved_characters(self):
        for char in ('"', '$', '`'):
            with self.subTest(char=char):
                self.assertEqual(
                    backend._exec_argument(char),
                    '"' + "\\" * 2 + char + '"',
                )

    def test_backslash(self):
        self.assertEqual(
            backend._exec_argument("\\"),
            '"' + "\\" * 4 + '"',
        )

    def test_control_characters(self):
        for char in ("\n", "\r", "\t", "\x00", "\x7f"):
            with self.subTest(char=repr(char)):
                with self.assertRaises(RuntimeError):
                    backend._exec_argument("path" + char)

    def test_empty_argument(self):
        with self.assertRaises(RuntimeError):
            backend._exec_argument("")

    def test_unsupported_platform(self):
        with patch.object(backend.sys, "platform", "win32"):
            with patch.object(
                backend, "_open_autostart_directory",
                side_effect=AssertionError("Filesystem access"),
            ):
                with self.assertRaises(RuntimeError):
                    backend.linux_startup_enabled()

                for enabled in (True, False):
                    with self.assertRaises(RuntimeError):
                        backend.set_linux_startup(enabled)

    def test_flatpak_guard(self):
        with patch.object(backend.sys, "platform", "linux"):
            with patch.object(
                backend.Path, "exists", return_value=True
            ):
                with patch.object(
                    backend, "_open_autostart_directory",
                    side_effect=AssertionError("Filesystem access"),
                ):
                    with self.assertRaises(RuntimeError):
                        backend.linux_startup_enabled()

                    for enabled in (True, False):
                        with self.assertRaises(RuntimeError):
                            backend.set_linux_startup(enabled)


@unittest.skipUnless(
    sys.platform == "linux",
    "Native Linux filesystem operations",
)
class NativeStartupTests(unittest.TestCase):
    """Exercise the real backend in an isolated configuration tree."""

    def setUp(self):
        directory = tempfile.TemporaryDirectory(
            prefix=".datamanie-autostart-test-",
            dir=Path.home(),
        )
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)

        self.config = self.root / "config"
        self.autostart = self.config / "autostart"
        self.entry = self.autostart / backend.ENTRY_NAME
        self.system = self.root / "system"

        environment = patch.dict(os.environ, {
            "HOME": str(self.root / "home"),
            "XDG_CONFIG_HOME": str(self.config),
            "XDG_CONFIG_DIRS": str(self.system),
        })

        environment.start()
        self.addCleanup(environment.stop)

    def prepare(self):
        # Explicit modes avoid umask-dependent parent permissions.
        self.config.mkdir(mode=0o700, exist_ok=True)
        self.autostart.mkdir(mode=0o700, exist_ok=True)

    def create_entry(self, content):
        self.prepare()
        self.entry.write_bytes(content)
        self.entry.chmod(0o600)

    def assert_rejected(self):
        for operation in (
            backend.linux_startup_enabled,
            lambda: backend.set_linux_startup(True),
            lambda: backend.set_linux_startup(False),
        ):
            with self.subTest(operation=operation):
                with self.assertRaises((RuntimeError, OSError)):
                    operation()

    def test_setup_legacy_roundtrip(self):
        import app
        self.create_entry(backend._entry_content(legacy=True))
        before = backend.setup_registration()
        self.assertEqual(app.change_registration(before, False), ())
        restored = app.change_registration((), True, restore=before)
        self.assertEqual(restored[0], before[0])
        self.assertEqual(self.entry.read_bytes(), before[0])

    def test_setup_entry_changed(self):
        self.create_entry(backend._entry_content())
        before = backend.setup_registration()
        self.entry.write_bytes(backend._entry_content(legacy=True))
        with self.assertRaises(RuntimeError):
            backend.set_linux_startup(False, previous=before)
        self.assertTrue(self.entry.is_file())

    def test_migration_displaced_entry_changed_before_rollback(self):
        self.create_entry(backend._entry_content(legacy=True))
        read = backend._read_entry

        def race(directory, *args):
            if args:
                (self.autostart / args[0]).write_bytes(b"edited")
                raise RuntimeError("concurrent edit")
            return read(directory)

        with patch.object(backend, "_read_entry", race):
            with self.assertRaises(RuntimeError):
                backend.migrate_linux_startup()
        self.assertEqual(self.entry.read_bytes(), backend._entry_content())
        saved, = self.autostart.glob(".datamanie-migrate-*")
        self.assertEqual(saved.read_bytes(), b"edited")

    def test_migration_active_entry_changed_before_rollback(self):
        legacy = backend._entry_content(legacy=True)
        self.create_entry(legacy)
        read = backend._read_entry

        def race(directory, *args):
            if args:
                self.entry.write_bytes(b"edited")
                raise RuntimeError("concurrent edit")
            return read(directory)

        with patch.object(backend, "_read_entry", race):
            with self.assertRaises(RuntimeError):
                backend.migrate_linux_startup()
        self.assertEqual(self.entry.read_bytes(), b"edited")
        saved, = self.autostart.glob(".datamanie-migrate-*")
        self.assertEqual(saved.read_bytes(), legacy)

    def test_migration_missing(self):
        self.assertFalse(backend.migrate_linux_startup())
        self.assertFalse(self.config.exists())

    def test_migration_legacy(self):
        legacy = backend._entry_content(legacy=True)
        self.assertNotIn(b"--autostart", legacy)
        self.create_entry(legacy)
        self.assertTrue(backend.linux_startup_enabled())
        backend.set_linux_startup(True)
        self.assertEqual(self.entry.read_bytes(), legacy)
        self.assertTrue(backend.migrate_linux_startup())
        current = self.entry.read_bytes()
        self.assertEqual(current, backend._entry_content())
        self.assertEqual(current.count(b'"--autostart"'), 1)
        self.assertEqual(current.replace(b' "--autostart"', b''), legacy)
        inode = self.entry.stat().st_ino
        self.assertFalse(backend.migrate_linux_startup())
        self.assertEqual(self.entry.stat().st_ino, inode)
        self.assertEqual(list(self.autostart.iterdir()), [self.entry])

    def test_migration_modified_preserved(self):
        content = backend._entry_content(legacy=True) + b"# custom\n"
        self.create_entry(content)
        self.assertFalse(backend.migrate_linux_startup())
        self.assertEqual(self.entry.read_bytes(), content)

    def test_migration_foreign_preserved(self):
        self.create_entry(b"foreign")
        with self.assertRaises(RuntimeError):
            backend.migrate_linux_startup()
        self.assertEqual(self.entry.read_bytes(), b"foreign")

    def test_migration_symlink(self):
        self.prepare()
        self.entry.symlink_to(self.root / "missing")
        with self.assertRaises(RuntimeError):
            backend.migrate_linux_startup()
        self.assertTrue(self.entry.is_symlink())

    def test_migration_io_failure(self):
        legacy = backend._entry_content(legacy=True)
        self.create_entry(legacy)
        for obj, name in ((os, 'fsync'), (backend, '_exchange_entries')):
            with patch.object(obj, name, side_effect=OSError):
                with self.assertRaises(OSError):
                    backend.migrate_linux_startup()
            self.assertEqual(self.entry.read_bytes(), legacy)
            self.assertEqual(list(self.autostart.iterdir()), [self.entry])

    def test_migration_exchange_race(self):
        self.create_entry(backend._entry_content(legacy=True))
        replacement = self.root / "replacement"
        replacement.write_bytes(b"foreign")
        exchange = backend._exchange_entries

        def race(directory, temporary):
            if replacement.exists():
                replacement.replace(self.entry)
            exchange(directory, temporary)

        with patch.object(backend, "_exchange_entries", race):
            with self.assertRaises(RuntimeError):
                backend.migrate_linux_startup()
        self.assertEqual(self.entry.read_bytes(), b"foreign")
        self.assertEqual(list(self.autostart.iterdir()), [self.entry])

    def test_missing_entry(self):
        self.assertFalse(backend.linux_startup_enabled())
        self.assertFalse(self.config.exists())

    def test_enable(self):
        backend.set_linux_startup(True)
        self.assertTrue(self.entry.is_file())
        self.assertTrue(backend.linux_startup_enabled())

    def test_disable(self):
        backend.set_linux_startup(True)
        backend.set_linux_startup(False)
        self.assertFalse(self.entry.exists())
        self.assertFalse(backend.linux_startup_enabled())

    def test_disable_missing(self):
        backend.set_linux_startup(False)
        self.assertFalse(self.config.exists())

    def test_enable_idempotent(self):
        backend.set_linux_startup(True)
        before = self.entry.stat()
        backend.set_linux_startup(True)
        after = self.entry.stat()
        self.assertEqual(before.st_ino, after.st_ino)
        self.assertEqual(before.st_mtime_ns, after.st_mtime_ns)

    def test_entry_permissions(self):
        backend.set_linux_startup(True)
        self.assertEqual(self.entry.stat().st_mode & 0o777, 0o600)
        self.assertEqual(self.entry.stat().st_nlink, 1)

    def test_entry_content(self):
        backend.set_linux_startup(True)
        content = self.entry.read_bytes()
        self.assertEqual(content, backend._entry_content())
        self.assertIn(b"[Desktop Entry]\n", content)
        self.assertIn(b"Type=Application\n", content)
        self.assertIn(b"Terminal=false\n", content)
        self.assertIn(b"Hidden=false\n", content)
        self.assertIn(backend.OWNER_MARKER.encode(), content)
        self.assertNotIn(b"--demo", content)
        self.assertNotIn(b"--visible-browser", content)

    def test_interpreter_identity(self):
        args = backend._launch_arguments()
        self.assertEqual(args[0], sys.executable)
        self.assertEqual(
            args[1:-1],
            ("-E", "-s", "-X", "utf8", "-u", "-B"),
        )
        self.assertEqual(
            Path(args[-1]),
            Path(backend.__file__).resolve().with_name("app.py"),
        )

    def test_frozen_launch(self):
        with patch.object(sys, "frozen", True, create=True):
            self.assertEqual(
                backend._launch_arguments(),
                (sys.executable,),
            )

    def test_missing_executable(self):
        with patch.object(
            sys, "executable", str(self.root / "missing")
        ):
            with self.assertRaises(RuntimeError):
                backend.set_linux_startup(True)

        self.assertFalse(self.entry.exists())

    def test_relative_executable(self):
        with patch.object(sys, "executable", "python"):
            with self.assertRaises(RuntimeError):
                backend.set_linux_startup(True)

        self.assertFalse(self.entry.exists())

    def test_relative_xdg_fallback(self):
        with patch.dict(os.environ, {
            "XDG_CONFIG_HOME": "relative",
        }):
            self.assertEqual(
                backend._config_home(),
                self.root / "home" / ".config",
            )

    def test_empty_xdg_fallback(self):
        with patch.dict(os.environ, {
            "XDG_CONFIG_HOME": "",
        }):
            self.assertEqual(
                backend._config_home(),
                self.root / "home" / ".config",
            )

    def test_foreign_entry_preserved(self):
        content = b"[Desktop Entry]\nName=Foreign\n"
        self.create_entry(content)
        self.assert_rejected()
        self.assertEqual(self.entry.read_bytes(), content)

    def test_modified_managed_entry(self):
        content = backend._entry_content().replace(
            b"Hidden=false", b"Hidden=true"
        )
        self.create_entry(content)

        with self.assertRaises(RuntimeError):
            backend.linux_startup_enabled()

        with self.assertRaises(RuntimeError):
            backend.set_linux_startup(True)

        self.assertEqual(self.entry.read_bytes(), content)

    def test_modified_active_entry_status(self):
        content = backend._entry_content().replace(
            b"Name=Datamanie Widget",
            b"Name=Modified Widget",
        )
        self.create_entry(content)

        with self.assertRaises(RuntimeError):
            backend.linux_startup_enabled()

        self.assertEqual(self.entry.read_bytes(), content)

    def test_modified_exec_entry_status(self):
        content = backend._entry_content().replace(
            b"Exec=", b"Exec=/unexpected "
        )
        self.create_entry(content)

        with self.assertRaises(RuntimeError):
            backend.linux_startup_enabled()

        with self.assertRaises(RuntimeError):
            backend.set_linux_startup(True)

        self.assertEqual(self.entry.read_bytes(), content)

    def test_modified_entry_explicit_recovery(self):
        content = backend._entry_content() + b"# External edit\n"
        self.create_entry(content)

        with self.assertRaises(RuntimeError):
            backend.linux_startup_enabled()

        backend.set_linux_startup(False)
        self.assertFalse(backend.linux_startup_enabled())

        backend.set_linux_startup(True)
        self.assertTrue(backend.linux_startup_enabled())
        self.assertEqual(
            self.entry.read_bytes(),
            backend._entry_content(),
        )

    def test_modified_managed_removal(self):
        self.create_entry(
            backend._entry_content().replace(
                b"Hidden=false", b"Hidden=true"
            )
        )
        backend.set_linux_startup(False)
        self.assertFalse(self.entry.exists())

    def test_entry_symlink(self):
        self.prepare()
        sentinel = self.root / "sentinel"
        sentinel.write_bytes(b"SENTINEL")
        self.entry.symlink_to(sentinel)
        self.assert_rejected()
        self.assertTrue(self.entry.is_symlink())
        self.assertEqual(sentinel.read_bytes(), b"SENTINEL")

    def test_dangling_entry_symlink(self):
        self.prepare()
        self.entry.symlink_to(self.root / "missing")
        self.assert_rejected()
        self.assertTrue(self.entry.is_symlink())

    def test_directory_collision(self):
        self.prepare()
        self.entry.mkdir(mode=0o700)

        with patch.object(
            backend, "_validate_entry",
            wraps=backend._validate_entry,
        ) as validator:
            self.assert_rejected()
            self.assertEqual(validator.call_count, 3)

        self.assertTrue(self.entry.is_dir())

    def test_fifo_collision(self):
        self.prepare()
        os.mkfifo(self.entry)
        self.assert_rejected()

    def test_unexpected_owner(self):
        info = self.root.stat()
        with patch.object(
            backend.os, "getuid",
            return_value=info.st_uid + 1,
        ):
            with self.assertRaises(RuntimeError):
                backend._validate_directory(info)

    def test_unexpected_entry_owner(self):
        backend.set_linux_startup(True)
        info = self.entry.stat()

        with patch.object(
            backend.os, "getuid",
            return_value=info.st_uid + 1,
        ):
            with self.assertRaises(RuntimeError):
                backend._validate_entry(info)

        self.assertTrue(self.entry.exists())

    def test_size_limit(self):
        self.create_entry(b"x" * 65537)
        self.assert_rejected()

    def test_group_writable_entry(self):
        backend.set_linux_startup(True)
        self.entry.chmod(0o660)
        self.assert_rejected()
        self.assertTrue(self.entry.exists())

    def test_world_writable_entry(self):
        backend.set_linux_startup(True)
        self.entry.chmod(0o666)
        self.assert_rejected()
        self.assertTrue(self.entry.exists())

    def test_hard_linked_entry(self):
        backend.set_linux_startup(True)
        original = self.entry.read_bytes()
        sentinel = self.root / "hardlink"
        os.link(self.entry, sentinel)

        self.assert_rejected()
        self.assertEqual(self.entry.read_bytes(), original)
        self.assertEqual(sentinel.read_bytes(), original)

    def test_group_writable_config(self):
        self.prepare()
        self.config.chmod(0o775)
        self.assert_rejected()
        self.assertFalse(self.entry.exists())

    def test_group_writable_autostart(self):
        self.prepare()
        self.autostart.chmod(0o775)
        self.assert_rejected()
        self.assertEqual(
            self.autostart.stat().st_mode & 0o777, 0o775
        )

    def test_world_writable_config(self):
        self.prepare()
        self.config.chmod(0o777)
        self.assert_rejected()

    def test_world_writable_autostart(self):
        self.prepare()
        self.autostart.chmod(0o777)
        self.assert_rejected()

    def test_config_symlink(self):
        sentinel = self.root / "sentinel"
        sentinel.mkdir()
        self.config.symlink_to(sentinel, target_is_directory=True)
        self.assert_rejected()
        self.assertEqual(list(sentinel.iterdir()), [])

    def test_autostart_symlink(self):
        self.config.mkdir(mode=0o700)
        sentinel = self.root / "sentinel"
        sentinel.mkdir(mode=0o700)
        self.autostart.symlink_to(
            sentinel, target_is_directory=True
        )

        with patch.object(
            backend.os, "open",
            wraps=backend.os.open,
        ) as opener:
            self.assert_rejected()

            attempts = [
                call for call in opener.call_args_list
                if call.args
                and call.args[0] == "autostart"
                and call.kwargs.get("dir_fd") is not None
                and call.args[1] & os.O_NOFOLLOW
                and call.args[1] & os.O_DIRECTORY
            ]

            self.assertEqual(len(attempts), 3)

        self.assertTrue(self.autostart.is_symlink())
        self.assertEqual(list(sentinel.iterdir()), [])

    def test_config_file_collision(self):
        self.config.write_bytes(b"SENTINEL")
        self.assert_rejected()
        self.assertEqual(self.config.read_bytes(), b"SENTINEL")

    def test_parent_traversal(self):
        with patch.dict(os.environ, {
            "XDG_CONFIG_HOME": str(self.root / ".." / "other"),
        }):
            self.assert_rejected()

    def test_untrusted_ancestor(self):
        parent = self.root / "untrusted"
        parent.mkdir()
        parent.chmod(0o777)

        with patch.dict(os.environ, {
            "XDG_CONFIG_HOME": str(parent / "config"),
        }):
            self.assert_rejected()

        self.assertFalse((parent / "config").exists())

    def test_system_collision(self):
        entry = self.system / "autostart" / backend.ENTRY_NAME
        entry.parent.mkdir(parents=True)
        entry.write_bytes(b"SYSTEM ENTRY")

        self.assert_rejected()
        self.assertEqual(entry.read_bytes(), b"SYSTEM ENTRY")
        self.assertFalse(self.entry.exists())

    def test_system_collision_preserves_user_entry(self):
        backend.set_linux_startup(True)
        original = self.entry.read_bytes()

        entry = self.system / "autostart" / backend.ENTRY_NAME
        entry.parent.mkdir(parents=True)
        entry.write_bytes(b"SYSTEM ENTRY")

        self.assert_rejected()
        self.assertEqual(self.entry.read_bytes(), original)
        self.assertEqual(entry.read_bytes(), b"SYSTEM ENTRY")

    def test_dangling_system_symlink(self):
        entry = self.system / "autostart" / backend.ENTRY_NAME
        entry.parent.mkdir(parents=True)
        entry.symlink_to(self.root / "missing")
        self.assert_rejected()
        self.assertTrue(entry.is_symlink())

    def test_multiple_system_directories(self):
        second = self.root / "second"
        entry = second / "autostart" / backend.ENTRY_NAME
        entry.parent.mkdir(parents=True)
        entry.write_bytes(b"SYSTEM ENTRY")

        with patch.dict(os.environ, {
            "XDG_CONFIG_DIRS": str(self.system) + ":" + str(second),
        }):
            self.assert_rejected()

    def test_relative_system_directory_ignored(self):
        with patch.dict(os.environ, {
            "XDG_CONFIG_DIRS": "relative:" + str(self.system),
        }):
            backend.set_linux_startup(True)
            self.assertTrue(backend.linux_startup_enabled())
            backend.set_linux_startup(False)

    def test_publish_failure_cleanup(self):
        with patch.object(
            backend.os, "link",
            side_effect=PermissionError("Synthetic failure"),
        ):
            with self.assertRaises(PermissionError):
                backend.set_linux_startup(True)

        self.assertFalse(self.entry.exists())
        self.assertEqual(list(self.autostart.iterdir()), [])

    def test_publish_collision(self):
        def collision(source, destination, **kwargs):
            self.entry.write_bytes(b"COLLISION")
            raise FileExistsError("Synthetic collision")

        with patch.object(
            backend.os, "link", side_effect=collision
        ):
            with self.assertRaises(FileExistsError):
                backend.set_linux_startup(True)

        self.assertEqual(self.entry.read_bytes(), b"COLLISION")
        self.assertEqual(
            list(self.autostart.iterdir()), [self.entry]
        )

    def test_replacement_before_removal(self):
        backend.set_linux_startup(True)
        original_read = backend._read_entry
        calls = 0

        def replace(directory):
            nonlocal calls
            calls += 1

            if calls == 2:
                self.entry.unlink()
                self.entry.write_bytes(b"FOREIGN REPLACEMENT")
                self.entry.chmod(0o600)

            return original_read(directory)

        with patch.object(
            backend, "_read_entry", side_effect=replace
        ):
            with self.assertRaises(RuntimeError) as caught:
                backend.set_linux_startup(False)

        self.assertEqual(calls, 2)
        self.assertEqual(
            str(caught.exception), "Malformed autostart entry"
        )
        self.assertEqual(
            self.entry.read_bytes(), b"FOREIGN REPLACEMENT"
        )

    def test_identical_content_replacement_before_removal(self):
        backend.set_linux_startup(True)
        original_read = backend._read_entry
        content = self.entry.read_bytes()
        original_info = self.entry.stat()
        replacement = self.entry.with_name("synthetic-replacement")
        replacement.write_bytes(content)
        replacement.chmod(0o600)
        replacement_info = replacement.stat()

        self.assertNotEqual(
            (original_info.st_dev, original_info.st_ino),
            (replacement_info.st_dev, replacement_info.st_ino),
        )

        calls = 0

        def replace(directory):
            nonlocal calls
            calls += 1

            if calls == 2:
                replacement.replace(self.entry)

            return original_read(directory)

        with patch.object(
            backend, "_read_entry", side_effect=replace
        ):
            with self.assertRaises(RuntimeError) as caught:
                backend.set_linux_startup(False)

        self.assertEqual(calls, 2)
        self.assertEqual(
            str(caught.exception),
            "Autostart entry changed before removal",
        )
        self.assertEqual(self.entry.read_bytes(), content)
        current = self.entry.stat()
        self.assertEqual(
            (current.st_dev, current.st_ino),
            (replacement_info.st_dev, replacement_info.st_ino),
        )
        self.assertFalse(replacement.exists())

    def test_directory_descriptor_pinning(self):
        self.prepare()
        descriptor = backend._open_directory(self.autostart)

        try:
            moved = self.root / "moved"
            self.autostart.rename(moved)
            self.autostart.mkdir()

            info = os.fstat(descriptor)
            self.assertEqual(info.st_ino, moved.stat().st_ino)
            self.assertNotEqual(
                info.st_ino, self.autostart.stat().st_ino
            )
        finally:
            os.close(descriptor)

    def test_descriptor_cleanup_success(self):
        before = len(os.listdir("/proc/self/fd"))

        for _ in range(10):
            backend.set_linux_startup(True)
            backend.linux_startup_enabled()
            backend.set_linux_startup(False)

        self.assertEqual(
            len(os.listdir("/proc/self/fd")), before
        )

    def test_descriptor_cleanup_failure(self):
        self.create_entry(b"FOREIGN")
        before = len(os.listdir("/proc/self/fd"))

        for _ in range(10):
            self.assert_rejected()

        self.assertEqual(
            len(os.listdir("/proc/self/fd")), before
        )

    def test_descriptor_cleanup_missing_directory(self):
        before = len(os.listdir("/proc/self/fd"))

        for _ in range(10):
            self.assertFalse(backend.linux_startup_enabled())

        self.assertEqual(
            len(os.listdir("/proc/self/fd")), before
        )



@unittest.skipUnless(
    sys.platform == "linux", "Native Linux collision policy"
)
class CollisionLookupTests(unittest.TestCase):
    """Verify that uncertain system entry state blocks user changes."""

    def setUp(self):
        import errno

        self.errno = errno

        environment = patch.dict(os.environ, {
            "XDG_CONFIG_DIRS": "/synthetic-system-config",
        })

        environment.start()
        self.addCleanup(environment.stop)

        self.path = (
            Path("/synthetic-system-config")
            / "autostart"
            / backend.ENTRY_NAME
        )

    def check_error(self, error):
        with patch.object(
            backend.os, "lstat",
            side_effect=error,
        ) as lookup:
            with self.assertRaises(type(error)) as caught:
                backend._check_system_collisions()

            self.assertIs(caught.exception, error)
            lookup.assert_called_once_with(self.path)

    def test_missing_entry(self):
        with patch.object(
            backend.os, "lstat",
            side_effect=FileNotFoundError(
                self.errno.ENOENT, "Synthetic absence"
            ),
        ) as lookup:
            backend._check_system_collisions()
            lookup.assert_called_once_with(self.path)

    def test_permission_error(self):
        self.check_error(
            PermissionError(
                self.errno.EACCES, "Synthetic denial"
            )
        )

    def test_io_error(self):
        self.check_error(
            OSError(self.errno.EIO, "Synthetic I/O failure")
        )

    def test_not_directory(self):
        self.check_error(
            NotADirectoryError(
                self.errno.ENOTDIR, "Synthetic malformed path"
            )
        )

    def test_symlink_loop(self):
        self.check_error(
            OSError(
                self.errno.ELOOP, "Synthetic symlink loop"
            )
        )

    def test_existing_entry(self):
        with patch.object(
            backend.os, "lstat",
            return_value=object(),
        ) as lookup:
            with self.assertRaisesRegex(
                RuntimeError, "System autostart entry collision"
            ):
                backend._check_system_collisions()

            lookup.assert_called_once_with(self.path)

    def test_multiple_system_directories(self):
        with patch.dict(os.environ, {
            "XDG_CONFIG_DIRS":
                "relative:/synthetic-first:/synthetic-second",
        }):
            with patch.object(
                backend.os, "lstat",
                side_effect=[
                    FileNotFoundError(
                        self.errno.ENOENT, "Absent"
                    ),
                    object(),
                ],
            ) as lookup:
                with self.assertRaisesRegex(
                    RuntimeError,
                    "System autostart entry collision",
                ):
                    backend._check_system_collisions()

                self.assertEqual(
                    [call.args[0] for call in lookup.call_args_list],
                    [
                        Path("/synthetic-first")
                        / "autostart" / backend.ENTRY_NAME,
                        Path("/synthetic-second")
                        / "autostart" / backend.ENTRY_NAME,
                    ],
                )

    def test_lookup_failure_blocks_all_operations(self):
        canonical = backend._entry_content()

        for operation in (
            backend.linux_startup_enabled,
            lambda: backend.set_linux_startup(True),
            lambda: backend.set_linux_startup(False),
        ):
            with self.subTest(operation=operation):
                denial = PermissionError(
                    self.errno.EACCES, "Synthetic denial"
                )

                with patch.object(
                    backend, "_entry_content", return_value=canonical
                ):
                    with patch.object(
                        backend.os, "lstat", side_effect=denial
                    ) as lookup:
                        with patch.object(
                            backend, "_open_directory",
                            side_effect=AssertionError(
                                "Unexpected user directory access"
                            ),
                        ) as opener:
                            with self.assertRaises(PermissionError) as caught:
                                operation()

                            self.assertIs(caught.exception, denial)
                            lookup.assert_called_once_with(self.path)
                            opener.assert_not_called()




@unittest.skipUnless(
    sys.platform == "linux", "Native Linux managed entry policy"
)
class ManagedIdentityTests(unittest.TestCase):
    """Verify managed entry identity and exact rejection reasons."""

    def setUp(self):
        self.canonical = backend._entry_content()
        self.marker = backend.OWNER_MARKER.encode("utf-8")

    def accepted(self, content):
        self.assertIsNone(
            backend._validate_managed_content(content)
        )

    def rejected(self, content, reason):
        with self.assertRaises(RuntimeError) as caught:
            backend._validate_managed_content(content)

        self.assertEqual(str(caught.exception), reason)

    def test_canonical(self):
        self.accepted(self.canonical)

    def test_modified_hidden(self):
        self.accepted(self.canonical.replace(
            b"Hidden=false", b"Hidden=true"
        ))

    def test_modified_exec(self):
        lines = [
            b'Exec="/synthetic/old-installation"'
            if line.startswith(b"Exec=") else line
            for line in self.canonical.splitlines()
        ]
        self.accepted(b"\n".join(lines) + b"\n")

    def test_crlf(self):
        self.accepted(
            self.canonical.replace(b"\n", b"\r\n")
        )

    def test_comments(self):
        self.accepted(b"# Comment\n" + self.canonical)

    def test_missing_marker(self):
        self.rejected(
            self.canonical.replace(self.marker, b""),
            "Unmanaged autostart entry",
        )

    def test_duplicate_marker(self):
        self.rejected(
            self.canonical + self.marker + b"\n",
            "Ambiguous autostart entry identity",
        )

    def test_false_marker(self):
        self.rejected(
            self.canonical.replace(
                self.marker, b"X-DatamanieWidget-Managed=false"
            ),
            "Unmanaged autostart entry",
        )

    def test_marker_in_comment(self):
        self.rejected(
            self.canonical.replace(
                self.marker, b"# " + self.marker
            ),
            "Unmanaged autostart entry",
        )

    def test_marker_outside_main_group(self):
        content = self.canonical.replace(self.marker, b"")
        self.rejected(
            content + b"\n[Other Group]\n" + self.marker + b"\n",
            "Misplaced autostart ownership marker",
        )

    def test_marker_before_group(self):
        content = self.canonical.replace(self.marker, b"")
        self.rejected(
            self.marker + b"\n" + content,
            "Malformed autostart entry",
        )

    def test_marker_only(self):
        self.rejected(
            self.marker + b"\n",
            "Malformed autostart entry",
        )

    def test_duplicate_main_group(self):
        self.rejected(
            self.canonical + b"[Desktop Entry]\n",
            "Ambiguous autostart entry group",
        )

    def test_missing_main_group(self):
        self.rejected(
            self.canonical.replace(
                b"[Desktop Entry]", b"[Other Group]"
            ),
            "Misplaced autostart ownership marker",
        )

    def test_wrong_type(self):
        self.rejected(
            self.canonical.replace(
                b"Type=Application", b"Type=Link"
            ),
            "Unmanaged autostart entry",
        )

    def test_duplicate_type(self):
        self.rejected(
            self.canonical + b"Type=Application\n",
            "Ambiguous autostart entry identity",
        )

    def test_missing_type(self):
        self.rejected(
            self.canonical.replace(b"Type=Application", b""),
            "Unmanaged autostart entry",
        )

    def test_wrong_name(self):
        self.rejected(
            self.canonical.replace(
                b"Name=Datamanie Widget", b"Name=Foreign"
            ),
            "Unmanaged autostart entry",
        )

    def test_duplicate_name(self):
        self.rejected(
            self.canonical + b"Name=Datamanie Widget\n",
            "Ambiguous autostart entry identity",
        )

    def test_missing_name(self):
        self.rejected(
            self.canonical.replace(b"Name=Datamanie Widget", b""),
            "Unmanaged autostart entry",
        )

    def test_invalid_utf8(self):
        self.rejected(
            self.canonical + b"# \xff\n",
            "Invalid autostart entry encoding",
        )

    def test_nul_character(self):
        self.rejected(
            self.canonical + b"# \x00\n",
            "Invalid autostart entry control character",
        )

    def test_malformed_line(self):
        self.rejected(
            self.canonical + b"malformed\n",
            "Malformed autostart entry",
        )

    def test_whitespace_key(self):
        self.rejected(
            self.canonical.replace(self.marker, b" " + self.marker),
            "Malformed autostart entry key",
        )


@unittest.skipUnless(
    sys.platform == "linux", "Native Linux managed file lifecycle"
)
class ManagedFileLifecycleTests(unittest.TestCase):
    """Verify managed entry operations in isolated directories."""

    def setUp(self):
        temporary = tempfile.TemporaryDirectory(
            prefix="datamanie-managed-identity-",
            dir=Path.home(),
        )
        self.addCleanup(temporary.cleanup)

        self.root = Path(temporary.name)
        self.config = self.root / "config"
        self.system = self.root / "system"
        self.directory = self.config / "autostart"
        self.entry = self.directory / backend.ENTRY_NAME

        self.config.mkdir(mode=0o700)
        self.system.mkdir(mode=0o700)
        self.directory.mkdir(mode=0o700)

        environment = patch.dict(os.environ, {
            "HOME": str(self.root),
            "XDG_CONFIG_HOME": str(self.config),
            "XDG_CONFIG_DIRS": str(self.system),
        })

        environment.start()
        self.addCleanup(environment.stop)

        self.assertEqual(
            backend._entry_path(), self.entry
        )

        self.canonical = backend._entry_content()
        self.marker = backend.OWNER_MARKER.encode("utf-8")

    def write_entry(self, content):
        with self.entry.open("xb") as handle:
            handle.write(content)

        self.entry.chmod(0o600)

    def snapshot(self):
        info = self.entry.lstat()

        return (
            self.entry.read_bytes(),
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

    def assert_preserved(self, content, reason):
        self.write_entry(content)
        before = self.snapshot()

        for operation in (
            backend.linux_startup_enabled,
            lambda: backend.set_linux_startup(True),
            lambda: backend.set_linux_startup(False),
        ):
            with self.subTest(operation=operation):
                with self.assertRaises(RuntimeError) as caught:
                    operation()

                self.assertEqual(str(caught.exception), reason)
                self.assertEqual(self.snapshot(), before)

                self.assertEqual(
                    list(self.directory.iterdir()),
                    [self.entry],
                )

    def assert_recoverable(self, content):
        self.assertNotEqual(content, self.canonical)
        self.write_entry(content)
        before = self.snapshot()

        with self.assertRaisesRegex(
            RuntimeError,
            "^Managed autostart entry differs from expected content$",
        ):
            backend.linux_startup_enabled()

        self.assertEqual(self.snapshot(), before)

        with self.assertRaisesRegex(
            RuntimeError,
            "^Existing managed entry differs; disable it before enabling$",
        ):
            backend.set_linux_startup(True)

        self.assertEqual(self.snapshot(), before)

        backend.set_linux_startup(False)

        self.assertFalse(self.entry.exists())
        self.assertEqual(list(self.directory.iterdir()), [])
        self.assertIs(backend.linux_startup_enabled(), False)

        backend.set_linux_startup(True)

        self.assertEqual(
            self.entry.read_bytes(), self.canonical
        )
        self.assertIs(backend.linux_startup_enabled(), True)

        backend.set_linux_startup(False)

        self.assertEqual(list(self.directory.iterdir()), [])

    def test_canonical_lifecycle(self):
        self.assertIs(backend.linux_startup_enabled(), False)

        backend.set_linux_startup(True)

        self.assertEqual(
            self.entry.read_bytes(), self.canonical
        )
        self.assertIs(backend.linux_startup_enabled(), True)

        before = self.snapshot()

        backend.set_linux_startup(True)

        self.assertEqual(self.snapshot(), before)

        backend.set_linux_startup(False)

        self.assertFalse(self.entry.exists())
        self.assertIs(backend.linux_startup_enabled(), False)

        backend.set_linux_startup(False)

        self.assertEqual(list(self.directory.iterdir()), [])

    def test_modified_hidden_recovery(self):
        self.assert_recoverable(
            self.canonical.replace(
                b"Hidden=false", b"Hidden=true"
            )
        )

    def test_modified_exec_recovery(self):
        lines = [
            b'Exec="/synthetic/old-installation"'
            if line.startswith(b"Exec=") else line
            for line in self.canonical.splitlines()
        ]

        self.assert_recoverable(
            b"\n".join(lines) + b"\n"
        )

    def test_crlf_recovery(self):
        self.assert_recoverable(
            self.canonical.replace(b"\n", b"\r\n")
        )

    def test_comment_recovery(self):
        self.assert_recoverable(
            b"# Synthetic comment\n" + self.canonical
        )

    def test_missing_marker_preserved(self):
        self.assert_preserved(
            self.canonical.replace(self.marker, b""),
            "Unmanaged autostart entry",
        )

    def test_duplicate_marker_preserved(self):
        self.assert_preserved(
            self.canonical + self.marker + b"\n",
            "Ambiguous autostart entry identity",
        )

    def test_false_marker_preserved(self):
        self.assert_preserved(
            self.canonical.replace(
                self.marker,
                b"X-DatamanieWidget-Managed=false",
            ),
            "Unmanaged autostart entry",
        )

    def test_commented_marker_preserved(self):
        self.assert_preserved(
            self.canonical.replace(
                self.marker, b"# " + self.marker
            ),
            "Unmanaged autostart entry",
        )

    def test_misplaced_marker_preserved(self):
        content = self.canonical.replace(self.marker, b"")

        self.assert_preserved(
            content + b"\n[Other Group]\n"
            + self.marker + b"\n",
            "Misplaced autostart ownership marker",
        )

    def test_marker_only_preserved(self):
        self.assert_preserved(
            self.marker + b"\n",
            "Malformed autostart entry",
        )

    def test_duplicate_group_preserved(self):
        self.assert_preserved(
            self.canonical + b"[Desktop Entry]\n",
            "Ambiguous autostart entry group",
        )

    def test_foreign_name_preserved(self):
        self.assert_preserved(
            self.canonical.replace(
                b"Name=Datamanie Widget",
                b"Name=Foreign Application",
            ),
            "Unmanaged autostart entry",
        )

    def test_duplicate_name_preserved(self):
        self.assert_preserved(
            self.canonical + b"Name=Datamanie Widget\n",
            "Ambiguous autostart entry identity",
        )

    def test_foreign_type_preserved(self):
        self.assert_preserved(
            self.canonical.replace(
                b"Type=Application", b"Type=Link"
            ),
            "Unmanaged autostart entry",
        )

    def test_duplicate_type_preserved(self):
        self.assert_preserved(
            self.canonical + b"Type=Application\n",
            "Ambiguous autostart entry identity",
        )

    def test_invalid_utf8_preserved(self):
        self.assert_preserved(
            self.canonical + b"# \xff\n",
            "Invalid autostart entry encoding",
        )

    def test_nul_character_preserved(self):
        self.assert_preserved(
            self.canonical + b"# \x00\n",
            "Invalid autostart entry control character",
        )

    def test_malformed_line_preserved(self):
        self.assert_preserved(
            self.canonical + b"malformed\n",
            "Malformed autostart entry",
        )

    def test_whitespace_key_preserved(self):
        self.assert_preserved(
            self.canonical.replace(
                self.marker, b" " + self.marker
            ),
            "Malformed autostart entry key",
        )


if __name__ == "__main__":
    unittest.main()
