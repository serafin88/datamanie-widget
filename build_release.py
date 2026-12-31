"""Controlled Windows release orchestration."""

import argparse
from pathlib import Path
import subprocess
import sys

from prepare_build_env import (
    PYTHON_VERSION, clean_environment, require
)

ROOT = Path(__file__).resolve().parent


def run(python, script, *args):
    """Run a build stage with the selected interpreter and sanitized environment."""
    subprocess.run(
        [
            str(python), "-E", "-s", "-X", "utf8", "-B",
            str(ROOT / script), *map(str, args)
        ],
        cwd=ROOT,
        env=clean_environment(),
        check=True
    )


# Orchestrate pre-build, pre-installer and post-installer gates.
# Start from a clean source snapshot and a new external environment.
def main():
    """Build from a fresh snapshot with a new external environment and all three gate phases."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--wheelhouse", required=True, type=Path)
    parser.add_argument("--venv", required=True, type=Path)
    parser.add_argument("--iscc", required=True, type=Path)
    args = parser.parse_args()

    require(sys.platform == "win32", "Windows required")
    require(sys.version_info[:3] == PYTHON_VERSION,
            "Unexpected base Python version")
    require(sys.prefix == sys.base_prefix,
            "Base Python required")

    gate = ROOT / "release_gates.py"
    require(gate.is_file(),
            "Mandatory release gates not implemented")


    for name in ("build", "dist", "installer-output"):
        require(
            not (ROOT / name).exists(),
            "Release requires a fresh source snapshot: " + name
        )

    target = args.venv.resolve()
    require(not target.exists(),
            "Release environment already exists")

    run(
        sys.executable, "prepare_build_env.py",
        "--wheelhouse", args.wheelhouse.resolve(strict=True),
        "--venv", target
    )

    python = target / "Scripts" / "python.exe"

    run(python, "release_gates.py", "--phase", "pre-build")
    run(python, "build_application.py")
    run(python, "release_gates.py", "--phase", "pre-installer")
    run(
        python, "build_installer.py",
        "--iscc", args.iscc.resolve(strict=True)
    )
    run(python, "release_gates.py", "--phase", "post-installer",
        "--iscc", args.iscc.resolve(strict=True))

    print("Controlled release build complete")


if __name__ == "__main__":
    main()
