"""Run the complete source regression on supported Linux X11 systems.

The Windows release gate remains unchanged. This runner uses its
authoritative test inventory with the native Linux Qt backend.
"""

import ast
import hashlib
import os
from pathlib import Path
import subprocess
import sys


ROOT = Path(__file__).resolve().parent


def configuration():
    """Read test names without executing Windows release orchestration."""
    tree = ast.parse((ROOT / "release_gates.py").read_bytes())
    result = {}

    for name in ("UNITTEST_MODULES", "REGRESSION_SCRIPTS"):
        matches = [
            ast.literal_eval(node.value)
            for node in tree.body
            if isinstance(node, ast.Assign)
            and any(
                isinstance(target, ast.Name)
                and target.id == name
                for target in node.targets
            )
        ]
        if len(matches) != 1:
            raise RuntimeError("Invalid regression configuration: " + name)
        result[name] = matches[0]

    return result


def source_inventory():
    """Detect changes to project-owned Python sources during testing."""
    paths = sorted(
        list(ROOT.glob("*.py"))
        + list((ROOT / "packaging/linux").rglob("*.py"))
    )
    return {
        str(path.relative_to(ROOT)):
        hashlib.sha256(path.read_bytes()).hexdigest()
        for path in paths
    }


def main():
    if sys.platform != "linux" or os.geteuid() == 0:
        raise RuntimeError("Unprivileged Linux session required")

    if os.environ.get("XDG_SESSION_TYPE") != "x11":
        raise RuntimeError("Native X11 session required")

    if sys.prefix == sys.base_prefix:
        raise RuntimeError("Dedicated virtual environment required")

    config = configuration()
    modules = config["UNITTEST_MODULES"]
    scripts = config["REGRESSION_SCRIPTS"]

    names = [name + ".py" for name in modules] + list(scripts)
    discovered = {path.name for path in ROOT.glob("test_*.py")}

    # New or missing test files must not silently escape coverage.
    if len(names) != len(set(names)) or set(names) != discovered:
        raise RuntimeError("Regression test inventory mismatch")

    before = source_inventory()

    for name in before:
        path = ROOT / name
        compile(path.read_bytes(), str(path), "exec")

    print("Source syntax: PASS", flush=True)
    print("Python sources:", len(before), flush=True)
    print("Unittest modules:", len(modules), flush=True)
    print("Standalone scripts:", len(scripts), flush=True)

    env = os.environ.copy()
    env["QT_QPA_PLATFORM"] = "xcb"

    def run(*arguments):
        subprocess.run(
            [
                sys.executable,
                "-E", "-s", "-X", "utf8", "-u", "-B",
                *arguments,
            ],
            cwd=ROOT,
            env=env,
            check=True,
            timeout=300,
        )

    try:
        run("-m", "unittest", "-v", *modules)

        for script in scripts:
            print("Regression:", script, flush=True)
            run(script)
    finally:
        if source_inventory() != before:
            raise RuntimeError("Python sources changed during regression")

    print("Python source integrity: PASS", flush=True)
    print("Linux regression execution: PASS", flush=True)


if __name__ == "__main__":
    main()
