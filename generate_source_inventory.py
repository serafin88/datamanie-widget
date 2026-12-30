"""Generate a static inventory of the project working tree.

Project modules are parsed, never imported or executed.
The inventory describes source structure, not runtime behavior.
"""

import ast
import hashlib
import os
import subprocess
from pathlib import Path

SCHEMA_VERSION = 1


def git(root, *args):
    """Read repository metadata without changing the working tree."""
    return subprocess.check_output(
        ["git", *args],
        cwd=root,
        env={**os.environ, "GIT_OPTIONAL_LOCKS": "0"},
    )


def git_paths(root, *args):
    """Decode NUL-delimited Git paths without whitespace stripping."""
    return {
        os.fsdecode(item)
        for item in git(root, *args).split(b"\0")
        if item
    }


def classify_file(name):
    """Classify paths by their observed repository role."""
    path = Path(name)
    parts = path.parts

    if parts[0] in ("native-notices", "licenses"):
        return "third-party-notice"

    if parts[0] == "docs":
        return "documentation"

    if parts[0] == "packaging":
        return "packaging"

    if parts[0] == ".github":
        return "automation"

    if path.name.startswith("test_") and path.suffix == ".py":
        return "test"

    if path.suffix == ".patch":
        return "patch"

    if path.suffix == ".py":
        return "project-python"

    if path.suffix in (".md", ".txt"):
        return "documentation"

    if path.suffix in (".ico", ".png"):
        return "asset"

    if path.suffix in (".spec", ".iss", ".bat"):
        return "build-or-installation"

    return "other"


def repository_files(root):
    """Enumerate tracked and non-ignored untracked regular files."""
    root = Path(root).resolve(strict=True)

    tracked = git_paths(root, "ls-files", "-z")
    untracked = git_paths(
        root, "ls-files", "--others",
        "--exclude-standard", "-z"
    )

    records = []
    excluded = []

    for name in sorted(tracked | untracked):
        relative = Path(name)
        path = root / relative

        if relative.is_absolute() or ".." in relative.parts:
            raise ValueError("Invalid repository path")

        reason = None

        # Reject symbolic links in every path component.
        current = root
        for part in relative.parts:
            current = current / part
            if current.is_symlink():
                reason = "symbolic-link"
                break

        if reason is None:
            if not path.exists():
                reason = "missing"
            elif not path.is_file():
                reason = "non-regular"
            elif not path.resolve().is_relative_to(root):
                reason = "external-path"

        if reason:
            excluded.append({
                "path": name,
                "reason": reason,
            })
            continue

        content = path.read_bytes()

        records.append({
            "path": name,
            "state": "tracked" if name in tracked else "untracked",
            "category": classify_file(name),
            "size": len(content),
            "sha256": hashlib.sha256(content).hexdigest(),
        })

    return records, excluded


