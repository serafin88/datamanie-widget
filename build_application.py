"""Build the Windows application using a controlled environment."""

import importlib.metadata
from pathlib import Path
import platform
import struct
import subprocess
import sys

from prepare_build_env import (
    PYTHON_VERSION,
    PIP_VERSION,
    ORIGINAL_LOCK,
    LOCK,
    clean_environment,
    normalize,
    read_lock,
    require,
)

ROOT = Path(__file__).resolve().parent


# Verify installed distribution inventory and metadata locations.
# This does not independently hash every installed package file.
def verify_environment():
    """Require the pinned isolated Windows interpreter and distribution inventory."""
    require(sys.platform == "win32", "Windows required")
    require(platform.machine().upper() == "AMD64", "AMD64 required")
    require(struct.calcsize("P") == 8, "64-bit Python required")
    require(sys.version_info[:3] == PYTHON_VERSION,
            "Unexpected Python version")
    require(sys.prefix != sys.base_prefix,
            "Isolated build environment required")

    prefix = Path(sys.prefix).resolve()
    require(not prefix.is_relative_to(ROOT),
            "Build environment must be outside source tree")

    config = prefix / "pyvenv.cfg"
    require(config.is_file(), "Virtual environment config missing")

    settings = {}
    for line in config.read_text(encoding="utf-8").splitlines():
        if "=" in line:
            key, value = line.split("=", 1)
            settings[key.strip().lower()] = value.strip().lower()

    require(
        settings.get("include-system-site-packages") == "false",
        "System site packages must be disabled"
    )

    expected = read_lock(ORIGINAL_LOCK, False)
    require("pip" not in expected, "Unexpected pip entry")
    expected["pip"] = PIP_VERSION

    require(read_lock(LOCK, True) == expected,
            "Dependency locks disagree")

    installed = {}

    for dist in importlib.metadata.distributions():
        name = normalize(dist.metadata["Name"])
        require(name not in installed,
                "Duplicate distribution: " + name)
        installed[name] = dist.version

        location = Path(dist.locate_file("")).resolve()
        require(location.is_relative_to(prefix),
                "External distribution: " + name)

    require(installed == expected,
            "Installed package inventory differs from lock")

    print("Controlled environment inventory verified", flush=True)


def run(arguments):
    """Execute a build command with sanitized environment and checked status."""
    command = [sys.executable, "-X", "utf8", "-B", *arguments]
    print("Running:", " ".join(arguments), flush=True)

    subprocess.run(
        command,
        cwd=ROOT,
        env=clean_environment(),
        check=True
    )


def main():
    """Build the application and verify runtime files and license notices."""
    verify_environment()

    run([
        "-I", "-m", "pip",
        "--isolated", "--disable-pip-version-check", "check"
    ])

    run([
        "-I", "-m", "PyInstaller",
        "--noconfirm", "--clean", "DatamanieWidget.spec"
    ])

    run(["-I", str(ROOT / "verify_runtime.py")])
    run(["-I", str(ROOT / "collect_licenses.py")])

    print("Controlled application build complete", flush=True)


if __name__ == "__main__":
    main()
