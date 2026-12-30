"""Validate required help assets and excluded native runtime components."""
from pathlib import Path
import hashlib
import re
import sys

def verify_help_payload(source_root, distribution_root):
    """Require both localized help files at their exact runtime paths."""
    for language in ("cs", "en"):
        relative = Path("help") / (language + ".html")
        source = source_root / relative
        # PyInstaller's onedir layout places bundled data under _internal.
        destination = distribution_root / "_internal" / relative

        # Reject linked roots and linked components beneath those roots.
        # Do not accept an asset redirected through a symlink or junction.
        for base, path in (
            (source_root, source),
            (distribution_root, destination),
        ):
            current = base
            if current.is_symlink() or current.is_junction():
                raise RuntimeError("Linked help payload root")

            for part in path.relative_to(base).parts:
                current = current / part
                if current.is_symlink() or current.is_junction():
                    raise RuntimeError(
                        f"Linked help payload path: {relative}"
                    )

            if not path.is_file():
                raise RuntimeError(
                    f"Missing help payload file: {relative}"
                )

        # Require byte identity with the reviewed source asset rather
        # than accepting an arbitrary file at the expected location.
        source_hash = hashlib.sha256(source.read_bytes()).digest()
        destination_hash = hashlib.sha256(
            destination.read_bytes()
        ).digest()

        if source_hash != destination_hash:
            raise RuntimeError(
                f"Help payload hash mismatch: {relative}"
            )


def main():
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

    try:
        verify_help_payload(
            Path(__file__).resolve().parent, root
        )
    except (RuntimeError, OSError) as exc:
        sys.exit(str(exc))

    print("Help payload distribution guard passed")


if __name__ == "__main__":
    main()
