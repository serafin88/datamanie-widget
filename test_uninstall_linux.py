"""Regression tests for native Linux instance locking and cleanup."""

import json
import os
import stat
import subprocess
import sys
import unittest
from contextlib import ExitStack
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch


@unittest.skipUnless(
    sys.platform == "linux",
    "Native Linux instance locking requires Linux",
)
class LinuxUninstallTests(unittest.TestCase):

    # Use disposable account and runtime directories.
    # Exercise real filesystem locks while mocking desktop
    # registration and credential storage operations.
    def setUp(self):
        if os.getuid() == 0:
            self.skipTest("Native widget requires an unprivileged user")

        import app
        import instance_linux

        self.app = app
        self.backend = instance_linux
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)

        self.base = Path(self.stack.enter_context(
            TemporaryDirectory(prefix="datamanie-uninstall-test-")
        ))

        self.runtime = self.base / "runtime"
        self.runtime.mkdir(mode=0o700)

        self.root = self.base / "account"
        self.root.mkdir(mode=0o700)

        self.config = self.root / "settings.json"
        self.cache = self.root / "cache.json"
        self.profile = self.root / "browser-profile"

        self.profile.mkdir()
        (self.profile / "session").write_bytes(b"synthetic")
        self.cache.write_text("{}", encoding="utf-8")
        (self.root / "synthetic.log").write_bytes(b"synthetic")

        self.preferences = {
            "language": "en",
            "theme": "dark",
            "widget_scale": 125,
            "refresh_minutes": 30,
            "hide_widget": False,
        }

        self.config.write_text(
            json.dumps(self.preferences),
            encoding="utf-8",
        )

        self.stack.enter_context(patch.dict(
            os.environ,
            {"XDG_RUNTIME_DIR": str(self.runtime)},
        ))

        for name, value in {
            "ROOT": self.root,
            "CONFIG": self.config,
            "CACHE": self.cache,
            "initial_language": Mock(return_value="en"),
            "startup_supported": Mock(return_value=True),
        }.items():
            self.stack.enter_context(
                patch.object(app, name, value)
            )

        self.startup = self.stack.enter_context(
            patch.object(app, "set_startup")
        )
        self.windows_startup = self.stack.enter_context(
            patch.object(app, "set_windows_startup")
        )
        self.clear = self.stack.enter_context(
            patch.object(app, "clear_credentials")
        )
        self.state = self.stack.enter_context(
            patch.object(
                app, "credential_state",
                return_value="missing",
            )
        )

        self.registration = self.stack.enter_context(
            patch.object(app, "setup_registration", return_value=("owned",))
        )
        def change(previous, enabled):
            self.startup(enabled)
            self.registration.return_value = ()
            return ()
        self.stack.enter_context(patch.object(app, "change_registration", side_effect=change))

        self.runtime_lock = (
            self.runtime / "datamanie-widget.instance.lock"
        )
        self.legacy_lock = self.root / "instance.lock"

    # Inspect persisted configuration rather than an in-memory
    # flag to establish that the reset barrier remains active.
    def assert_barrier(self):
        saved = json.loads(
            self.config.read_text(encoding="utf-8")
        )
        self.assertIs(saved["session_reset_pending"], True)
        self.assertEqual(
            saved["session_block_reason"], "reset_pending"
        )

    # Register descriptor release with unittest cleanup so that
    # a failed assertion does not leave the test scope locked.
    def acquire(self, root=None, demo=False):
        release = self.backend.acquire_linux_instance(
            self.root if root is None else root,
            demo=demo,
        )
        self.assertIsNotNone(release)
        self.addCleanup(release)
        return release

    # Exercise actual cross-process flock exclusion.
    # Exit 2 denotes a busy scope; exit 0 denotes acquisition
    # followed by release.
    def attempt_process(self):
        code = (
            "import sys; "
            "from pathlib import Path; "
            "from instance_linux import acquire_linux_instance; "
            "release = acquire_linux_instance(Path(sys.argv[1])); "
            "sys.exit(2) if release is None else release()"
        )
        result = subprocess.run(
            [sys.executable, "-E", "-s", "-B", "-c",
             code, str(self.root)],
            cwd=Path(__file__).resolve().parent,
            timeout=15,
            check=False,
        )
        return result.returncode

    # Remove the disposable profile while preserving the
    # external runtime lock file.
    def test_complete_cleanup(self):
        self.assertEqual(self.app.uninstall_cleanup(), 0)
        self.assertFalse(self.root.exists())
        self.startup.assert_called_once_with(False)
        self.windows_startup.assert_not_called()
        self.clear.assert_called_once_with()
        self.state.assert_called_once_with()
        self.assertTrue(self.runtime_lock.is_file())
        self.assertEqual(self.runtime_lock.stat().st_size, 0)

    # Require only permitted general preferences and startup recommendation
    # and no residual account artifacts.
    def test_keep_preferences(self):
        self.assertEqual(self.app.uninstall_cleanup(True), 0)
        self.assertEqual(
            set(self.root.iterdir()), {self.config}
        )
        self.assertEqual(
            json.loads(self.config.read_text(encoding="utf-8")),
            dict(self.preferences, retained_autostart=True),
        )

    # Check the persistent barrier at mocked operation boundaries
    # and verify startup removal precedes credential deletion.
    def test_barrier_precedes_sensitive_operations(self):
        events = []

        def startup(enabled):
            self.assertFalse(enabled)
            self.assert_barrier()
            events.append("startup")

        def clear():
            self.assert_barrier()
            events.append("credentials")

        self.startup.side_effect = startup
        self.clear.side_effect = clear

        self.assertEqual(self.app.uninstall_cleanup(), 0)
        self.assertEqual(events, ["startup", "credentials"])

    def test_busy_instance(self):
        self.acquire()
        self.assertEqual(self.app.uninstall_cleanup(), 2)
        self.startup.assert_not_called()
        self.clear.assert_not_called()
        self.assertTrue(self.cache.exists())

    def test_startup_failure(self):
        self.startup.side_effect = RuntimeError("synthetic")
        self.assertEqual(self.app.uninstall_cleanup(), 1)
        self.assert_barrier()
        self.clear.assert_not_called()
        self.assertTrue(self.legacy_lock.exists())

    def test_credential_deletion_diagnostic(self):
        """Deletion failures must emit only the fixed diagnostic."""
        from contextlib import redirect_stderr
        from io import StringIO

        output = StringIO()
        self.clear.side_effect = RuntimeError(
            "SYNTHETIC_SENSITIVE_EXCEPTION_CONTENT"
        )

        with redirect_stderr(output):
            result = self.app.uninstall_cleanup()

        self.assertEqual(result, 1)
        self.assertEqual(
            output.getvalue(),
            "Datamanie Widget uninstall: Credential deletion failed."
            + chr(10),
        )
        self.assert_barrier()
        self.assertTrue(self.profile.exists())
        self.clear.assert_called_once_with()
        self.state.assert_not_called()

    def test_credential_verification_diagnostic(self):
        """Unconfirmed absence must retain the reset barrier."""
        from contextlib import redirect_stderr
        from io import StringIO

        for state in ("present", "partial", "unavailable"):
            with self.subTest(state=state):
                output = StringIO()
                self.clear.reset_mock()
                self.state.reset_mock()
                self.state.return_value = state

                with redirect_stderr(output):
                    result = self.app.uninstall_cleanup()

                self.assertEqual(result, 1)
                self.assertEqual(
                    output.getvalue(),
                    "Datamanie Widget uninstall: "
                    "Credential absence could not be confirmed."
                    + chr(10),
                )
                self.assert_barrier()
                self.assertTrue(self.profile.exists())
                self.clear.assert_called_once_with()
                self.state.assert_called_once_with()

    def test_credential_deletion_reporting_failure(self):
        """A broken stderr must not weaken cleanup protection."""
        from contextlib import redirect_stderr

        output = Mock()
        output.write.side_effect = OSError(
            "Synthetic stderr failure"
        )
        self.clear.side_effect = RuntimeError(
            "Synthetic deletion failure"
        )

        with redirect_stderr(output):
            result = self.app.uninstall_cleanup()

        self.assertEqual(result, 1)
        output.write.assert_called()
        self.assert_barrier()
        self.assertTrue(self.profile.exists())
        self.clear.assert_called_once_with()
        self.state.assert_not_called()

    def test_credential_verification_reporting_failure(self):
        """Reporting failure must preserve verification failure."""
        from contextlib import redirect_stderr

        output = Mock()
        output.write.side_effect = OSError(
            "Synthetic stderr failure"
        )
        self.state.return_value = "unavailable"

        with redirect_stderr(output):
            result = self.app.uninstall_cleanup()

        self.assertEqual(result, 1)
        output.write.assert_called()
        self.assert_barrier()
        self.assertTrue(self.profile.exists())
        self.clear.assert_called_once_with()
        self.state.assert_called_once_with()

    def test_credential_success_has_no_failure_diagnostic(self):
        """Successful cleanup must not emit a failure diagnostic."""
        from contextlib import redirect_stderr
        from io import StringIO

        output = StringIO()

        with redirect_stderr(output):
            result = self.app.uninstall_cleanup(
                keep_preferences=True
            )

        self.assertEqual(result, 0)
        self.assertEqual(output.getvalue(), "")
        self.assertFalse(self.profile.exists())
        self.assertEqual(
            json.loads(
                self.config.read_text(encoding="utf-8")
            ),
            dict(self.preferences, retained_autostart=True),
        )
        self.clear.assert_called_once_with()
        self.state.assert_called_once_with()

    def test_unknown_credential_diagnostic_is_ignored(self):
        """Unexpected diagnostic identifiers must not be emitted."""
        from contextlib import redirect_stderr
        from io import StringIO

        output = StringIO()

        with redirect_stderr(output):
            self.app._report_linux_uninstall_credential_failure(
                "SYNTHETIC_UNKNOWN_IDENTIFIER"
            )

        self.assertEqual(output.getvalue(), "")

    def test_credential_diagnostic_flush_failure(self):
        """A failed stderr flush must not escape the reporter."""
        from contextlib import redirect_stderr

        output = Mock()
        output.flush.side_effect = OSError(
            "Synthetic flush failure"
        )

        with redirect_stderr(output):
            self.app._report_linux_uninstall_credential_failure(
                "deletion"
            )

        output.write.assert_called()
        output.flush.assert_called_once_with()

    def test_credential_failure(self):
        self.clear.side_effect = RuntimeError("synthetic")
        self.assertEqual(self.app.uninstall_cleanup(), 1)
        self.assert_barrier()
        self.assertTrue(self.profile.exists())

    # Partial, present and unavailable credential states are
    # not equivalent to verified absence.
    def test_credential_verification_failure(self):
        for state in ("partial", "present", "unavailable"):
            with self.subTest(state=state):
                self.state.return_value = state
                self.assertEqual(self.app.uninstall_cleanup(), 1)
                self.assert_barrier()
                self.assertTrue(self.profile.exists())

    # Removing a profile symlink must not modify its external target.
    def test_external_symlink_preserved(self):
        sentinel = self.base / "sentinel"
        sentinel.write_bytes(b"unchanged")
        (self.root / "external").symlink_to(sentinel)
        self.assertEqual(self.app.uninstall_cleanup(), 0)
        self.assertEqual(sentinel.read_bytes(), b"unchanged")

    def test_unavailable_runtime_directory(self):
        os.environ.pop("XDG_RUNTIME_DIR", None)
        self.assertEqual(self.app.uninstall_cleanup(), 1)
        self.startup.assert_not_called()
        self.clear.assert_not_called()

    def test_lock_metadata(self):
        self.acquire()
        for lock in (self.runtime_lock, self.legacy_lock):
            with self.subTest(lock=lock.name):
                info = lock.lstat()
                self.assertTrue(stat.S_ISREG(info.st_mode))
                self.assertEqual(info.st_uid, os.getuid())
                self.assertEqual(info.st_nlink, 1)
                self.assertEqual(
                    stat.S_IMODE(info.st_mode), 0o600
                )

    def test_cross_process_exclusion(self):
        release = self.acquire()
        self.assertEqual(self.attempt_process(), 2)
        release()
        self.assertEqual(self.attempt_process(), 0)

    def test_demo_independence(self):
        self.acquire()
        self.acquire(self.base / "demo", demo=True)

    # Emulate an older process holding only the profile lock.
    # Failed dual-lock acquisition must release the runtime lock.
    def test_legacy_conflict_releases_runtime_lock(self):
        import fcntl

        fd = os.open(
            self.legacy_lock,
            os.O_CREAT | os.O_RDWR,
            0o600,
        )
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            self.assertIsNone(
                self.backend.acquire_linux_instance(self.root)
            )
        finally:
            os.close(fd)

        self.acquire()

    # Profile deletion must not bypass the external runtime lock.
    # The runtime lock inode must remain unchanged.
    def test_runtime_lock_survives_profile_removal(self):
        import shutil

        release = self.acquire()
        identity = self.runtime_lock.stat()

        shutil.rmtree(self.root)

        self.assertEqual(self.attempt_process(), 2)
        self.assertFalse(self.root.exists())

        current = self.runtime_lock.stat()
        self.assertEqual(
            (identity.st_dev, identity.st_ino),
            (current.st_dev, current.st_ino),
        )

        release()
        self.assertEqual(self.attempt_process(), 0)

    def test_runtime_lock_symlink_rejected(self):
        sentinel = self.base / "sentinel"
        sentinel.write_bytes(b"unchanged")
        self.runtime_lock.symlink_to(sentinel)

        with self.assertRaises((OSError, RuntimeError)):
            self.backend.acquire_linux_instance(self.root)

        self.assertEqual(sentinel.read_bytes(), b"unchanged")

    def test_legacy_lock_hardlink_rejected(self):
        sentinel = self.base / "sentinel"
        sentinel.write_bytes(b"unchanged")
        sentinel.chmod(0o600)
        os.link(sentinel, self.legacy_lock)

        with self.assertRaises((OSError, RuntimeError)):
            self.backend.acquire_linux_instance(self.root)

        self.assertEqual(sentinel.read_bytes(), b"unchanged")

    def test_unsafe_runtime_permissions(self):
        self.runtime.chmod(0o755)
        with self.assertRaises(RuntimeError):
            self.backend.acquire_linux_instance(self.root)

    # Check descriptor balance across repeated successful locking
    # cycles and repeated release calls.
    def test_descriptor_balance(self):
        before = len(os.listdir("/proc/self/fd"))

        for _ in range(50):
            release = self.backend.acquire_linux_instance(
                self.root
            )
            self.assertIsNotNone(release)
            release()
            release()

        self.assertEqual(
            len(os.listdir("/proc/self/fd")), before
        )


    # Failure to persist the initial barrier must prevent startup,
    # credential and account-artifact cleanup operations.
    def test_initial_barrier_write_failure(self):
        with patch.object(
            self.app, "write_json",
            side_effect=OSError("synthetic"),
        ):
            self.assertEqual(self.app.uninstall_cleanup(), 1)

        self.startup.assert_not_called()
        self.clear.assert_not_called()
        self.state.assert_not_called()
        self.assertTrue(self.cache.exists())
        self.assertTrue(self.profile.exists())

    def test_profile_removal_failure(self):
        with patch.object(
            self.app.shutil, "rmtree",
            side_effect=OSError("synthetic"),
        ):
            self.assertEqual(self.app.uninstall_cleanup(), 1)

        self.assert_barrier()
        self.assertTrue(self.profile.exists())
        self.assertTrue(self.legacy_lock.exists())

    # Simulate deletion returning without removing the directory.
    # Final inventory verification must detect residual data.
    def test_remaining_artifacts_prevent_completion(self):
        with patch.object(
            self.app.shutil, "rmtree",
            return_value=None,
        ):
            self.assertEqual(self.app.uninstall_cleanup(), 1)

        self.assert_barrier()
        self.assertTrue(self.profile.exists())
        self.assertTrue(self.legacy_lock.exists())

    # A failed final preference write must leave the barrier active
    # after sensitive artifacts have been removed.
    # Current-version locks must remain available for retry.
    def test_final_preference_write_failure(self):
        original_write = self.app.write_json

        def write(path, data):
            if "session_reset_pending" not in data:
                raise OSError("synthetic")
            return original_write(path, data)

        with patch.object(
            self.app, "write_json", side_effect=write,
        ):
            self.assertEqual(
                self.app.uninstall_cleanup(True), 1
            )

        self.assert_barrier()
        self.assertFalse(self.profile.exists())
        self.assertFalse(self.cache.exists())

        release = self.acquire()
        release()

    def test_invalid_configuration_cleanup(self):
        self.config.write_text("invalid", encoding="utf-8")
        self.assertEqual(self.app.uninstall_cleanup(), 0)
        self.assertFalse(self.root.exists())

    def test_root_execution_rejected(self):
        with patch.object(os, "getuid", return_value=0):
            self.assertEqual(self.app.uninstall_cleanup(), 1)

        self.startup.assert_not_called()
        self.clear.assert_not_called()
        self.assertTrue(self.cache.exists())
        self.assertFalse(self.runtime_lock.exists())

    def test_mismatched_effective_uid_rejected(self):
        with patch.object(
            os, "geteuid", return_value=os.getuid() + 1,
        ):
            self.assertEqual(self.app.uninstall_cleanup(), 1)

        self.startup.assert_not_called()
        self.clear.assert_not_called()
        self.assertTrue(self.cache.exists())

    def test_unsupported_startup_environment(self):
        self.app.startup_supported.return_value = False

        self.assertEqual(self.app.uninstall_cleanup(), 1)
        self.startup.assert_not_called()
        self.clear.assert_not_called()
        self.assertFalse(self.runtime_lock.exists())

    def test_unsafe_profile_permissions(self):
        self.root.chmod(0o777)
        try:
            self.assertEqual(self.app.uninstall_cleanup(), 1)
            self.clear.assert_not_called()
            self.assertTrue(self.cache.exists())
        finally:
            self.root.chmod(0o700)

    def test_runtime_directory_symlink(self):
        alias = self.base / "runtime-alias"
        alias.symlink_to(self.runtime, target_is_directory=True)

        with patch.dict(
            os.environ, {"XDG_RUNTIME_DIR": str(alias)},
        ):
            self.assertEqual(self.app.uninstall_cleanup(), 1)

        self.clear.assert_not_called()
        self.assertFalse(self.runtime_lock.exists())

    def test_profile_directory_symlink(self):
        alias = self.base / "profile-alias"
        alias.symlink_to(self.root, target_is_directory=True)

        with self.assertRaises((OSError, RuntimeError)):
            self.backend.acquire_linux_instance(alias)

        self.assertTrue(self.cache.exists())
        self.assertTrue(self.profile.exists())

    # Exercise substituted FIFOs at both lock locations.
    # Acquisition must reject these objects rather than wait on them.
    def test_lock_fifo_rejected(self):
        for lock in (self.runtime_lock, self.legacy_lock):
            with self.subTest(lock=lock.name):
                os.mkfifo(lock, 0o600)
                try:
                    with self.assertRaises(
                        (OSError, RuntimeError)
                    ):
                        self.backend.acquire_linux_instance(
                            self.root
                        )
                finally:
                    lock.unlink()

        self.acquire()

    def test_lock_directory_rejected(self):
        for lock in (self.runtime_lock, self.legacy_lock):
            with self.subTest(lock=lock.name):
                lock.mkdir()
                try:
                    with self.assertRaises(
                        (OSError, RuntimeError)
                    ):
                        self.backend.acquire_linux_instance(
                            self.root
                        )
                finally:
                    lock.rmdir()

        self.acquire()

    def test_unsafe_lock_permissions(self):
        release = self.acquire()
        release()

        for lock in (self.runtime_lock, self.legacy_lock):
            with self.subTest(lock=lock.name):
                lock.chmod(0o644)
                try:
                    with self.assertRaises(RuntimeError):
                        self.backend.acquire_linux_instance(
                            self.root
                        )
                finally:
                    lock.chmod(0o600)

        self.acquire()

    # Probe cross-process exclusion during credential cleanup
    # and verify that acquisition becomes possible afterward.
    def test_cleanup_excludes_concurrent_process(self):
        def clear():
            self.assert_barrier()
            self.assertEqual(self.attempt_process(), 2)

        self.clear.side_effect = clear

        self.assertEqual(self.app.uninstall_cleanup(), 0)
        self.assertFalse(self.root.exists())
        self.assertEqual(self.attempt_process(), 0)



if __name__ == "__main__":
    unittest.main()
