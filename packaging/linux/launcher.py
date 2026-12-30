"""Bootstrap the private native Linux application runtime."""

import os
import sys
from pathlib import Path


INSTALL_ROOT = Path("/usr/lib/datamanie-widget")


def main():
    """Initialize the installed runtime and delegate to the application."""
    if sys.platform != "linux":
        raise RuntimeError("Native Linux runtime required")

    if not sys.flags.isolated or not sys.dont_write_bytecode:
        raise RuntimeError("Isolated Python runtime required")

    root = Path(__file__).resolve().parent

    if root != INSTALL_ROOT:
        raise RuntimeError("Unexpected application installation directory")

    vendor = root / "vendor"

    if not (root / "app.py").is_file():
        raise RuntimeError("Application entry point unavailable")

    if not (vendor / "playwright" / "__init__.py").is_file():
        raise RuntimeError("Private Playwright runtime unavailable")

    if not (
        vendor / "playwright" / "driver" / "package" / "cli.js"
    ).is_file():
        raise RuntimeError("Private Playwright driver unavailable")

    for name in (
        "NODE_OPTIONS",
        "NODE_PATH",
        "PLAYWRIGHT_BROWSERS_PATH",
    ):
        os.environ.pop(name, None)

    os.environ["PLAYWRIGHT_NODEJS_PATH"] = "/usr/bin/node"

    # The package manager owns both application import directories.
    sys.path.insert(0, str(root))
    sys.path.insert(0, str(vendor))

    import app

    return app.main()


if __name__ == "__main__":
    raise SystemExit(main())
