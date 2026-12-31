"""Mandatory source and distribution release gates."""

import argparse
import hashlib
import os
from pathlib import Path
import subprocess
import sys

from prepare_build_env import clean_environment, require

ROOT = Path(__file__).resolve().parent
DIST = ROOT / "dist" / "DatamanieWidget"
INSTALLER = ROOT / "installer-output" / "DatamanieWidget-Setup-1.3.0.exe"

UNITTEST_MODULES = (
    "test_data_validation",
    "test_setup_flow",
    "test_setup_commit",
    "test_setup_install",
    "test_log_manager",
    "test_o2_origin",
    "test_o2_parser",
    "test_request_auth",
    "test_request_budget",
    "test_request_worker",
    "test_session_integration",
    "test_widget_gui",
    "test_widget_values",
    "test_worker_lifecycle",
    "test_release_gates",
    "test_auth_protection",
    "test_credentials_lifecycle",
    "test_instance_migration_linux",
    "test_source_inventory",
    "test_startup_failure_linux",
    "test_startup_linux",
    "test_tray",
    "test_tray_linux",
    "test_tray_windows",
    "test_uninstall_cli_linux",
    "test_uninstall_frontend_linux",
    "test_uninstall_icon_linux",
    "test_uninstall_linux",
    "test_credit_balances",
    "test_credit_enrichment",
    "test_credit_integration",
    "test_credit_presentation",
    "test_native_installation",
    "test_startup_cli",
    "test_startup_dispatch",
)

REGRESSION_SCRIPTS = (
    "test_demo_isolation.py",
    "test_error_labels.py",
    "test_localization.py",
    "test_security.py",
    "test_security_regressions.py",
)

NATIVE_NOTICES = (
    "qtbase-everywhere-src-6.12.1/src/3rdparty/libpsl/PSL-LICENSE.txt",
    "qtbase-everywhere-src-6.12.1/src/3rdparty/sha3/BRG_ENDIAN_LICENSE",
    "qtbase-everywhere-src-6.12.1/src/3rdparty/sha3/CC0_LICENSE",
    "Python-3.15.3/Modules/_decimal/libmpdec/README.txt",
    "Python-3.15.3/Modules/_hacl/README.md",
    "Python-3.15.3/Modules/expat/COPYING",
    "cpython-source-deps-xz-5.8.1.1/COPYING",
    "cpython-source-deps-xz-5.8.1.1/COPYING.0BSD",
    "cpython-source-deps-zlib-ng-2.2.5/LICENSE.md",
)


def run(*arguments):
    """Execute a bounded child command in the controlled Windows environment."""
    env = clean_environment()
    env["QT_QPA_PLATFORM"] = "windows"
    subprocess.run(
        [sys.executable, "-E", "-s", "-X", "utf8", "-B", *arguments],
        cwd=ROOT,
        env=env,
        check=True,
        timeout=300
    )


def source_regression():
    """Compile root Python sources and run the required regression suites."""
    for path in sorted(ROOT.glob("*.py")):
        compile(path.read_bytes(), str(path), "exec")

    print("Source syntax verified", flush=True)

    run("-m", "unittest", "-v", *UNITTEST_MODULES)

    for name in REGRESSION_SCRIPTS:
        print("Regression:", name, flush=True)
        run(name)

    print("Source regression complete", flush=True)


def same_file(source, destination):
    """Require byte-identical reference and distributed notice content."""
    require(source.is_file(), "Missing reference: " + str(source))
    require(destination.is_file(), "Missing notice: " + str(destination))
    require(
        hashlib.sha256(source.read_bytes()).digest() ==
        hashlib.sha256(destination.read_bytes()).digest(),
        "Notice content mismatch: " + str(destination)
    )


def verify_notices():
    """Verify required project, Python and native dependency notices."""
    for name in NATIVE_NOTICES:
        same_file(
            ROOT / "native-notices" / name,
            DIST / "licenses" / "native" / name
        )

    for name in ("LICENSE", "THIRD_PARTY_NOTICES.md"):
        same_file(ROOT / name, DIST / name)

    same_file(
        Path(sys.base_prefix) / "LICENSE.txt",
        DIST / "licenses" / "Python-LICENSE.txt"
    )

    for name in (
        "LGPL_LIBRARY_REPLACEMENT.md",
        "NATIVE_PROVENANCE.md",
        "QT_SOURCES.md",
        "QT_SOURCE_SHA256SUMS.txt",
        "V1.1.0_PE_SHA256SUMS.txt",
    ):
        same_file(ROOT / "docs" / name, DIST / "docs" / name)

    print("Required native and project notices verified", flush=True)