class SourceVisitor(ast.NodeVisitor):
    """Collect lexical scopes and statically observable source facts."""

    def __init__(self):
        self.scope = []
        self.symbols = []
        self.imports = []
        self.strings = []
        self.calls = []
        self.assignments = []

    def qualified_name(self, name):
        return ".".join([*self.scope, name])

    def location(self, node):
        return {
            "line": node.lineno,
            "end_line": node.end_lineno,
            "column": node.col_offset,
            "scope": ".".join(self.scope),
        }

    def visit_ClassDef(self, node):
        self.symbols.append({
            **self.location(node),
            "kind": "class",
            "name": self.qualified_name(node.name),
            "bases": [ast.unparse(base) for base in node.bases],
            "decorators": [
                ast.unparse(item) for item in node.decorator_list
            ],
            "docstring": ast.get_docstring(node),
        })

        self.scope.append(node.name)
        self.generic_visit(node)
        self.scope.pop()

    def visit_FunctionDef(self, node):
        self.symbols.append({
            **self.location(node),
            "kind": (
                "async-function"
                if isinstance(node, ast.AsyncFunctionDef)
                else "function"
            ),
            "name": self.qualified_name(node.name),
            "signature": ast.unparse(node.args),
            "returns": (
                ast.unparse(node.returns)
                if node.returns is not None else None
            ),
            "decorators": [
                ast.unparse(item) for item in node.decorator_list
            ],
            "docstring": ast.get_docstring(node),
            "test_candidate": node.name.startswith("test_"),
        })

        self.scope.append(node.name)
        self.generic_visit(node)
        self.scope.pop()

    visit_AsyncFunctionDef = visit_FunctionDef

    def visit_Import(self, node):
        self.imports.append({
            **self.location(node),
            "statement": ast.unparse(node),
        })

    visit_ImportFrom = visit_Import

    def visit_Constant(self, node):
        if isinstance(node.value, str):
            self.strings.append({
                **self.location(node),
                "value": node.value,
            })

    def visit_Call(self, node):
        self.calls.append({
            **self.location(node),
            "target": ast.unparse(node.func),
            "expression": ast.unparse(node),
        })
        self.generic_visit(node)

    def visit_Assign(self, node):
        self.assignments.append({
            **self.location(node),
            "targets": [
                ast.unparse(item) for item in node.targets
            ],
            "value": ast.unparse(node.value),
        })
        self.generic_visit(node)

    def visit_AnnAssign(self, node):
        self.assignments.append({
            **self.location(node),
            "targets": [ast.unparse(node.target)],
            "annotation": ast.unparse(node.annotation),
            "value": (
                ast.unparse(node.value)
                if node.value is not None else None
            ),
        })
        self.generic_visit(node)


def analyze_python(content, filename):
    """Parse Python source and return its lexical inventory."""
    tree = ast.parse(content, filename=filename)
    visitor = SourceVisitor()
    visitor.visit(tree)

    return {
        "docstring": ast.get_docstring(tree),
        "symbols": visitor.symbols,
        "imports": visitor.imports,
        "strings": visitor.strings,
        "calls": visitor.calls,
        "assignments": visitor.assignments,
    }


def collect_inventory(root):
    """Collect repository identity and static source records."""
    root = Path(root).resolve(strict=True)

    head = git(root, "rev-parse", "HEAD").decode().strip()
    branch = git(
        root, "branch", "--show-current"
    ).decode().strip()

    files, excluded = repository_files(root)
    modules = {}

    for record in files:
        name = record["path"]

        if Path(name).suffix != ".py":
            continue

        if record["category"] == "third-party-notice":
            continue

        content = (root / name).read_bytes()

        if hashlib.sha256(content).hexdigest() != record["sha256"]:
            raise RuntimeError("Source changed during analysis: " + name)

        modules[name] = analyze_python(content, name)

    final_files, final_excluded = repository_files(root)

    if files != final_files or excluded != final_excluded:
        raise RuntimeError("Repository changed during analysis")

    if head != git(root, "rev-parse", "HEAD").decode().strip():
        raise RuntimeError("Git HEAD changed during analysis")

    if branch != git(
        root, "branch", "--show-current"
    ).decode().strip():
        raise RuntimeError("Git branch changed during analysis")

    return {
        "schema_version": SCHEMA_VERSION,
        "head": head,
        "branch": branch,
        "files": files,
        "excluded": excluded,
        "modules": modules,
    }


def canonical_json(value):
    """Serialize inventory data deterministically."""
    import json

    return json.dumps(
        value,
        ensure_ascii=True,
        sort_keys=True,
        indent=2,
        allow_nan=False,
    ) + "\n"


def source_identity(inventory):
    """Identify actual working-tree contents, not only Git HEAD."""
    identity = {
        "schema_version": inventory["schema_version"],
        "head": inventory["head"],
        "branch": inventory["branch"],
        "files": inventory["files"],
        "excluded": inventory["excluded"],
    }

    return hashlib.sha256(
        canonical_json(identity).encode("utf-8")
    ).hexdigest()


