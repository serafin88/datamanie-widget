"""Prepare an isolated, hash-verified Windows release environment."""

import argparse
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import re
import struct
import subprocess
import sys
import venv

PYTHON_VERSION = (3, 15, 3)
PIP_VERSION = "26.3"
ROOT = Path(__file__).resolve().parent
LOCK = ROOT / "requirements-windows.hashed.txt"
ORIGINAL_LOCK = ROOT / "requirements-windows.lock.txt"


def require(condition, message):
    """Raise a build error when a required invariant is false."""
    if not condition:
        raise RuntimeError(message)


def normalize(name):
    """Normalize distribution names for dependency inventory comparisons."""
    return re.sub(r"[-_.]+", "-", name).lower()


# Compare normalized package names and pinned versions.
# Pip verifies wheel content hashes during offline installation.
def read_lock(path, hashed):
    """Parse pinned package versions and require hashes when requested."""
    result = {}
    pattern = r"([A-Za-z0-9_.-]+)==([A-Za-z0-9_.+-]+)"
    if hashed:
        pattern += r" --hash=sha256:[0-9a-f]{64}"

    for line in path.read_text(encoding="utf-8-sig").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        match = re.fullmatch(pattern, line)
        require(match is not None, "Invalid lock entry: " + line)
        name = normalize(match.group(1))
        require(name not in result, "Duplicate package: " + name)
        result[name] = match.group(2)
    return result


# Filter inherited Python and pip environment configuration.
def clean_environment():
    """Remove inherited Python and pip settings from child environments."""
    env = {
        key: value for key, value in os.environ.items()
        if not key.upper().startswith(("PIP_", "PYTHON"))
    }
    env["PIP_CONFIG_FILE"] = os.devnull
    return env


def run(command, env):
    """Run a child command and propagate a nonzero exit status."""
    subprocess.run(command, env=env, check=True)


def inventory(python, env):
    """Read installed distribution names and versions using the target interpreter."""
    code = (
        "import importlib.metadata as m,json;"
        "print(json.dumps([(d.metadata['Name'],d.version)"
        " for d in m.distributions()]))"
    )
    output = subprocess.check_output(
        [str(python), "-I", "-B", "-c", code],
        env=env,
        encoding="utf-8"
    )
    result = {}
    for name, version in json.loads(output):
        name = normalize(name)
        require(name not in result, "Duplicate distribution: " + name)
        result[name] = version
    return result


def main():
    """Create a fresh external environment and install the verified offline lock."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--wheelhouse", required=True, type=Path)
    parser.add_argument("--venv", required=True, type=Path)
    args = parser.parse_args()

    require(sys.platform == "win32", "Windows required")
    require(platform.machine().upper() == "AMD64", "AMD64 required")
    require(struct.calcsize("P") == 8, "64-bit Python required")
    require(sys.version_info[:3] == PYTHON_VERSION,
            "Python 3.15.3 required")
    require(sys.prefix == sys.base_prefix,
            "Run with the base Python interpreter")

    expected = read_lock(ORIGINAL_LOCK, False)
    require("pip" not in expected, "Unexpected pip entry")
    expected["pip"] = PIP_VERSION
    require(read_lock(LOCK, True) == expected,
            "Dependency locks disagree")

    wheelhouse = args.wheelhouse.resolve(strict=True)
    target = args.venv.resolve()

    require(wheelhouse.is_dir(), "Wheelhouse missing")
    require(not target.exists(), "Build environment already exists")
    require(not target.is_relative_to(ROOT),
            "Build environment must be outside source tree")

    env = clean_environment()

    venv.EnvBuilder(
        system_site_packages=False,
        clear=False,
        with_pip=True
    ).create(target)

    python = target / "Scripts" / "python.exe"
    require(python.is_file(), "Virtual environment Python missing")

    before = inventory(python, env)
    require(set(before) == {"pip"}, "Environment is not pristine")

    pip = [
        str(python), "-I", "-B", "-m", "pip",
        "--isolated", "--disable-pip-version-check"
    ]

    run(pip + [
        "install",
        "--no-index",
        "--no-cache-dir",
        "--only-binary=:all:",
        "--require-hashes",
        "--force-reinstall",
        "--find-links", str(wheelhouse),
        "-r", str(LOCK)
    ], env)

    run(pip + ["check"], env)

    require(inventory(python, env) == expected,
            "Installed package inventory differs from lock")

    print("Controlled build environment ready")
    print("Interpreter:", python)
    print("Installed distributions:", len(expected))


if __name__ == "__main__":
    main()
