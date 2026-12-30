"""Permanent regression coverage for release safeguards."""

import hashlib
import json
from pathlib import Path
import tempfile
import shutil
import unittest
from unittest.mock import patch

import collect_licenses
import release_gates
import verify_runtime


class ReleaseGateTests(unittest.TestCase):

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)

    def test_inventory_hash(self):
        path = self.root / "sample.txt"
        path.write_bytes(b"sample")
        record = release_gates.inventory(self.root)["sample.txt"]
        self.assertEqual(record["size"], 6)
        self.assertEqual(
            record["sha256"],
            hashlib.sha256(b"sample").hexdigest()
        )

    def test_inventory_empty_rejected(self):
        with self.assertRaises(RuntimeError):
            release_gates.inventory(self.root)

    def test_inventory_detects_change(self):
        path = self.root / "sample.txt"
        path.write_bytes(b"before")
        before = release_gates.inventory(self.root)
        path.write_bytes(b"after")
        self.assertNotEqual(
            before, release_gates.inventory(self.root)
        )

    def test_notice_mismatch_rejected(self):
        source = self.root / "source.txt"
        destination = self.root / "destination.txt"
        source.write_bytes(b"original")
        destination.write_bytes(b"modified")
        with self.assertRaises(RuntimeError):
            release_gates.same_file(source, destination)

    def test_missing_notice_rejected(self):
        source = self.root / "source.txt"
        source.write_bytes(b"original")
        with self.assertRaises(RuntimeError):
            release_gates.same_file(
                source, self.root / "missing.txt"
            )

    def test_unapproved_privacy_finding_rejected(self):
        path = self.root / "sample.txt"
        path.write_text(
            "test" + "@" + "example.invalid",
            encoding="utf-8"
        )
        with self.assertRaises(RuntimeError):
            release_gates.verify_privacy(
                self.root, "distribution"
            )

    def test_private_artifact_rejected(self):
        (self.root / "settings.json").write_text(
            "{}", encoding="utf-8"
        )
        with self.assertRaises(RuntimeError):
            release_gates.verify_privacy(
                self.root, "distribution"
            )

    def test_clean_privacy_passes(self):
        (self.root / "sample.txt").write_text(
            "Public documentation", encoding="utf-8"
        )
        release_gates.verify_privacy(
            self.root, "distribution"
        )

    def test_tomli_native_payload_rejected(self):
        path = self.root / "_internal" / "tomli" / "_parser.pyd"
        path.parent.mkdir(parents=True)
        path.write_bytes(b"synthetic")
        with patch.object(collect_licenses, "DIST", self.root):
            with self.assertRaises(SystemExit):
                collect_licenses.verify_optional_tomli_absent()

    def test_tomli_flat_payload_rejected(self):
        path = self.root / "tomli.pyd"
        path.write_bytes(b"synthetic")
        with patch.object(collect_licenses, "DIST", self.root):
            with self.assertRaises(SystemExit):
                collect_licenses.verify_optional_tomli_absent()



class HelpPayloadTests(unittest.TestCase):

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.source = self.root / "source"
        self.dist = self.root / "dist"

    # Build a synthetic onedir layout without invoking PyInstaller.
    # These fixtures test the validator, not a real packaged application.
    def prepare(self):
        self.source.mkdir()
        self.dist.mkdir()
        for language in ("cs", "en"):
            relative = Path("help") / (language + ".html")
            content = ("Synthetic help " + language).encode("ascii")
            for path in (
                self.source / relative,
                self.dist / "_internal" / relative,
            ):
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(content)

    def verify(self):
        verify_runtime.verify_help_payload(
            self.source, self.dist
        )

    def negative_cases(self, mutation, message):
        for language in ("cs", "en"):
            with self.subTest(language=language):
                self.prepare()
                try:
                    relative = Path("help") / (language + ".html")
                    mutation(
                        self.source / relative,
                        self.dist / "_internal" / relative,
                    )
                    with self.assertRaisesRegex(RuntimeError, message):
                        self.verify()
                finally:
                    shutil.rmtree(self.source)
                    shutil.rmtree(self.dist)

    def test_help_payload_valid(self):
        self.prepare()
        self.verify()

    def test_help_payload_missing_distribution(self):
        self.negative_cases(
            lambda source, destination: destination.unlink(),
            "Missing help payload file",
        )

    def test_help_payload_missing_source(self):
        self.negative_cases(
            lambda source, destination: source.unlink(),
            "Missing help payload file",
        )

    def test_help_payload_modified(self):
        self.negative_cases(
            lambda source, destination: destination.write_bytes(
                b"Modified"
            ),
            "Help payload hash mismatch",
        )

    def test_help_payload_wrong_location(self):
        def mutation(source, destination):
            destination.rename(self.dist / destination.name)

        self.negative_cases(
            mutation, "Missing help payload file"
        )

    def test_help_payload_link_rejected(self):
        def mutation(source, destination):
            destination.unlink()
            destination.write_bytes(source.read_bytes())

        for language in ("cs", "en"):
            with self.subTest(language=language):
                self.prepare()
                try:
                    path = (
                        self.dist / "_internal" / "help"
                        / (language + ".html")
                    )
                    original = Path.is_symlink

                    def simulated_link(current):
                        return current == path or original(current)

                    with patch.object(
                        Path, "is_symlink", simulated_link
                    ):
                        with self.assertRaisesRegex(
                            RuntimeError, "Linked help payload path"
                        ):
                            self.verify()
                finally:
                    shutil.rmtree(self.source)
                    shutil.rmtree(self.dist)


if __name__ == "__main__":
    unittest.main()
