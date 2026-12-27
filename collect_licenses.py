"""Collect upstream notices from the exact build environment; never copy credentials."""
from importlib.metadata import PackageNotFoundError, distribution
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parent
DIST = ROOT / "dist" / "DatamanieWidget"
PACKAGES = ("PySide6", "PySide6_Essentials", "PySide6_Addons", "shiboken6", "playwright", "greenlet", "tomli", "keyring", "jaraco.classes", "jaraco.context", "jaraco.functools", "more-itertools", "pywin32-ctypes", "pywin32", "pyinstaller", "pyinstaller-hooks-contrib", "packaging", "setuptools")

def verify_optional_tomli_absent():
    """Reject standalone tomli payload without package license metadata."""
    from PyInstaller.archive.readers import CArchiveReader

    for path in DIST.rglob("*"):
        if not path.is_file():
            continue
        parts = path.relative_to(DIST).parts
        if parts[0].casefold() in {"licenses", "docs"}:
            continue
        if any(part.casefold() == "tomli" for part in parts):
            raise SystemExit("Standalone tomli payload without package metadata")
        if path.name.casefold().startswith("tomli."):
            raise SystemExit("Standalone tomli file without package metadata")

    for name in ("DatamanieWidget.exe", "DatamanieWidgetDebug.exe"):
        archive = CArchiveReader(str(DIST / name))
        pyz_entries = [
            entry for entry in archive.toc
            if entry.casefold().endswith(".pyz")
        ]
        if not pyz_entries:
            raise SystemExit("Missing embedded PYZ: " + name)
        for entry in pyz_entries:
            pyz = archive.open_embedded_archive(entry)
            if any(
                module == "tomli" or module.startswith("tomli.")
                for module in pyz.toc
            ):
                raise SystemExit("Standalone tomli in embedded PYZ: " + name)

    print("Standalone tomli absent; package notice not required")


def main():
    if not (DIST / "DatamanieWidget.exe").is_file():
        raise SystemExit("Build the application first.")
    target = DIST / "licenses"
    target.mkdir(exist_ok=True)
    shutil.copytree(ROOT / "licenses", target, dirs_exist_ok=True)
    for name in PACKAGES:
        try:
            pkg = distribution(name)
        except PackageNotFoundError:
            if name != "tomli":
                raise
            verify_optional_tomli_absent()
            continue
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
    # Preserve repository-relative documentation links in the installed distribution.
    docs_target = DIST / "docs"
    docs_target.mkdir(exist_ok=True)
    for name in ('LGPL_LIBRARY_REPLACEMENT.md', 'NATIVE_PROVENANCE.md', 'QT_SOURCES.md', 'QT_SOURCE_SHA256SUMS.txt', 'V1.1.0_PE_SHA256SUMS.txt'):
        shutil.copyfile(ROOT / "docs" / name, docs_target / name)
    python_license = Path(sys.base_prefix) / "LICENSE.txt"
    if not python_license.is_file():
        raise SystemExit("Missing Python LICENSE.txt")
    shutil.copyfile(python_license, target / "Python-LICENSE.txt")
    # Exact upstream native notices must be supplied and reviewed before publication.
    native = ROOT / "native-notices"
    if not native.is_dir():
        raise SystemExit("Missing native license collection")
    # Retain historical renderer notices in the repository, not in new distributions.
    # The Mesa/LLVM software OpenGL renderer is excluded by the PyInstaller spec.
    shutil.copytree(native, target / "native", dirs_exist_ok=True,
                    ignore=shutil.ignore_patterns("mesa-11.2.2", "llvm-3.6.2.src"))
    print("License collection complete; see docs/RELEASE_CHECKLIST.md for publication gates.")

if __name__ == "__main__":
    main()
