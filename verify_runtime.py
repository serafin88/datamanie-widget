"""Reject distributions containing separately bundled MSVC runtime DLLs."""
from pathlib import Path
import re
import sys

root = Path("dist/DatamanieWidget")
if not root.is_dir():
    sys.exit("Distribution missing")
files = [p for p in root.rglob("*") if p.is_file() and re.fullmatch(r"(?:msvcp140|vcruntime140|concrt140|vccorlib140|vcomp140).*\.dll", p.name, re.I)]
if files:
    sys.exit("Unexpected MSVC DLLs: " + ", ".join(str(p) for p in files))
print("MSVC distribution guard passed")
