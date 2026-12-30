"""Regression tests for the static source inventory generator.

Repository mutations are confined to disposable Git fixtures.
Production application modules are never imported or executed.
"""

import hashlib
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

import generate_source_inventory as inventory


class SourceInventoryTests(unittest.TestCase):
    """Verify source discovery, export, identity and publication."""

    def setUp(self):
        temporary = tempfile.TemporaryDirectory(
            prefix="source-inventory-test-"
        )
        self.addCleanup(temporary.cleanup)
        self.base = Path(temporary.name).resolve()
        self.root = self.base / "source"
        self.root.mkdir()

        self.git("init", "--quiet")
        self.git("config", "user.name", "Inventory Test")
        self.git("config", "user.email", "inventory@example.invalid")
        self.git("config", "commit.gpgsign", "false")
        self.git("config", "core.autocrlf", "false")

        self.write(".gitignore", "ignored/\n")

        self.write(
            "app.py",
            'from pathlib import Path\n'
            'class Widget:\n'
            '    def update_status(self):\n'
            '        self.label = "Pozastaveno"\n'
            '        return tr(self.label)\n'
        )

        self.write(
            "translations_en.py",
            'TRANSLATIONS = {"Pozastaveno": "Paused"}\n'
        )

        self.write(
            "test_example.py",
            'def test_example():\n'
            '    return True\n'
        )

        self.git("add", ".")
        self.git("commit", "--quiet", "-m", "Synthetic fixture")

    def git(self, *args):
        env = {
            key: value
            for key, value in os.environ.items()
            if not key.startswith("GIT_")
        }

        env.update({
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_CONFIG_GLOBAL": os.devnull,
            "GIT_OPTIONAL_LOCKS": "0",
        })

        return subprocess.check_output(
            ["git", "-c", "core.hooksPath=" + os.devnull, *args],
            cwd=self.root,
            env=env,
            stderr=subprocess.STDOUT,
        )

    def write(self, name, content):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            content, encoding="utf-8", newline="\n"
        )
        return path

    def collect(self):
        return inventory.collect_inventory(self.root)

    def prepare(self):
        return inventory.prepare_artifacts(self.root)

    def publish(self):
        artifacts, identity = self.prepare()
        destination = self.base / "inventory"

        inventory.publish_inventory(
            self.root, destination, artifacts
        )

        return destination, artifacts, identity

    def test_tracked_file_discovery(self):
        records, excluded = inventory.repository_files(self.root)
        self.assertFalse(excluded)
        self.assertEqual(
            {record["path"] for record in records},
            {
                ".gitignore", "app.py",
                "translations_en.py", "test_example.py",
            },
        )
        self.assertTrue(all(
            record["state"] == "tracked"
            for record in records
        ))

    def test_untracked_file_discovery(self):
        self.write("new_module.py", "VALUE = 1\n")
        records, excluded = inventory.repository_files(self.root)
        self.assertFalse(excluded)
        record = next(
            item for item in records
            if item["path"] == "new_module.py"
        )
        self.assertEqual(record["state"], "untracked")

    def test_ignored_file_exclusion(self):
        self.write("ignored/private.txt", "SYNTHETIC_PRIVATE")
        records, excluded = inventory.repository_files(self.root)
        self.assertFalse(excluded)
        self.assertNotIn(
            "ignored/private.txt",
            {record["path"] for record in records},
        )

    def test_missing_tracked_file(self):
        (self.root / "app.py").unlink()
        records, excluded = inventory.repository_files(self.root)
        self.assertIn(
            {"path": "app.py", "reason": "missing"},
            excluded,
        )
        with self.assertRaises(RuntimeError):
            self.prepare()

    def test_file_checksum(self):
        records, excluded = inventory.repository_files(self.root)
        for record in records:
            content = (self.root / record["path"]).read_bytes()
            self.assertEqual(record["size"], len(content))
            self.assertEqual(
                record["sha256"],
                hashlib.sha256(content).hexdigest(),
            )

    def test_lexical_symbol_names(self):
        result = inventory.analyze_python(
            "class Example:\n"
            "    def method(self):\n"
            "        def nested():\n"
            "            return 1\n"
            "        return nested()\n"
            "    async def test_async(self):\n"
            "        return True\n",
            "fixture.py",
        )
        self.assertEqual(
            [record["name"] for record in result["symbols"]],
            [
                "Example",
                "Example.method",
                "Example.method.nested",
                "Example.test_async",
            ],
        )

    def test_source_is_not_executed(self):
        self.write(
            "dangerous_fixture.py",
            'raise RuntimeError("Must not execute")\n'
        )
        result = self.collect()
        self.assertIn(
            "dangerous_fixture.py",
            result["modules"],
        )

    def test_sensitive_literal_omission(self):
        result = inventory.analyze_python(
            '"""SYNTHETIC_SECRET_DOC"""\n'
            '@decorate("SYNTHETIC_SECRET_DECORATOR")\n'
            'class Example(Base["SYNTHETIC_SECRET_BASE"]):\n'
            '    def method(self, token="SYNTHETIC_SECRET_DEFAULT"):\n'
            '        """SYNTHETIC_SECRET_METHOD"""\n'
            '        self.token = "SYNTHETIC_SECRET_VALUE"\n'
            '        return clients["SYNTHETIC_SECRET_KEY"](\n'
            '            "SYNTHETIC_SECRET_ARGUMENT"\n'
            '        )\n',
            "fixture.py",
        )
        public = inventory.public_module(result)
        serialized = inventory.canonical_json(public)
        self.assertNotIn("SYNTHETIC_SECRET_", serialized)
        for key in (
            "symbols", "imports", "strings",
            "calls", "assignments",
        ):
            self.assertEqual(
                len(public[key]),
                len(result[key]),
            )

    def test_translation_unicode_decoding(self):
        result = inventory.translation_entries(
            r'T = {"P\u0159eklad": "Translation"}',
            "translations_en.py",
        )
        self.assertEqual(result[0]["source"], "Překlad")
        self.assertEqual(
            result[0]["translation"], "Translation"
        )

    def test_translation_source_restriction(self):
        with self.assertRaises(ValueError):
            inventory.translation_entries(
                'T = {"A": "B"}',
                "unrelated.py",
            )

    def test_dynamic_translation_exclusion(self):
        result = inventory.translation_entries(
            'T = {"A": "B", key: "C", "D": value}',
            "translations_en.py",
        )
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["source"], "A")

    def test_localization_reference(self):
        result = inventory.localization_map(
            self.root, self.collect()
        )
        self.assertEqual(len(result["translations"]), 1)
        self.assertEqual(len(result["references"]), 1)
        record = result["references"][0]
        self.assertEqual(record["file"], "app.py")
        self.assertEqual(
            record["scope"], "Widget.update_status"
        )

    def test_test_candidate_map(self):
        maps = inventory.collect_maps(
            self.root, self.collect()
        )
        self.assertEqual(len(maps["tests"]), 1)
        self.assertEqual(
            maps["tests"][0]["name"], "test_example"
        )

    def test_third_party_separation(self):
        self.write(
            "native-notices/example.py",
            "not valid Python source !!!\n"
        )
        result = self.collect()
        self.assertNotIn(
            "native-notices/example.py",
            result["modules"],
        )
        self.assertIn(
            "native-notices/example.py",
            {record["path"] for record in result["files"]},
        )

    def test_source_identity_changes_with_content(self):
        before = inventory.source_identity(self.collect())
        path = self.root / "app.py"
        path.write_bytes(
            path.read_bytes() + b"\n# Synthetic change\n"
        )
        after = inventory.source_identity(self.collect())
        self.assertNotEqual(before, after)

    def test_source_identity_changes_with_new_file(self):
        before = inventory.source_identity(self.collect())
        self.write("new.py", "VALUE = 1\n")
        after = inventory.source_identity(self.collect())
        self.assertNotEqual(before, after)

    def test_source_identity_changes_with_git_state(self):
        self.write("new.py", "VALUE = 1\n")
        before = inventory.source_identity(self.collect())
        self.git("add", "new.py")
        after = inventory.source_identity(self.collect())
        self.assertNotEqual(before, after)

    def test_deterministic_artifacts(self):
        first, first_identity = self.prepare()
        second, second_identity = self.prepare()
        self.assertEqual(first_identity, second_identity)
        self.assertEqual(first, second)
        self.assertEqual(len(first), 15)

    def test_json_round_trip(self):
        artifacts, identity = self.prepare()
        data = json.loads(artifacts["INVENTORY.json"])
        self.assertEqual(data["source_identity"], identity)
        self.assertEqual(
            inventory.canonical_json(data).encode("utf-8"),
            artifacts["INVENTORY.json"],
        )

    def test_artifact_manifest(self):
        artifacts, identity = self.prepare()
        lines = artifacts[
            "INVENTORY_MANIFEST.sha256"
        ].decode("utf-8").splitlines()
        names = set()
        for line in lines:
            digest, name = line.split("  ", 1)
            self.assertNotIn(name, names)
            self.assertEqual(
                hashlib.sha256(artifacts[name]).hexdigest(),
                digest,
            )
            names.add(name)
        self.assertEqual(
            names,
            set(artifacts) - {"INVENTORY_MANIFEST.sha256"},
        )

    def test_markdown_table_escaping(self):
        result = inventory.markdown_cell("a|b\n<c>`d`")
        self.assertNotIn("|", result)
        self.assertNotIn("\n", result)
        self.assertNotIn("<", result)
        self.assertNotIn("`", result)

    def test_publish_and_verify(self):
        destination, artifacts, identity = self.publish()
        inventory.verify_inventory(
            self.root, destination, artifacts
        )

    def test_existing_snapshot_preserved(self):
        destination, artifacts, identity = self.publish()
        with self.assertRaises(FileExistsError):
            inventory.publish_inventory(
                self.root, destination, artifacts
            )
        inventory.verify_inventory(
            self.root, destination, artifacts
        )

    def test_output_inside_source_rejected(self):
        with self.assertRaises(ValueError):
            inventory.output_location(
                self.root, self.root / "inventory"
            )

    def test_output_ancestor_rejected(self):
        with self.assertRaises(ValueError):
            inventory.output_location(
                self.root, self.base
            )

    def test_modified_artifact_rejected(self):
        destination, artifacts, identity = self.publish()
        (destination / "INDEX.md").write_bytes(b"modified")
        with self.assertRaises(RuntimeError):
            inventory.verify_inventory(
                self.root, destination, artifacts
            )

    def test_missing_artifact_rejected(self):
        destination, artifacts, identity = self.publish()
        (destination / "INDEX.md").unlink()
        with self.assertRaises(RuntimeError):
            inventory.verify_inventory(
                self.root, destination, artifacts
            )

    def test_extra_artifact_rejected(self):
        destination, artifacts, identity = self.publish()
        (destination / "extra.txt").write_bytes(b"extra")
        with self.assertRaises(RuntimeError):
            inventory.verify_inventory(
                self.root, destination, artifacts
            )

    def test_stale_snapshot_rejected(self):
        destination, artifacts, identity = self.publish()
        self.write("new.py", "VALUE = 1\n")
        current, current_identity = self.prepare()
        self.assertNotEqual(identity, current_identity)
        with self.assertRaises(RuntimeError):
            inventory.verify_inventory(
                self.root, destination, current
            )
        # Historical evidence remains internally consistent.
        inventory.verify_inventory(
            self.root, destination, artifacts
        )

    def test_symlink_source_rejected(self):
        external = self.base / "external.py"
        external.write_bytes(b"VALUE = 1\n")
        try:
            (self.root / "linked.py").symlink_to(external)
        except (OSError, NotImplementedError):
            self.skipTest("Symbolic links unavailable")
        records, excluded = inventory.repository_files(self.root)
        self.assertIn(
            {"path": "linked.py", "reason": "symbolic-link"},
            excluded,
        )
        with self.assertRaises(RuntimeError):
            self.prepare()

    def test_symlink_artifact_rejected(self):
        destination, artifacts, identity = self.publish()
        external = self.base / "external.md"
        external.write_bytes(artifacts["INDEX.md"])
        path = destination / "INDEX.md"
        path.unlink()
        try:
            path.symlink_to(external)
        except (OSError, NotImplementedError):
            self.skipTest("Symbolic links unavailable")
        with self.assertRaises(RuntimeError):
            inventory.verify_inventory(
                self.root, destination, artifacts
            )


if __name__ == "__main__":
    unittest.main()