class LiteralRedactor(ast.NodeTransformer):
    """Remove literal values from exported source expressions."""

    def visit_Constant(self, node):
        if node.value is None or node.value is Ellipsis:
            return node

        return ast.copy_location(
            ast.Constant(value="[literal omitted]"),
            node,
        )


def redact_expression(expression):
    """Retain expression structure without exporting literal values."""
    if expression is None:
        return None

    tree = ast.parse(expression, mode="eval")
    tree = LiteralRedactor().visit(tree)

    return ast.unparse(tree)


def redact_signature(signature):
    """Preserve argument names and kinds, redact literal defaults."""
    tree = ast.parse(
        "def _inventory_function(" + signature + "):\n"
        "    pass\n"
    )

    arguments = tree.body[0].args
    arguments = LiteralRedactor().visit(arguments)

    return ast.unparse(arguments)


def public_location(record):
    """Copy only explicitly approved location fields."""
    return {
        key: record[key]
        for key in ("line", "end_line", "column", "scope")
    }


def public_symbol(record):
    """Export lexical structure without arbitrary docstrings."""
    result = {
        **public_location(record),
        "kind": record["kind"],
        "name": record["name"],
    }

    result["decorators"] = [
        redact_expression(item)
        for item in record["decorators"]
    ]

    if record["kind"] == "class":
        result["bases"] = [
            redact_expression(item)
            for item in record["bases"]
        ]
    else:
        result["signature"] = redact_signature(
            record["signature"]
        )

        result["returns"] = redact_expression(
            record["returns"]
        )

        result["test_candidate"] = record["test_candidate"]

    return result


def public_module(module):
    """Export structural records using a field allowlist.

    Raw strings, docstrings, assignment values and call arguments
    remain internal. This is data minimization, not a secret scanner.
    """
    return {
        "symbols": [
            public_symbol(record)
            for record in module["symbols"]
        ],
        "imports": [
            {
                **public_location(record),
                "statement": record["statement"],
            }
            for record in module["imports"]
        ],
        "strings": [
            {
                **public_location(record),
                "length": len(record["value"]),
            }
            for record in module["strings"]
        ],
        "calls": [
            {
                **public_location(record),
                "target": redact_expression(record["target"]),
            }
            for record in module["calls"]
        ],
        "assignments": [
            {
                **public_location(record),
                "targets": [
                    redact_expression(item)
                    for item in record["targets"]
                ],
            }
            for record in module["assignments"]
        ],
    }


def public_inventory(inventory):
    """Build the minimized, machine-readable handover inventory."""
    return {
        "schema_version": inventory["schema_version"],
        "source_identity": source_identity(inventory),
        "head": inventory["head"],
        "branch": inventory["branch"],
        "files": inventory["files"],
        "excluded": inventory["excluded"],
        "modules": {
            name: public_module(module)
            for name, module in inventory["modules"].items()
        },
        "limitations": [
            "Static lexical analysis only.",
            "Call targets are not resolved runtime dependencies.",
            "Test candidates are not executed test cases.",
            "Literal values and arbitrary docstrings are omitted.",
            "Identifiers and paths are not anonymized.",
            "Output is not certified free of sensitive information.",
        ],
    }


def located(filename, record):
    """Attach the source filename to a structural record."""
    return {"file": filename, **record}


def matches_terms(value, terms):
    """Identify lexical candidates without claiming semantic coverage."""
    value = value.casefold()
    return any(term.casefold() in value for term in terms)


