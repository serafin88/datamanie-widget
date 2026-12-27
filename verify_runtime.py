"""Reject distributions containing excluded native runtime components."""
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

# Qt Widgets uses raster painting; prevent accidental reintroduction of Mesa/LLVM.
renderers = [p for p in root.rglob("*") if p.is_file() and p.name.lower() == "opengl32sw.dll"]
if renderers:
    sys.exit("Unexpected software OpenGL renderer: " + ", ".join(str(p) for p in renderers))
print("Software OpenGL renderer guard passed")

# The widget uses Playwright for networking, not Qt Network.
# Reject accidental reintroduction of the excluded native components.
qt_network_names = {
    "qt6network.dll",
    "qtnetwork.pyd",
    "qtuiotouchplugin.dll",
    "qnetworklistmanager.dll",
    "qcertonlybackend.dll",
    "qopensslbackend.dll",
    "qschannelbackend.dll",
}
qt_network_files = [
    p for p in root.rglob("*")
    if p.is_file() and p.name.casefold() in qt_network_names
]
if qt_network_files:
    sys.exit(
        "Unexpected Qt Network components: "
        + ", ".join(str(p) for p in qt_network_files)
    )
print("Qt Network distribution guard passed")

# Reject unused Qt image format plugins.
unused_image_plugins = {
    "qgif.dll", "qicns.dll", "qjpeg.dll",
    "qtga.dll", "qtiff.dll", "qwbmp.dll",
    "qwebp.dll",
}
unexpected_image_plugins = sorted(
    str(p.relative_to(root))
    for p in root.rglob("*")
    if p.is_file()
    and p.name.casefold() in unused_image_plugins
)
if unexpected_image_plugins:
    sys.exit(
        "Unexpected Qt image format plugins: "
        + ", ".join(unexpected_image_plugins)
    )
print("Qt image format distribution guard passed")
