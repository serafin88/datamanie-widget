
"""Permanent regression tests for bounded and sanitized logging."""
import contextlib
import io
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from log_manager import LogEvent as E, format_event, write_event, clear_logs, DIAGNOSTIC_LIMIT, CRASH_LIMIT

CATEGORIES = ("login_origin_blocked", "phone_not_found", "product_not_found", "missing_credentials", "login_unconfirmed", "login_rejected", "captcha_required", "request_blocked", "session_expired", "access_denied", "network_offline", "server_unavailable", "timeout", "invalid_data", "browser_error", "other")
SCALES = (50, 75, 100, 125, 150, 175, 200)
MANAGED = ("diagnostic.log", "diagnostic.log.1", "diagnostic.log.2", "crash.log", "crash.log.1", "crash.log.2")

class Hostile:
    def __str__(self):
        raise AssertionError("Unexpected string conversion")
    def __repr__(self):
        raise AssertionError("Unexpected representation conversion")

class EventTests(unittest.TestCase):
    def test_all_event_types(self):
        fields = {E.DPI_TRANSITION: dict(old=None, new=(1, 1, 96, 96, 1920, 1080)), E.DPI_START: dict(scale=100), E.DPI_END: dict(scale=100), E.ERROR: dict(category="other"), E.CRASH: dict(category="other"), E.SWITCH_VARIANT: dict(variant="normal"), E.WEB_RESPONSE: dict(shape="unexpected response type"), E.DIRECT_RESPONSE: dict(shape="unexpected response type"), E.RETRY: dict(attempt=1, status="timeout")}
        self.assertEqual(len(E), 28)
        for event in E:
            with self.subTest(event=event.name):
                message = format_event(event, **fields.get(event, {}))
                self.assertIsInstance(message, str)
                self.assertTrue(message)
                self.assertLessEqual(len(message), 1024)
                self.assertTrue(all(32 <= ord(ch) < 127 for ch in message))
    def test_unknown_events(self):
        for value in (None, 1, True, "Starting O2 refresh", Hostile()):
            self.assertIsNone(format_event(value))
    def test_unexpected_fields(self):
        for event in E:
            self.assertIsNone(format_event(event, unexpected="private"))
    def test_missing_fields(self):
        for event in (E.DPI_TRANSITION, E.DPI_START, E.DPI_END, E.ERROR, E.CRASH, E.SWITCH_VARIANT, E.WEB_RESPONSE, E.DIRECT_RESPONSE, E.RETRY):
            self.assertIsNone(format_event(event))
    def test_error_categories(self):
        for category in CATEGORIES:
            self.assertEqual(format_event(E.ERROR, category=category), f"error [{category}]")
            self.assertEqual(format_event(E.CRASH, category=category), f"Unexpected error [{category}]")
    def test_invalid_categories(self):
        for category in ("private", "other\nforged", None, True, Hostile()):
            self.assertIsNone(format_event(E.ERROR, category=category))
            self.assertIsNone(format_event(E.CRASH, category=category))
    def test_retry_categories_and_attempts(self):
        for attempt in range(1, 9):
            for status in CATEGORIES:
                with self.subTest(attempt=attempt, status=status):
                    self.assertEqual(format_event(E.RETRY, attempt=attempt, status=status), f"attempt {attempt}/8, status {status}")
    def test_invalid_retry_attempts(self):
        for attempt in (0, 9, -1, True, 1.0, "1", None, Hostile()):
            self.assertIsNone(format_event(E.RETRY, attempt=attempt, status="timeout"))
    def test_invalid_retry_status(self):
        for status in ("private", "timeout\nforged", None, Hostile()):
            self.assertIsNone(format_event(E.RETRY, attempt=1, status=status))
    def test_valid_scales(self):
        for scale in SCALES:
            self.assertEqual(format_event(E.DPI_START, scale=scale), f"DPI workaround start scale={scale}")
            self.assertEqual(format_event(E.DPI_END, scale=scale), f"DPI workaround end scale={scale}")
    def test_invalid_scales(self):
        for scale in (0, 90, 201, True, 100.0, "100", Hostile()):
            self.assertIsNone(format_event(E.DPI_START, scale=scale))
            self.assertIsNone(format_event(E.DPI_END, scale=scale))
    def test_invalid_dpi(self):
        for value in ((float("nan"), 1, 96, 96, 1920, 1080), (float("inf"), 1, 96, 96, 1920, 1080), (True, 1, 96, 96, 1920, 1080), (1, 1, 96, 96, -1, 1080), (), [], Hostile()):
            self.assertIsNone(format_event(E.DPI_TRANSITION, old=None, new=value))
    def test_switch_variants(self):
        for variant in ("normal", "diagnostic"):
            self.assertEqual(format_event(E.SWITCH_VARIANT, variant=variant), f"Switching to {variant} executable")
        for variant in ("private", None, Hostile()):
            self.assertIsNone(format_event(E.SWITCH_VARIANT, variant=variant))
    def test_invalid_response_shapes(self):
        for shape in ("private", "unexpected response type\nforged", "x" * 1025, None, Hostile()):
            self.assertIsNone(format_event(E.WEB_RESPONSE, shape=shape))
            self.assertIsNone(format_event(E.DIRECT_RESPONSE, shape=shape))

class StorageTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory(prefix="datamanie-log-test-")
        self.addCleanup(directory.cleanup)
        self.base = Path(directory.name)
        self.root = self.base / "logs"
    def test_invalid_event_has_no_side_effects(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            self.assertFalse(write_event(self.root, "private\nforged", console=True))
            self.assertFalse(write_event(self.root, E.ERROR, category="private", console=True))
        self.assertFalse(self.root.exists())
        self.assertEqual(output.getvalue(), "")
    def test_invalid_console_flag(self):
        self.assertFalse(write_event(self.root, E.REFRESH_START, console=1))
        self.assertFalse(self.root.exists())
    def test_diagnostic_and_crash_routing(self):
        self.assertTrue(write_event(self.root, E.REFRESH_START))
        self.assertFalse((self.root / "crash.log").exists())
        diagnostic = (self.root / "diagnostic.log").read_bytes()
        self.assertTrue(write_event(self.root, E.CRASH, category="other"))
        self.assertEqual((self.root / "diagnostic.log").read_bytes(), diagnostic)
        self.assertIn(b"Unexpected error [other]", (self.root / "crash.log").read_bytes())
    def test_console_matches_validated_record(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            self.assertTrue(write_event(self.root, E.RETRY, attempt=2, status="session_expired", console=True))
        message = "attempt 2/8, status session_expired"
        self.assertEqual(output.getvalue().splitlines(), ["O2 diagnostics: " + message])
        lines = (self.root / "diagnostic.log").read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(lines), 1)
        self.assertTrue(lines[0].endswith(" " + message))
    def test_rotation_and_retention(self):
        self.root.mkdir()
        for name, limit, event, fields in (("diagnostic.log", DIAGNOSTIC_LIMIT, E.REFRESH_START, {}), ("crash.log", CRASH_LIMIT, E.CRASH, dict(category="other"))):
            with self.subTest(name=name):
                current = self.root / name
                first = self.root / (name + ".1")
                second = self.root / (name + ".2")
                current.write_bytes(b"A" * limit)
                first.write_bytes(b"previous")
                second.write_bytes(b"oldest")
                self.assertTrue(write_event(self.root, event, **fields))
                self.assertLessEqual(current.stat().st_size, limit)
                self.assertEqual(first.read_bytes(), b"A" * limit)
                self.assertEqual(second.read_bytes(), b"previous")
                self.assertFalse((self.root / (name + ".3")).exists())
    def test_oversized_legacy_files(self):
        self.root.mkdir()
        for name in MANAGED:
            limit = CRASH_LIMIT if name.startswith("crash") else DIAGNOSTIC_LIMIT
            (self.root / name).write_bytes(b"X" * (limit + 1))
        self.assertTrue(write_event(self.root, E.REFRESH_START))
        for name in MANAGED:
            path = self.root / name
            limit = CRASH_LIMIT if name.startswith("crash") else DIAGNOSTIC_LIMIT
            if path.exists():
                self.assertLessEqual(path.stat().st_size, limit)
    def test_clear_scope_and_idempotence(self):
        self.root.mkdir()
        for name in MANAGED:
            (self.root / name).write_bytes(b"log")
        protected = self.root / "settings.json"
        protected.write_bytes(b"protected")
        self.assertTrue(clear_logs(self.root))
        self.assertTrue(clear_logs(self.root))
        self.assertTrue(all(not (self.root / name).exists() for name in MANAGED))
        self.assertEqual(protected.read_bytes(), b"protected")
    def test_clear_missing_root(self):
        self.assertTrue(clear_logs(self.root))
        self.assertFalse(self.root.exists())
    def test_non_directory_root(self):
        self.root.write_bytes(b"protected")
        self.assertFalse(write_event(self.root, E.REFRESH_START))
        self.assertFalse(clear_logs(self.root))
        self.assertEqual(self.root.read_bytes(), b"protected")
    def test_nonregular_log_rejected(self):
        self.root.mkdir()
        (self.root / "diagnostic.log").mkdir()
        self.assertFalse(write_event(self.root, E.REFRESH_START))
        self.assertFalse(clear_logs(self.root))
        self.assertTrue((self.root / "diagnostic.log").is_dir())
    def test_hardlinked_log_rejected(self):
        self.root.mkdir()
        outside = self.base / "protected"
        outside.write_bytes(b"protected")
        os.link(outside, self.root / "diagnostic.log")
        self.assertFalse(write_event(self.root, E.REFRESH_START))
        self.assertFalse(clear_logs(self.root))
        self.assertEqual(outside.read_bytes(), b"protected")
    def test_symlink_log_rejected(self):
        self.root.mkdir()
        outside = self.base / "protected"
        outside.write_bytes(b"protected")
        try:
            (self.root / "diagnostic.log").symlink_to(outside)
        except OSError as exc:
            self.skipTest("Symbolic link unavailable: " + type(exc).__name__)
        self.assertFalse(write_event(self.root, E.REFRESH_START))
        self.assertFalse(clear_logs(self.root))
        self.assertEqual(outside.read_bytes(), b"protected")
    def test_storage_failure_is_nonfatal(self):
        with patch("log_manager._append", side_effect=OSError("private")):
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                self.assertFalse(write_event(self.root, E.REFRESH_START, console=True))
            self.assertEqual(output.getvalue().splitlines(), ["O2 diagnostics: Starting O2 refresh"])


class ExtendedStorageTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory(prefix="datamanie-log-extended-")
        self.addCleanup(directory.cleanup)
        self.base = Path(directory.name)
        self.root = self.base / "logs"

    def test_concurrent_thread_writes(self):
        from concurrent.futures import ThreadPoolExecutor
        def worker(index):
            return all(write_event(self.root, E.RETRY, attempt=index + 1, status="timeout") for _ in range(30))
        with ThreadPoolExecutor(max_workers=8) as executor:
            self.assertTrue(all(executor.map(worker, range(8))))
        lines = (self.root / "diagnostic.log").read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(lines), 240)
        for attempt in range(1, 9):
            suffix = f" attempt {attempt}/8, status timeout"
            self.assertEqual(sum(line.endswith(suffix) for line in lines), 30)

    def test_concurrent_process_writes(self):
        import subprocess
        import sys
        code = "import sys; from pathlib import Path; from log_manager import LogEvent, write_event; root=Path(sys.argv[1]); attempt=int(sys.argv[2]); sys.exit(0 if all(write_event(root, LogEvent.RETRY, attempt=attempt, status=\"timeout\") for _ in range(40)) else 1)"
        processes = []
        try:
            for attempt in range(1, 5):
                processes.append(subprocess.Popen([sys.executable, "-B", "-c", code, str(self.root), str(attempt)], stdout=subprocess.PIPE, stderr=subprocess.PIPE))
            for process in processes:
                stdout, stderr = process.communicate(timeout=30)
                self.assertEqual(process.returncode, 0, repr((stdout, stderr)))
        finally:
            for process in processes:
                if process.poll() is None:
                    process.kill()
                process.communicate()
        lines = (self.root / "diagnostic.log").read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(lines), 160)
        for attempt in range(1, 5):
            suffix = f" attempt {attempt}/8, status timeout"
            self.assertEqual(sum(line.endswith(suffix) for line in lines), 40)

    def test_busy_process_lock_and_recovery(self):
        import subprocess
        import sys
        import time
        code = "import sys,time; from pathlib import Path; from log_manager import _storage_lock; root=Path(sys.argv[1]); ready=Path(sys.argv[2]); release=Path(sys.argv[3]); exec(\"with _storage_lock(root, create=True) as locked:\\n    assert locked is not None\\n    ready.touch()\\n    deadline=time.monotonic()+30\\n    while not release.exists() and time.monotonic()<deadline:\\n        time.sleep(0.02)\")"
        ready = self.base / "ready"
        release = self.base / "release"
        self.assertTrue(write_event(self.root, E.REFRESH_START))
        current = self.root / "diagnostic.log"
        before = current.read_bytes()
        process = subprocess.Popen([sys.executable, "-B", "-c", code, str(self.root), str(ready), str(release)], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        try:
            deadline = time.monotonic() + 10
            while not ready.exists() and process.poll() is None and time.monotonic() < deadline:
                time.sleep(0.02)
            self.assertTrue(ready.exists(), "Child lock readiness timeout")
            with patch("log_manager._LOCK_TIMEOUT", 0.2):
                self.assertFalse(write_event(self.root, E.REFRESH_START))
                self.assertFalse(clear_logs(self.root))
            self.assertEqual(current.read_bytes(), before)
        finally:
            release.touch()
            try:
                stdout, stderr = process.communicate(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
                process.communicate()
                raise
        self.assertEqual(process.returncode, 0, repr((stdout, stderr)))
        self.assertTrue(write_event(self.root, E.REFRESH_START))
        self.assertEqual(len(current.read_bytes().splitlines()), 2)

    def test_rotation_failure_prevents_overflow(self):
        self.root.mkdir()
        current = self.root / "diagnostic.log"
        original = b"A" * DIAGNOSTIC_LIMIT
        current.write_bytes(original)
        with patch("log_manager._rotate", side_effect=OSError("synthetic failure")):
            self.assertFalse(write_event(self.root, E.REFRESH_START))
        self.assertEqual(current.read_bytes(), original)

    def test_partial_clear_failure(self):
        import log_manager
        self.root.mkdir()
        for name in MANAGED:
            (self.root / name).write_bytes(b"synthetic log")
        protected = self.root / "settings.json"
        protected.write_bytes(b"protected")
        actual_remove = log_manager._remove
        removed = []
        def remove(*args, **kwargs):
            if removed:
                raise OSError("synthetic failure")
            result = actual_remove(*args, **kwargs)
            removed.append(True)
            return result
        with patch("log_manager._remove", side_effect=remove):
            self.assertFalse(clear_logs(self.root))
        self.assertEqual(sum((self.root / name).exists() for name in MANAGED), 5)
        self.assertEqual(protected.read_bytes(), b"protected")
        self.assertTrue(clear_logs(self.root))

    def test_resume_after_clear(self):
        self.assertTrue(write_event(self.root, E.REFRESH_START))
        self.assertTrue(clear_logs(self.root))
        self.assertTrue((self.root / ".log-storage.lock").is_file())
        self.assertTrue(write_event(self.root, E.REFRESH_SUCCESS))
        lines = (self.root / "diagnostic.log").read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(lines), 1)
        self.assertTrue(lines[0].endswith(" Usage and credit loaded successfully"))

    def test_symlink_root_rejected(self):
        outside = self.base / "protected"
        outside.mkdir()
        sentinel = outside / "diagnostic.log"
        sentinel.write_bytes(b"protected")
        try:
            self.root.symlink_to(outside, target_is_directory=True)
        except OSError as exc:
            self.skipTest("Symbolic link unavailable: " + type(exc).__name__)
        self.assertFalse(write_event(self.root, E.REFRESH_START))
        self.assertFalse(clear_logs(self.root))
        self.assertEqual(sentinel.read_bytes(), b"protected")
        self.assertEqual(list(outside.iterdir()), [sentinel])

    def test_unexpected_lock_content_rejected(self):
        self.root.mkdir()
        lock = self.root / ".log-storage.lock"
        lock.write_bytes(b"unexpected synthetic content")
        self.assertFalse(write_event(self.root, E.REFRESH_START))
        self.assertFalse(clear_logs(self.root))
        self.assertEqual(lock.read_bytes(), b"unexpected synthetic content")
        self.assertFalse((self.root / "diagnostic.log").exists())



class LogInspectionTests(unittest.TestCase):
    """Regression coverage for read-only log path inspection."""

    NAMES = ("diagnostic.log", "crash.log")

    def setUp(self):
        directory = tempfile.TemporaryDirectory(
            prefix="datamanie-log-inspection-"
        )
        self.addCleanup(directory.cleanup)
        self.base = Path(directory.name).resolve()
        self.root = self.base / "logs"
        self.root.mkdir()

    def inspect(self, root, name):
        from log_manager import inspect_log
        return inspect_log(root, name)

    def assertUnsafe(self, root, name):
        with self.assertRaises(OSError) as caught:
            self.inspect(root, name)
        self.assertNotIsInstance(
            caught.exception, FileNotFoundError
        )

    def make_symlink(self, link, target, directory=False):
        try:
            link.symlink_to(
                target, target_is_directory=directory
            )
        except OSError as exc:
            self.skipTest(
                "Symbolic link unavailable: "
                + type(exc).__name__
            )

    def test_inspect_regular_logs(self):
        for name in self.NAMES:
            (self.root / name).write_bytes(b"synthetic log")
        for name in self.NAMES:
            with self.subTest(name=name):
                path = self.root / name
                result = self.inspect(self.root, name)
                self.assertEqual(
                    result,
                    (path, self.root.lstat(), path.lstat())
                )
                self.assertEqual(
                    path.read_bytes(), b"synthetic log"
                )
        self.assertEqual(
            {p.name for p in self.root.iterdir()},
            set(self.NAMES)
        )

    def test_inspect_missing_root(self):
        missing = self.base / "missing"
        for name in self.NAMES:
            with self.subTest(name=name):
                with self.assertRaises(FileNotFoundError):
                    self.inspect(missing, name)
        self.assertFalse(missing.exists())

    def test_inspect_missing_file(self):
        for name in self.NAMES:
            with self.subTest(name=name):
                with self.assertRaises(FileNotFoundError):
                    self.inspect(self.root, name)
        self.assertEqual(list(self.root.iterdir()), [])

    def test_inspect_invalid_names(self):
        for name in (
            None, 1, True, "", Hostile(),
            "../diagnostic.log", "diagnostic.log.1",
            "crash.log.2", "settings.json",
            ".log-storage.lock", "/tmp/diagnostic.log",
        ):
            self.assertUnsafe(self.root, name)
        self.assertEqual(list(self.root.iterdir()), [])

    def test_inspect_invalid_root(self):
        for name in self.NAMES:
            with self.subTest(name=name):
                self.assertUnsafe(Path("relative/logs"), name)
                self.assertUnsafe(
                    self.root / ".." / "logs", name
                )
        self.assertEqual(list(self.root.iterdir()), [])

    def test_inspect_nonregular_paths(self):
        blocked = self.base / "blocked"
        blocked.write_bytes(b"protected")
        for name in self.NAMES:
            with self.subTest(name=name):
                (self.root / name).mkdir()
                self.assertUnsafe(self.root, name)
                self.assertUnsafe(blocked, name)
                self.assertUnsafe(blocked / "logs", name)
        self.assertEqual(blocked.read_bytes(), b"protected")

    def test_inspect_hardlink_rejected(self):
        outside = self.base / "protected"
        outside.write_bytes(b"protected")
        for name in self.NAMES:
            with self.subTest(name=name):
                path = self.root / name
                os.link(outside, path)
                self.assertUnsafe(self.root, name)
                self.assertEqual(
                    outside.read_bytes(), b"protected"
                )
                path.unlink()

    def test_inspect_file_symlink_rejected(self):
        outside = self.base / "protected"
        outside.write_bytes(b"protected")
        for name in self.NAMES:
            with self.subTest(name=name):
                self.make_symlink(self.root / name, outside)
                self.assertUnsafe(self.root, name)
        self.assertEqual(outside.read_bytes(), b"protected")

    def test_inspect_root_symlink_rejected(self):
        link = self.base / "root-link"
        for name in self.NAMES:
            (self.root / name).write_bytes(b"protected")
        self.make_symlink(link, self.root, directory=True)
        for name in self.NAMES:
            with self.subTest(name=name):
                self.assertUnsafe(link, name)
                self.assertEqual(
                    (self.root / name).read_bytes(),
                    b"protected"
                )

    def test_inspect_ancestor_symlink_rejected(self):
        external = self.base / "external"
        logs = external / "logs"
        logs.mkdir(parents=True)
        for name in self.NAMES:
            (logs / name).write_bytes(b"protected")
        link = self.base / "ancestor-link"
        self.make_symlink(link, external, directory=True)
        for name in self.NAMES:
            with self.subTest(name=name):
                self.assertUnsafe(link / "logs", name)
                self.assertEqual(
                    (logs / name).read_bytes(), b"protected"
                )
        self.assertEqual(
            {p.name for p in logs.iterdir()},
            set(self.NAMES)
        )

    def test_inspect_changed_file_snapshot(self):
        for name in self.NAMES:
            with self.subTest(name=name):
                path = self.root / name
                path.write_bytes(b"original")
                before = self.inspect(self.root, name)
                path.write_bytes(b"changed content")
                after = self.inspect(self.root, name)
                self.assertEqual(before[0], after[0])
                self.assertNotEqual(before[2], after[2])

    def test_inspect_replaced_file_snapshot(self):
        for name in self.NAMES:
            with self.subTest(name=name):
                path = self.root / name
                path.write_bytes(b"original")
                before = self.inspect(self.root, name)
                replacement = self.base / "replacement"
                replacement.write_bytes(b"original")
                os.replace(replacement, path)
                after = self.inspect(self.root, name)
                self.assertEqual(before[0], after[0])
                self.assertNotEqual(
                    (before[2].st_dev, before[2].st_ino),
                    (after[2].st_dev, after[2].st_ino)
                )
                self.assertNotEqual(before[2], after[2])


if __name__ == "__main__":
    unittest.main()