def thematic_maps(inventory):
    """Build navigational maps from minimized structural records.

    Keyword-based maps are discovery aids, not architectural proofs.
    Localization text is restricted to literal dictionary entries
    in the explicitly selected English translation module.
    """
    public = public_inventory(inventory)

    maps = {
        "code": [],
        "dependencies": [],
        "localization": {
            "translations": [],
            "references": [],
        },
        "gui": [],
        "configuration": [],
        "security": [],
        "tests": [],
        "build": [],
        "documentation": [],
    }

    gui_terms = (
        "widget", "dialog", "label", "layout", "button",
        "menu", "tray", "window", "stylesheet",
        "font", "geometry", "scale", "pixmap",
        "qapplication", "qmessagebox",
    )

    configuration_terms = (
        "config", "preference", "settings", "language",
        "refresh_minutes", "widget_scale", "theme",
        "hide_widget", "read_json", "write_json",
    )

    security_terms = (
        "credential", "password", "keyring", "session",
        "auth", "lock", "sandbox", "captcha", "origin",
        "validate", "permission", "sanitize", "redact",
        "budget", "barrier", "reset_pending",
        "generation", "secret", "token", "handoff",
    )

    for filename, module in public["modules"].items():

        for symbol in module["symbols"]:
            entry = located(filename, symbol)
            maps["code"].append(entry)

            if symbol.get("test_candidate", False):
                maps["tests"].append(entry)

        for record in module["imports"]:
            maps["dependencies"].append(
                located(filename, record)
            )

        # Test code is indexed separately and must not be
        # confused with production implementation candidates.
        if Path(filename).name.startswith("test_"):
            continue

        for kind, field in (
            ("symbols", "name"),
            ("calls", "target"),
            ("assignments", "targets"),
        ):
            for record in module[kind]:
                value = record[field]

                if isinstance(value, list):
                    value = " ".join(value)

                entry = located(
                    filename,
                    {"record_kind": kind, **record},
                )

                for name, terms in (
                    ("gui", gui_terms),
                    ("configuration", configuration_terms),
                    ("security", security_terms),
                ):
                    if matches_terms(value, terms):
                        maps[name].append(entry)

    for record in public["files"]:
        if record["category"] in (
            "packaging",
            "build-or-installation",
            "automation",
        ):
            maps["build"].append(record)

        if record["category"] == "documentation":
            maps["documentation"].append(record)

    return maps


def translation_entries(content, filename):
    """Extract literal string-to-string dictionary entries.

    No module execution or dynamic dictionary evaluation is used.
    Only the explicitly selected translation source is accepted.
    """
    if filename != "translations_en.py":
        raise ValueError("Unexpected translation source")

    tree = ast.parse(content, filename=filename)
    entries = []

    for node in ast.walk(tree):
        if not isinstance(node, ast.Dict):
            continue

        for key, value in zip(node.keys, node.values):
            if not isinstance(key, ast.Constant):
                continue

            if not isinstance(value, ast.Constant):
                continue

            if not isinstance(key.value, str):
                continue

            if not isinstance(value.value, str):
                continue

            entries.append({
                "file": filename,
                "line": key.lineno,
                "end_line": value.end_lineno,
                "source": key.value,
                "translation": value.value,
            })

    return sorted(
        entries,
        key=lambda item: (
            item["line"],
            item["source"],
            item["translation"],
        ),
    )


def localization_map(root, inventory):
    """Map known translation keys to exact decoded string occurrences.

    References are literal matches, not proof of runtime translation.
    Dynamic keys and dynamically constructed text are not resolved.
    """
    root = Path(root).resolve(strict=True)
    filename = "translations_en.py"

    records = {
        record["path"]: record
        for record in inventory["files"]
    }

    if filename not in records:
        raise RuntimeError("Translation source missing")

    content = (root / filename).read_bytes()

    if hashlib.sha256(content).hexdigest() != (
        records[filename]["sha256"]
    ):
        raise RuntimeError("Translation source changed")

    entries = translation_entries(content, filename)

    keys = {
        entry["source"]
        for entry in entries
    }

    references = []

    for name, module in inventory["modules"].items():
        if name == filename:
            continue

        for record in module["strings"]:
            if record["value"] in keys:
                references.append({
                    **located(name, public_location(record)),
                    "source": record["value"],
                })

    return {
        "translations": entries,
        "references": references,
        "limitations": [
            "Literal dictionary entries only.",
            "Exact decoded string matches only.",
            "Dynamic translation keys are not resolved.",
            "Literal matches do not prove runtime usage.",
            "Translation text requires review before sharing.",
        ],
    }