# Privacy approvals bind scope, path, line, category and file hash.
# A changed file requires renewed review of its approved findings.
def verify_privacy(root, scope):
    """Reject scanner findings not covered by exact scope and hash approvals."""
    import json
    import re

    policy = json.loads(
        (ROOT / "privacy-review.json").read_text(encoding="utf-8")
    )

    result = subprocess.run(
        [
            sys.executable, "-I", "-X", "utf8", "-B",
            str(ROOT / "audit_privacy.py"), str(root)
        ],
        cwd=ROOT,
        env=clean_environment(),
        capture_output=True,
        encoding="utf-8",
        errors="strict",
        timeout=300
    )

    require(result.returncode in (0, 1),
            "Privacy scanner execution failed")
    require(not result.stderr, "Privacy scanner stderr")

    lines = result.stdout.splitlines()
    require(bool(lines), "Missing privacy scan output")

    summary = re.fullmatch(
        r"(\d+) files inventoried; (\d+) findings for manual review\. "
        r"Binary contents and images require separate review\.",
        lines[-1]
    )

    require(summary is not None, "Missing privacy scan summary")
    require(int(summary[1]) > 0, "Empty privacy scan")
    require(int(summary[2]) == len(lines) - 1,
            "Privacy finding count mismatch")
    require(result.returncode == int(bool(lines[:-1])),
            "Privacy scanner exit code mismatch")

    approved = {
        (item["path"], item["line"], item["category"]): item
        for item in policy[scope]
    }

    rejected = []

    for line in lines[:-1]:
        match = re.fullmatch(r"(.+):(\d+): (.+)", line)

        if not match:
            rejected.append(line)
            continue

        name, number, category = match.groups()
        name = name.replace("\\", "/")
        key = (name, int(number), category)
        item = approved.get(key)
        path = root / name

        if (
            item is None
            or not path.is_file()
            or not path.resolve().is_relative_to(root.resolve())
            or hashlib.sha256(path.read_bytes()).hexdigest()
                != item["file_sha256"]
        ):
            rejected.append(line)

    for line in rejected:
        print("Unapproved privacy finding:", line)

    require(not rejected, "Unapproved privacy findings")

    print(
        "Privacy gate:", scope,
        "| Files:", summary[1],
        "| Reviewed findings:", summary[2],
        flush=True
    )


def inventory(root, exclude=()):
    """Record file sizes and hashes; reject symlinks and junctions."""
    result = {}
    for path in sorted(root.rglob("*")):
        require(not path.is_symlink(), "Unexpected symlink")
        require(not path.is_junction(), "Unexpected junction")
        if not path.is_file():
            continue
        name = path.relative_to(root).as_posix()
        if name.split("/")[0] in exclude:
            continue
        result[name] = {
            "size": path.stat().st_size,
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest()
        }
    require(bool(result), "Empty file inventory")
    return result


def source_inventory():
    """Inventory source inputs excluding generated top-level directories."""
    return inventory(
        ROOT,
        exclude=(".git", "build", "dist", "installer-output", "__pycache__")
    )


def record_source_inputs():
    """Create the pre-build source inventory in the build environment."""
    import json
    target = Path(sys.prefix) / "release-source-inputs.json"
    with target.open("x", encoding="utf-8") as stream:
        json.dump(source_inventory(), stream, indent=2, sort_keys=True)
    print("Source input inventory recorded", flush=True)


# Manifest gate results assume the complete release orchestration.
# A standalone post-installer invocation is not evidence of earlier gates.
def write_build_manifest(iscc):
    """Verify unchanged inputs and record evidence after the controlled orchestration.

    The earlier gate flags rely on execution through build_release.py; this
    function does not independently prove those stages ran.
    """
    import json
    from importlib.metadata import distributions
    from build_installer import verify_compiler

    require(iscc is not None, "Missing compiler reference")
    compiler = verify_compiler(iscc)

    recorded = json.loads(
        (Path(sys.prefix) / "release-source-inputs.json")
        .read_text(encoding="utf-8")
    )

    require(
        source_inventory() == recorded,
        "Source inputs changed during release build"
    )

    require(INSTALLER.is_file(), "Installer missing")
    require(INSTALLER.stat().st_size > 0, "Empty installer")

    manifest = {
        "schema": 1,
        "release": "1.3.0",
        "python": sys.version,
        "packages": sorted(
            (d.metadata["Name"], d.version)
            for d in distributions()
        ),
        "compiler": {
            "version": "6.7.3",
            "sha256": hashlib.sha256(compiler.read_bytes()).hexdigest()
        },
        "source_inputs": recorded,
        "distribution": inventory(DIST),
        "installer": {
            "name": INSTALLER.name,
            "size": INSTALLER.stat().st_size,
            "sha256": hashlib.sha256(INSTALLER.read_bytes()).hexdigest()
        },
        "automated_gates": {
            "source_regression": "PASS",
            "source_privacy": "PASS",
            "distribution_runtime": "PASS",
            "required_notices": "PASS",
            "distribution_privacy": "PASS"
        },
        "publication_status": "HOLD",
        "limitations": [
            "Installer extraction and packaged acceptance are separate.",
            "Privacy scanning is heuristic.",
            "Bit-for-bit reproducibility is not established."
        ]
    }

    target = INSTALLER.parent / "build-manifest.json"

    with target.open("x", encoding="utf-8") as stream:
        json.dump(manifest, stream, indent=2, sort_keys=True)
        stream.write("\n")

    print("Build manifest:", target.name)
    print("Payload files:", len(manifest["distribution"]))
    print("Installer SHA256:", manifest["installer"]["sha256"])
    print("Manifest SHA256:", hashlib.sha256(target.read_bytes()).hexdigest())


def main():
    """Dispatch the requested mandatory release gate."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--phase", required=True,
        choices=("pre-build", "pre-installer", "post-installer")
    )
    parser.add_argument("--iscc", type=Path)
    args = parser.parse_args()

    if args.phase == "pre-build":
        source_regression()
        verify_privacy(ROOT, "source")
        record_source_inputs()
        return

    if args.phase == "pre-installer":
        run("verify_runtime.py")
        verify_notices()
        verify_privacy(DIST, "distribution")
        return

    if args.phase == "post-installer":
        require(INSTALLER.is_file(), "Installer missing")
        write_build_manifest(args.iscc)


if __name__ == "__main__":
    main()
