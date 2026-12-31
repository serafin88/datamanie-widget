"""Build the installer with the approved Inno Setup compiler."""

import argparse
import hashlib
from pathlib import Path
import subprocess

from build_application import verify_environment, run
from prepare_build_env import clean_environment, require

ROOT = Path(__file__).resolve().parent
DIST = ROOT / "dist" / "DatamanieWidget"
ISCC_SHA256 = (
    "0a8757031b33777e4c9cbffee40f11a506"
    "2b36d25cbe144c1db73b6102b80ad7"
)


# The approved hash covers ISCC.exe, not the entire compiler installation.
def verify_compiler(path):
    """Require the approved compiler executable hash and return its resolved path."""
    path = path.resolve(strict=True)
    require(path.is_file(), "Inno Setup compiler missing")
    require(path.name.casefold() == "iscc.exe",
            "Expected ISCC.exe")

    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    require(digest == ISCC_SHA256,
            "Unexpected Inno Setup compiler SHA256")

    print("Approved ISCC 6.7.3 executable verified", flush=True)
    return path


def verify_payload():
    """Check mandatory distribution files and run runtime verification."""
    require(DIST.is_dir(), "Application distribution missing")

    for relative in (
        "DatamanieWidget.exe",
        "DatamanieWidgetDebug.exe",
        "_internal/playwright/driver/node.exe",
        "LICENSE",
        "THIRD_PARTY_NOTICES.md",
        "licenses/Python-LICENSE.txt",
    ):
        require((DIST / relative).is_file(),
                "Missing payload file: " + relative)

    require(
        (DIST / "_internal" / "python315.dll").is_file(),
        "Python 3.15 runtime missing"
    )

    run(["-I", str(ROOT / "verify_runtime.py")])


def main():
    """Verify the build environment and payload before invoking Inno Setup."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--iscc", required=True, type=Path)
    args = parser.parse_args()

    verify_environment()
    compiler = verify_compiler(args.iscc)
    verify_payload()

    subprocess.run(
        [str(compiler), str(ROOT / "installer.iss")],
        cwd=ROOT,
        env=clean_environment(),
        check=True
    )

    print("Controlled installer build complete", flush=True)


if __name__ == "__main__":
    main()
