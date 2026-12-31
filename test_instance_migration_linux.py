"""Regression tests for native Linux legacy profile migration."""

import os
import stat
import sys
import tempfile
import unittest
from contextlib import ExitStack
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch


@unittest.skipUnless(
    sys.platform == "linux",
    "Native Linux profile migration",
)
class ProfileMigrationTests(unittest.TestCase):

    def setUp(self):
        if os.getuid() == 0:
            self.skipTest("Unprivileged Linux user required")

        import instance_linux

        self.backend = instance_linux
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)

        self.base = Path(self.stack.enter_context(
            tempfile.TemporaryDirectory(
                prefix="datamanie-migration-test-"
            )
        ))

        self.runtime = self.base / "runtime"
        self.runtime.mkdir(mode=0o700)

        self.root = self.base / "profile"
        self.root.mkdir(mode=0o700)

        self.sentinel = self.root / "settings.json"
        self.sentinel.write_bytes(b'{"synthetic": true}\n')
        self.sentinel.chmod(0o640)

        self.sentinel_before = self.metadata(self.sentinel)
        self.content_before = self.sentinel.read_bytes()

        self.runtime_lock = (
            self.runtime / "datamanie-widget.instance.lock"
        )
        self.legacy_lock = self.root / "instance.lock"

        self.stack.enter_context(patch.dict(
            os.environ,
            {"XDG_RUNTIME_DIR": str(self.runtime)},
        ))

        # Use deterministic account records while retaining real
        # ownership, filesystem permissions and advisory locks.
        self.account = SimpleNamespace(
            pw_name="synthetic-owner",
            pw_uid=os.getuid(),
            pw_gid=os.getgid(),
        )

        self.group = SimpleNamespace(
            gr_name=self.account.pw_name,
            gr_gid=os.getgid(),
            gr_mem=[],
        )

        self.stack.enter_context(patch.object(
            self.backend.pwd,
            "getpwuid",
            return_value=self.account,
        ))

        self.stack.enter_context(patch.object(
            self.backend.pwd,
            "getpwall",
            return_value=[self.account],
        ))

        self.stack.enter_context(patch.object(
            self.backend.grp,
            "getgrgid",
            return_value=self.group,
        ))

    @staticmethod
    def metadata(path):
        info = path.lstat()
        return (
            info.st_dev, info.st_ino,
            info.st_uid, info.st_gid, info.st_mode,
            info.st_mtime_ns, info.st_ctime_ns,
        )

    @staticmethod
    def mode(path):
        return stat.S_IMODE(path.lstat().st_mode)

    def acquire(self, root=None, demo=False):
        release = self.backend.acquire_linux_instance(
            self.root if root is None else root,
            demo=demo,
        )
        self.assertIsNotNone(release)
        self.addCleanup(release)
        return release

    def assert_content_preserved(self):
        self.assertEqual(
            self.sentinel.read_bytes(),
            self.content_before,
        )
        self.assertEqual(
            self.metadata(self.sentinel),
            self.sentinel_before,
        )

    def assert_runtime_released(self):
        import fcntl

        fd = os.open(
            self.runtime_lock,
            os.O_RDWR | os.O_NOFOLLOW | os.O_CLOEXEC,
        )
        try:
            fcntl.flock(
                fd, fcntl.LOCK_EX | fcntl.LOCK_NB
            )
        finally:
            os.close(fd)

    def assert_migration(self, mode):
        self.root.chmod(mode)
        before = self.root.stat()

        release = self.acquire()
        after = self.root.stat()

        self.assertEqual(self.mode(self.root), 0o700)
        self.assertEqual(
            (before.st_dev, before.st_ino),
            (after.st_dev, after.st_ino),
        )
        self.assertEqual(before.st_uid, after.st_uid)
        self.assertEqual(before.st_gid, after.st_gid)
        self.assertEqual(self.mode(self.legacy_lock), 0o600)
        self.assertEqual(self.mode(self.runtime_lock), 0o600)

        self.assert_content_preserved()
        release()

    def assert_rejected(self, mode):
        self.root.chmod(mode)
        before = self.metadata(self.root)

        with self.assertRaises((OSError, RuntimeError)):
            self.backend.acquire_linux_instance(self.root)

        self.assertEqual(self.metadata(self.root), before)
        self.assertFalse(self.legacy_lock.exists())
        self.assert_content_preserved()
        self.assert_runtime_released()

        self.root.chmod(0o700)
        self.acquire()

    def assert_group_rejected(self, replacement):
        self.root.chmod(0o775)
        before = self.metadata(self.root)

        with replacement:
            with self.assertRaisesRegex(
                RuntimeError,
                "^Legacy profile group is not private$",
            ):
                self.backend.acquire_linux_instance(self.root)

        self.assertEqual(self.metadata(self.root), before)
        self.assertFalse(self.legacy_lock.exists())
        self.assert_content_preserved()
        self.assert_runtime_released()

        self.acquire()
        self.assertEqual(self.mode(self.root), 0o700)
        self.assert_content_preserved()

    # Supported historical modes are restricted without replacing
    # the directory or rewriting its existing contents.
    def test_01_migrate_0775(self):
        self.assert_migration(0o775)

    def test_02_migrate_0770(self):
        self.assert_migration(0o770)

    # Existing accepted permissions retain their original behavior.
    def test_03_preserve_0700(self):
        self.acquire()
        self.assertEqual(self.mode(self.root), 0o700)
        self.assert_content_preserved()

    def test_04_preserve_0755(self):
        self.root.chmod(0o755)
        self.acquire()
        self.assertEqual(self.mode(self.root), 0o755)
        self.assert_content_preserved()

    # Migration is deliberately limited to known legacy modes.
    def test_05_reject_0777(self):
        self.assert_rejected(0o777)

    def test_06_reject_0702(self):
        self.assert_rejected(0o702)

    def test_07_reject_0730(self):
        self.assert_rejected(0o730)

    def test_08_reject_special_mode(self):
        self.assert_rejected(0o1775)

    # Explicit membership and primary-GID sharing are independent
    # reasons to reject automatic permission migration.
    def test_09_reject_shared_group_members(self):
        shared = SimpleNamespace(
            gr_name=self.group.gr_name,
            gr_gid=self.group.gr_gid,
            gr_mem=[
                self.account.pw_name,
                "synthetic-other-user",
            ],
        )

        self.assert_group_rejected(patch.object(
            self.backend.grp,
            "getgrgid",
            return_value=shared,
        ))

    def test_10_reject_shared_primary_group(self):
        other = SimpleNamespace(
            pw_name="synthetic-other-user",
            pw_uid=os.getuid() + 1,
            pw_gid=self.account.pw_gid,
        )

        self.assert_group_rejected(patch.object(
            self.backend.pwd,
            "getpwall",
            return_value=[self.account, other],
        ))

    def test_11_reject_group_name_mismatch(self):
        different = SimpleNamespace(
            gr_name="synthetic-shared-group",
            gr_gid=self.group.gr_gid,
            gr_mem=[],
        )

        self.assert_group_rejected(patch.object(
            self.backend.grp,
            "getgrgid",
            return_value=different,
        ))

    # Simulate foreign ownership without requiring root privileges.
    def test_12_reject_foreign_owner(self):
        self.root.chmod(0o775)

        fd = os.open(
            self.root,
            os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW,
        )
        try:
            fields = list(os.fstat(fd))
            fields[4] = os.getuid() + 1
            foreign = os.stat_result(fields)

            with patch.object(
                self.backend.os,
                "fstat",
                return_value=foreign,
            ):
                with self.assertRaises(RuntimeError):
                    self.backend._prepare_profile_directory(
                        fd, self.root
                    )
        finally:
            os.close(fd)

        self.assertEqual(self.mode(self.root), 0o775)
        self.assert_content_preserved()

    # Runtime directories never participate in legacy migration.
    def test_13_reject_runtime_migration(self):
        self.runtime.chmod(0o775)

        with self.assertRaises(RuntimeError):
            self.backend.acquire_linux_instance(self.root)

        self.assertEqual(self.mode(self.runtime), 0o775)
        self.assertFalse(self.runtime_lock.exists())
        self.assertFalse(self.legacy_lock.exists())

        self.runtime.chmod(0o700)
        self.acquire()

    # Reject static symbolic-link aliases before profile creation.
    def test_14_reject_profile_symlink(self):
        self.root.chmod(0o775)
        alias = self.base / "alias"
        alias.symlink_to(
            self.root, target_is_directory=True
        )

        with self.assertRaises((OSError, RuntimeError)):
            self.backend.acquire_linux_instance(alias)

        self.assertEqual(self.mode(self.root), 0o775)
        self.assertFalse(self.legacy_lock.exists())
        self.assert_content_preserved()
        self.assert_runtime_released()

    def test_15_reject_symlink_ancestor_before_creation(self):
        target = self.base / "target"
        target.mkdir(mode=0o700)

        alias = self.base / "ancestor"
        alias.symlink_to(
            target, target_is_directory=True
        )

        with self.assertRaises((OSError, RuntimeError)):
            self.backend.acquire_linux_instance(
                alias / "new-profile"
            )

        self.assertFalse(
            (target / "new-profile").exists()
        )
        self.assert_runtime_released()
        self.acquire()

    # A failed or ineffective permission change must not permit
    # subsequent profile lock acquisition.
    def test_16_fchmod_failure(self):
        self.root.chmod(0o775)

        with patch.object(
            self.backend.os,
            "fchmod",
            side_effect=PermissionError("synthetic"),
        ):
            with self.assertRaises(PermissionError):
                self.backend.acquire_linux_instance(self.root)

        self.assertEqual(self.mode(self.root), 0o775)
        self.assertFalse(self.legacy_lock.exists())
        self.assert_content_preserved()
        self.assert_runtime_released()
        self.acquire()

    def test_17_fchmod_no_effect(self):
        self.root.chmod(0o775)

        with patch.object(
            self.backend.os,
            "fchmod",
            return_value=None,
        ):
            with self.assertRaises(RuntimeError):
                self.backend.acquire_linux_instance(self.root)

        self.assertEqual(self.mode(self.root), 0o775)
        self.assertFalse(self.legacy_lock.exists())
        self.assert_content_preserved()
        self.assert_runtime_released()
        self.acquire()

    # A descriptor and its expected pathname must identify
    # the same directory before permissions are modified.
    def test_18_directory_identity_mismatch(self):
        self.root.chmod(0o775)

        fd = os.open(
            self.root,
            os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW,
        )

        other = self.base / "other"
        other.mkdir(mode=0o775)
        other.chmod(0o775)

        try:
            with self.assertRaises(RuntimeError):
                self.backend._prepare_profile_directory(
                    fd, other
                )
        finally:
            os.close(fd)

        self.assertEqual(self.mode(self.root), 0o775)
        self.assertEqual(self.mode(other), 0o775)
        self.assert_content_preserved()

    # Document the ordering limitation: migration precedes the
    # legacy lock, but never precedes the external runtime lock.
    def test_19_busy_legacy_lock(self):
        import fcntl

        self.root.chmod(0o775)
        fd = os.open(
            self.legacy_lock,
            os.O_CREAT | os.O_RDWR,
            0o600,
        )

        try:
            fcntl.flock(
                fd, fcntl.LOCK_EX | fcntl.LOCK_NB
            )

            self.assertIsNone(
                self.backend.acquire_linux_instance(self.root)
            )

            self.assertEqual(self.mode(self.root), 0o700)
            self.assert_content_preserved()
            self.assert_runtime_released()
        finally:
            os.close(fd)

        self.acquire()

    def test_20_busy_runtime_prevents_migration(self):
        release = self.acquire()
        self.root.chmod(0o775)

        self.assertIsNone(
            self.backend.acquire_linux_instance(self.root)
        )
        self.assertEqual(self.mode(self.root), 0o775)

        release()
        self.acquire()
        self.assertEqual(self.mode(self.root), 0o700)

    # Repeated acquisitions must not rewrite migrated permissions.
    def test_21_migration_is_idempotent(self):
        self.root.chmod(0o775)

        release = self.acquire()
        release()

        before = self.metadata(self.root)

        with patch.object(
            self.backend.os,
            "fchmod",
            wraps=os.fchmod,
        ) as chmod:
            release = self.acquire()
            release()
            chmod.assert_not_called()

        self.assertEqual(self.metadata(self.root), before)
        self.assert_content_preserved()

    # Repeated migrations and repeated release calls must not
    # leak file descriptors.
    def test_22_descriptor_balance(self):
        before = len(os.listdir("/proc/self/fd"))

        for _ in range(50):
            self.root.chmod(0o775)

            release = self.backend.acquire_linux_instance(
                self.root
            )
            self.assertIsNotNone(release)
            release()
            release()

            self.assertEqual(self.mode(self.root), 0o700)

        self.assertEqual(
            len(os.listdir("/proc/self/fd")), before
        )

    def test_23_new_profile_creation(self):
        new = self.base / "new-profile"
        self.acquire(root=new)

        self.assertEqual(self.mode(new), 0o700)
        self.assertEqual(
            self.mode(new / "instance.lock"), 0o600
        )

    # Demo mode uses a separate shared runtime lock.
    def test_24_demo_isolation(self):
        self.root.chmod(0o775)
        self.acquire(demo=True)

        demo_lock = self.runtime / "datamanie-widget.demo.instance.lock"

        self.assertEqual(self.mode(self.root), 0o700)
        self.assertEqual(self.mode(demo_lock), 0o600)
        self.assertEqual(self.mode(self.legacy_lock), 0o600)
        self.assertFalse(self.runtime_lock.exists())
        self.assert_content_preserved()

    def test_25_demo_cross_process_contention(self):
        import subprocess

        self.acquire(demo=True)
        other = self.base / "other-demo"

        child = (
            "import sys; "
            "from pathlib import Path; "
            "from instance_linux import acquire_linux_instance; "
            "release = acquire_linux_instance(Path(sys.argv[1]), demo=True); "
            "sys.exit(0 if release is None else 1)"
        )

        result = subprocess.run(
            [sys.executable, "-B", "-c", child, str(other)],
            cwd=Path(__file__).resolve().parent,
            capture_output=True,
            text=True,
            timeout=15,
        )

        self.assertEqual(
            result.returncode, 0,
            result.stdout + result.stderr,
        )
        self.assertFalse(other.exists())
        self.assert_content_preserved()

    def test_26_live_and_demo_coexist(self):
        self.acquire()
        demo_root = self.base / "demo-profile"
        self.acquire(root=demo_root, demo=True)

        self.assertTrue(self.runtime_lock.is_file())
        self.assertTrue(
            (self.runtime / "datamanie-widget.demo.instance.lock").is_file()
        )
        self.assertTrue((demo_root / "instance.lock").is_file())
        self.assert_content_preserved()

    def test_27_demo_reacquire_after_process_exit(self):
        import subprocess

        child = (
            "import sys; "
            "from pathlib import Path; "
            "from instance_linux import acquire_linux_instance; "
            "release = acquire_linux_instance(Path(sys.argv[1]), demo=True); "
            "sys.exit(1 if release is None else 0)"
        )

        result = subprocess.run(
            [sys.executable, "-B", "-c", child,
             str(self.base / "child-demo")],
            cwd=Path(__file__).resolve().parent,
            capture_output=True,
            text=True,
            timeout=15,
        )

        self.assertEqual(
            result.returncode, 0,
            result.stdout + result.stderr,
        )
        self.acquire(demo=True)

    def test_28_demo_missing_runtime_rejected(self):
        os.environ.pop("XDG_RUNTIME_DIR", None)
        other = self.base / "new-demo"

        with self.assertRaisesRegex(
            RuntimeError, "XDG_RUNTIME_DIR is unavailable"
        ):
            self.backend.acquire_linux_instance(other, demo=True)

        self.assertFalse(other.exists())

    def test_29_demo_unsafe_runtime_rejected(self):
        self.runtime.chmod(0o775)
        other = self.base / "new-demo"

        with self.assertRaises(RuntimeError):
            self.backend.acquire_linux_instance(other, demo=True)

        self.assertFalse(other.exists())
        self.assertEqual(self.mode(self.runtime), 0o775)
        self.assertFalse(
            (self.runtime / "datamanie-widget.demo.instance.lock").exists()
        )

    def test_30_demo_profile_failure_releases_runtime(self):
        self.root.chmod(0o777)

        with self.assertRaises(RuntimeError):
            self.backend.acquire_linux_instance(self.root, demo=True)

        self.assertFalse(self.legacy_lock.exists())
        self.assertEqual(self.mode(self.root), 0o777)
        self.assert_content_preserved()

        self.acquire(root=self.base / "other-demo", demo=True)

    def test_31_demo_descriptor_balance(self):
        before = len(os.listdir("/proc/self/fd"))

        for _ in range(50):
            release = self.backend.acquire_linux_instance(
                self.root, demo=True
            )
            self.assertIsNotNone(release)
            release()
            release()

        self.assertEqual(
            len(os.listdir("/proc/self/fd")), before
        )
        self.assert_content_preserved()


if __name__ == "__main__":
    unittest.main()