def collect_maps(root, inventory):
    """Collect all thematic maps for the same source snapshot."""
    maps = thematic_maps(inventory)
    maps["localization"] = localization_map(root, inventory)

    files, excluded = repository_files(root)

    if files != inventory["files"]:
        raise RuntimeError("Source changed during map generation")

    if excluded != inventory["excluded"]:
        raise RuntimeError("Excluded entries changed")

    return maps


# Export names are fixed so repository paths cannot determine
# publication destinations.
MAP_DOCUMENTS = {
    "code": "CODE_MAP.md",
    "dependencies": "DEPENDENCY_MAP.md",
    "localization": "LOCALIZATION_MAP.md",
    "gui": "GUI_MAP.md",
    "configuration": "CONFIGURATION_MAP.md",
    "security": "SECURITY_MAP.md",
    "tests": "TEST_MAP.md",
    "build": "BUILD_MAP.md",
    "documentation": "DOCUMENTATION_MAP.md",
}


def markdown_cell(value):
    """Render a single-line Markdown table cell."""
    import html

    value = html.escape(str(value), quote=False)

    return (
        value.replace("\\", "&#92;")
        .replace("|", "&#124;")
        .replace("`", "&#96;")
        .replace("\r", "&#13;")
        .replace("\n", "&#10;")
    )


def markdown_table(headers, rows):
    """Render deterministic Markdown table content."""
    lines = [
        "| " + " | ".join(
            markdown_cell(item) for item in headers
        ) + " |",
        "| " + " | ".join(
            "---" for item in headers
        ) + " |",
    ]

    for row in rows:
        lines.append(
            "| " + " | ".join(
                markdown_cell(item) for item in row
            ) + " |"
        )

    return "\n".join(lines) + "\n"


def document_header(title, identity):
    """Identify the exact source snapshot in every map."""
    return (
        "# " + title + "\n\n"
        "Source identity: `" + identity + "`\n\n"
        "Generated by static source analysis. "
        "Not a runtime verification or security audit.\n\n"
    )


def structural_rows(records):
    """Render navigational records without raw source values."""
    for record in records:
        name = record.get(
            "name",
            record.get(
                "target",
                record.get(
                    "statement",
                    ", ".join(record.get("targets", [])),
                ),
            ),
        )

        yield (
            record["file"],
            record["line"],
            record["end_line"],
            record.get("scope", ""),
            record.get("record_kind", record.get("kind", "")),
            name,
            record.get("signature", ""),
        )


def file_rows(records):
    """Render repository file metadata."""
    for record in records:
        yield (
            record["path"],
            record["state"],
            record["category"],
            record["size"],
            record["sha256"],
        )


