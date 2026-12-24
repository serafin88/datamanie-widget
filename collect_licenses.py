"""Collect upstream notices from the exact build environment; never copy credentials."""
from importlib.metadata import distribution
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parent
DIST = ROOT / "dist" / "DatamanieWidget"
PACKAGES = ("PySide6", "PySide6_Essentials", "PySide6_Addons", "shiboken6", "playwright", "greenlet", "keyring", "jaraco.classes", "jaraco.context", "jaraco.functools", "more-itertools", "pywin32-ctypes", "pywin32", "pyinstaller", "pyinstaller-hooks-contrib", "packaging", "setuptools")

def main():
    if not (DIST / "DatamanieWidget.exe").is_file():
        raise SystemExit("Build the application first.")
    target = DIST / "licenses"
    target.mkdir(exist_ok=True)
    shutil.copytree(ROOT / "licenses", target, dirs_exist_ok=True)
    for name in PACKAGES:
        pkg = distribution(name)
        found = 0
        for entry in pkg.files or ():
            if not any(part.endswith(".dist-info") for part in entry.parts):
                continue
            if not entry.name.lower().startswith(("license", "licence", "copying", "notice", "gpl", "lgpl")):
                continue
            source = Path(pkg.locate_file(entry))
            if source.is_file():
                dest = target / name / Path(*entry.parts[1:])
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(source, dest)
                found += 1
        if not found:
            raise SystemExit(f"Missing upstream notices: {name}")
    for name in ("LICENSE", "THIRD_PARTY_NOTICES.md"):
        shutil.copyfile(ROOT / name, DIST / name)
    shutil.copyfile(ROOT / "docs" / "LGPL_LIBRARY_REPLACEMENT.md", DIST / "LGPL_LIBRARY_REPLACEMENT.md")
    python_license = Path(sys.base_prefix) / "LICENSE.txt"
    if not python_license.is_file():
        raise SystemExit("Missing Python LICENSE.txt")
    shutil.copyfile(python_license, target / "Python-LICENSE.txt")
    # Exact upstream native notices must be supplied and reviewed before publication.
    native = ROOT / "native-notices"
    if not native.is_dir():
        raise SystemExit("Missing native license collection")
    shutil.copytree(native, target / "native", dirs_exist_ok=True)
    print("License collection complete; see docs/RELEASE_CHECKLIST.md for publication gates.")

if __name__ == "__main__":
    main()