def render_documents(inventory, maps):
    """Render all inventory artifacts in memory."""
    public = public_inventory(inventory)
    identity = public["source_identity"]

    documents = {}

    documents["INVENTORY.json"] = canonical_json(public)
    documents["MAPS.json"] = canonical_json(maps)

    file_headers = (
        "Path", "Git state", "Category", "Bytes", "SHA-256",
    )

    documents["FILE_INVENTORY.md"] = (
        document_header("File inventory", identity)
        + markdown_table(
            file_headers,
            file_rows(public["files"]),
        )
        + "\n## Excluded entries\n\n"
        + markdown_table(
            ("Path", "Reason"),
            (
                (record["path"], record["reason"])
                for record in public["excluded"]
            ),
        )
    )

    for name, filename in MAP_DOCUMENTS.items():
        records = maps[name]

        content = document_header(
            name.capitalize() + " map",
            identity,
        )

        if name == "localization":
            content += (
                "Literal translation text is included. "
                "Review before external sharing.\n\n"
                "## Translation entries\n\n"
                + markdown_table(
                    ("File", "Line", "Source", "Translation"),
                    (
                        (
                            record["file"],
                            record["line"],
                            record["source"],
                            record["translation"],
                        )
                        for record in records["translations"]
                    ),
                )
                + "\n## Literal references\n\n"
                + markdown_table(
                    ("File", "Line", "Scope", "Source"),
                    (
                        (
                            record["file"],
                            record["line"],
                            record["scope"],
                            record["source"],
                        )
                        for record in records["references"]
                    ),
                )
            )

        elif name in ("build", "documentation"):
            content += markdown_table(
                file_headers,
                file_rows(records),
            )

        else:
            if name in (
                "gui", "configuration", "security",
            ):
                content += (
                    "Lexical candidates only. "
                    "Not an exhaustive semantic map.\n\n"
                )

            if name == "tests":
                content += (
                    "Test-named source symbols only. "
                    "No test execution or coverage claim.\n\n"
                )

            content += markdown_table(
                (
                    "File", "Start", "End", "Scope",
                    "Kind", "Symbol or expression", "Signature",
                ),
                structural_rows(records),
            )

        documents[filename] = content

    manifest = []

    for record in public["files"]:
        path = record["path"]

        # Keep the conventional checksum format unambiguous.
        if any(char in path for char in ("\r", "\n", "\\")):
            raise ValueError("Unsupported manifest path")

        manifest.append(
            record["sha256"] + "  " + path + "\n"
        )

    documents["SOURCE_MANIFEST.sha256"] = "".join(manifest)

    index = document_header("Source inventory", identity)

    index += (
        "## Repository identity\n\n"
        "- Branch: " + markdown_cell(public["branch"]) + "\n"
        "- HEAD: `" + public["head"] + "`\n"
        "- Schema version: " + str(public["schema_version"]) + "\n"
        "- Regular files: " + str(len(public["files"])) + "\n"
        "- Excluded entries: " + str(len(public["excluded"])) + "\n"
        "- Python modules: " + str(len(public["modules"])) + "\n"
        "\n## Documents\n\n"
    )

    for filename in sorted(documents):
        index += "- [" + filename + "](" + filename + ")\n"

    index += (
        "- [INVENTORY_MANIFEST.sha256]"
        "(INVENTORY_MANIFEST.sha256)\n"
        "\n## Limitations\n\n"
    )

    for limitation in public["limitations"]:
        index += "- " + limitation + "\n"

    index += (
        "- Localization exports contain literal translation text.\n"
        "- Ignored files are outside the inventory scope.\n"
        "- Review all artifacts before external sharing.\n"
        "- Verify the source identity before using line references.\n"
        "- Read the current source before modifying implementation.\n"
    )

    documents["INDEX.md"] = index

    artifacts = {
        filename: content.encode("utf-8")
        for filename, content in documents.items()
    }

    artifacts["INVENTORY_MANIFEST.sha256"] = "".join(
        hashlib.sha256(content).hexdigest()
        + "  " + filename + "\n"
        for filename, content in sorted(artifacts.items())
    ).encode("utf-8")

    return artifacts


def prepare_artifacts(root):
    """Collect and render one consistent repository snapshot."""
    inventory = collect_inventory(root)
    maps = collect_maps(root, inventory)

    if inventory["excluded"]:
        raise RuntimeError(
            "Repository contains excluded entries; "
            "review them before publication"
        )

    artifacts = render_documents(inventory, maps)

    files, excluded = repository_files(root)

    if files != inventory["files"]:
        raise RuntimeError("Source changed during rendering")

    if excluded != inventory["excluded"]:
        raise RuntimeError("Excluded entries changed")

    if inventory["head"] != git(
        root, "rev-parse", "HEAD"
    ).decode().strip():
        raise RuntimeError("Git HEAD changed")

    if inventory["branch"] != git(
        root, "branch", "--show-current"
    ).decode().strip():
        raise RuntimeError("Git branch changed")

    return artifacts, source_identity(inventory)


def output_location(root, destination):
    """Require a dedicated output directory outside the source tree."""
    root = Path(root).resolve(strict=True)
    destination = Path(destination).absolute()

    if destination.is_symlink():
        raise ValueError("Symbolic-link output is not supported")

    parent = destination.parent.resolve(strict=True)
    destination = parent / destination.name

    if destination == root:
        raise ValueError("Output cannot be the repository root")

    if destination.is_relative_to(root):
        raise ValueError("Output must be outside the repository")

    if root.is_relative_to(destination):
        raise ValueError("Output cannot contain the repository")

    return destination


def publish_inventory(root, destination, artifacts):
    """Publish into a new directory without replacing existing files."""
    destination = output_location(root, destination)

    # Exclusive directory creation preserves previous snapshots.
    destination.mkdir(mode=0o700, exist_ok=False)

    created = []

    try:
        for filename, content in sorted(artifacts.items()):
            if Path(filename).name != filename:
                raise ValueError("Invalid artifact filename")

            path = destination / filename

            with path.open("xb") as handle:
                created.append(path)
                handle.write(content)

            if path.read_bytes() != content:
                raise RuntimeError("Artifact verification failed")

        if {path.name for path in destination.iterdir()} != set(artifacts):
            raise RuntimeError("Unexpected output directory entries")

    except BaseException:
        for path in reversed(created):
            path.unlink()

        destination.rmdir()
        raise

    return destination


def verify_inventory(root, destination, artifacts):
    """Compare every artifact with a fresh source-derived rendering."""
    destination = output_location(root, destination)

    if not destination.is_dir():
        raise ValueError("Inventory directory does not exist")

    entries = {
        path.name: path
        for path in destination.iterdir()
    }

    if set(entries) != set(artifacts):
        raise RuntimeError("Inventory file set differs")

    for filename, expected in sorted(artifacts.items()):
        path = entries[filename]

        if path.is_symlink() or not path.is_file():
            raise RuntimeError("Invalid inventory artifact")

        if path.read_bytes() != expected:
            raise RuntimeError(
                "Stale or modified inventory artifact: " + filename
            )


def main(argv=None):
    """Generate a new inventory or verify an existing snapshot."""
    import argparse
    import sys

    parser = argparse.ArgumentParser(
        description="Static project source inventory",
        allow_abbrev=False,
    )

    actions = parser.add_mutually_exclusive_group(required=True)

    actions.add_argument(
        "--output-dir",
        type=Path,
        help="Create a new inventory directory",
    )

    actions.add_argument(
        "--verify-dir",
        type=Path,
        help="Verify an existing inventory against current sources",
    )

    args = parser.parse_args(argv)
    root = Path(__file__).resolve().parent

    try:
        destination = output_location(
            root,
            args.output_dir or args.verify_dir,
        )

        if args.output_dir and destination.exists():
            raise FileExistsError("Output directory already exists")

        artifacts, identity = prepare_artifacts(root)

        if args.output_dir:
            publish_inventory(root, destination, artifacts)
            action = "Generated"
        else:
            verify_inventory(root, destination, artifacts)
            action = "Verified"

    except (OSError, RuntimeError, ValueError, SyntaxError) as exc:
        print(
            "Inventory operation failed: "
            + type(exc).__name__,
            file=sys.stderr,
        )
        return 1

    print(action + " inventory:", destination)
    print("Source identity:", identity)
    print("Artifacts:", len(artifacts))
    print("Inventory operation: PASS")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
