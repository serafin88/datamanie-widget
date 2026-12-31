#!/usr/bin/env python3
"""Build the native Linux DEB from an explicitly verified payload."""

import argparse
import gzip
import hashlib
import os
import re
import shutil
import stat
import struct
import subprocess
import sys
import tempfile
from pathlib import Path, PurePosixPath


ROOT = Path(__file__).resolve().parents[2]
PACKAGING = ROOT / "packaging/linux"

PAYLOAD_MANIFEST_SHA256 = (
    "134de4b95f0c774b35fc7809b1265c155d28fc1e8290a58b259d0ccdb4904fe2"
)

PROVENANCE_SHA256 = (
    "d078b1c63cdf471178ca048cb79fed8558e08c864c91478619b7461fb2e24ec1"
)

# Explicit application runtime allowlist. Linux locking and removal
# modules are required by the installed application; regression
# tests and development tooling are not part of this inventory.
RUNTIME_FILES = (
    "app.py",
    "data_validation.py",
    "setup_flow.py",
    "setup_dialog.py",
    "setup_commit.py",
    "setup_install.py",
    "error_types.py",
    "instance_linux.py",
    "log_manager.py",
    "o2_auth.py",
    "o2_client.py",
    "o2_parser.py",
    "request_budget.py",
    "startup_linux.py",
    "tray_linux.py",
    "translations.py",
    "translations_en.py",
    "uninstall_linux.py",
    "DatamanieWidget.ico",
    # Preserve the nested help directory relative to the runtime module.
    "help/cs.html",
    "help/en.html",
)

LICENSE_FILES = (
    "playwright-1.66.1.dist-info/licenses/LICENSE",
    "playwright/driver/LICENSE",
    "playwright/driver/package/LICENSE",
    "playwright/driver/package/NOTICE",
    "playwright/driver/package/ThirdPartyNotices.txt",
    "playwright/driver/package/lib/serverRegistry.js.LICENSE",
    "playwright/driver/package/lib/utilsBundle.js.LICENSE",
    "playwright/driver/package/lib/webp_codec.LICENSE",
)


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def regular_file(path):
    require(
        stat.S_ISREG(path.lstat().st_mode),
        f"Not a regular file: {path}"
    )


def tree_files(directory):
    require(
        stat.S_ISDIR(directory.lstat().st_mode),
        f"Not a regular directory: {directory}"
    )

    result = {}

    for path in sorted(directory.rglob("*")):
        mode = path.lstat().st_mode

        if stat.S_ISDIR(mode):
            continue

        require(
            stat.S_ISREG(mode),
            f"Unsupported filesystem object: {path}"
        )

        relative = path.relative_to(directory).as_posix()
        result[relative] = path

    return result


def verify_payload(payload):
    files = tree_files(payload)

    manifest = payload / "PAYLOAD.sha256"
    provenance = payload / "PROVENANCE.json"

    require(
        sha256(manifest) == PAYLOAD_MANIFEST_SHA256,
        "Payload manifest identity mismatch"
    )

    require(
        sha256(provenance) == PROVENANCE_SHA256,
        "Payload provenance identity mismatch"
    )

    expected = {}

    for line in manifest.read_text(
        encoding="utf-8"
    ).splitlines():

        match = re.fullmatch(
            r"([0-9a-f]{64}) [ *](.+)", line
        )

        require(match is not None, "Invalid manifest entry")

        digest, name = match.groups()
        relative = PurePosixPath(name)

        require(
            not relative.is_absolute()
            and ".." not in relative.parts
            and relative.as_posix() == name,
            f"Unsafe manifest path: {name}"
        )

        require(
            name not in expected,
            f"Duplicate manifest entry: {name}"
        )

        expected[name] = digest

    require(
        len(expected) == 240,
        "Unexpected payload manifest entry count"
    )

    require(
        set(files) == set(expected) | {"PAYLOAD.sha256"},
        "Unexpected payload file inventory"
    )

    for name, digest in expected.items():
        require(
            sha256(files[name]) == digest,
            f"Payload checksum mismatch: {name}"
        )

        require(
            name == "PROVENANCE.json"
            or name.startswith("vendor/"),
            f"Unexpected payload location: {name}"
        )

        require(
            "__pycache__" not in PurePosixPath(name).parts
            and not name.endswith((".pyc", ".pyo")),
            f"Unexpected bytecode file: {name}"
        )

    require(
        "vendor/playwright/driver/node" not in files,
        "Bundled Node.js is prohibited"
    )

    require(
        "vendor/playwright/__init__.py" in files
        and "vendor/playwright/driver/package/cli.js" in files,
        "Private runtime is incomplete"
    )

    for name in LICENSE_FILES:
        require(
            "vendor/" + name in files,
            f"Missing upstream notice: {name}"
        )

    print("Verified payload entries:", len(expected))

    return files


def set_mode(path, mode):
    path.chmod(mode)

    actual = stat.S_IMODE(path.lstat().st_mode)

    require(
        actual == mode,
        f"Permission mismatch: {path}: "
        f"expected {oct(mode)}, got {oct(actual)}"
    )


def copy_file(source, destination, mode=0o644):
    regular_file(source)

    destination.parent.mkdir(
        parents=True, exist_ok=True
    )

    require(
        not destination.exists(),
        f"Duplicate destination: {destination}"
    )

    shutil.copyfile(source, destination)
    set_mode(destination, mode)

    require(
        sha256(source) == sha256(destination),
        f"Copy verification failed: {destination}"
    )


def write_file(destination, content):
    destination.parent.mkdir(
        parents=True, exist_ok=True
    )

    with destination.open(
        "x", encoding="utf-8", newline="\n"
    ) as stream:
        stream.write(content)

    set_mode(destination, 0o644)


def install_icon(stage):
    from PySide6.QtGui import QImage

    source = ROOT / "DatamanieWidget.ico"

    regular_file(source)

    data = source.read_bytes()

    require(len(data) >= 6, "Truncated ICO header")

    reserved, kind, count = struct.unpack_from(
        "<HHH", data, 0
    )

    require(
        reserved == 0 and kind == 1 and count > 0,
        "Invalid ICO header"
    )

    require(
        6 + count * 16 <= len(data),
        "Truncated ICO directory"
    )

    dimensions = set()

    for index in range(count):
        entry = data[
            6 + index * 16:6 + (index + 1) * 16
        ]

        width, height, colors, reserved, planes, depth, size, offset = (
            struct.unpack("<BBBBHHII", entry)
        )

        width = width or 256
        height = height or 256

        require(
            reserved == 0
            and size > 0
            and offset >= 6 + count * 16
            and offset + size <= len(data),
            f"Invalid ICO image entry: {index}"
        )

        require(
            (width, height) not in dimensions,
            f"Duplicate ICO dimensions: {width}x{height}"
        )

        # Decode each original image independently.
        # Preserve its original pixels without rescaling.
        single = (
            struct.pack("<HHH", 0, 1, 1)
            + entry[:12]
            + struct.pack("<I", 22)
            + data[offset:offset + size]
        )

        image = QImage.fromData(single, "ICO")

        require(
            not image.isNull()
            and image.width() == width
            and image.height() == height,
            f"Unable to decode ICO image: {index}"
        )

        destination = (
            stage / "usr/share/icons/hicolor"
            / f"{width}x{height}"
            / "apps/datamanie-widget.png"
        )

        destination.parent.mkdir(
            parents=True, exist_ok=True
        )

        require(
            not destination.exists(),
            f"Duplicate desktop icon: {destination}"
        )

        require(
            image.save(str(destination), "PNG"),
            "Unable to generate desktop PNG icon"
        )

        set_mode(destination, 0o644)

        dimensions.add((width, height))

        print(
            "Desktop icon:",
            destination.relative_to(stage)
        )

    require(
        dimensions == {
            (16, 16), (24, 24), (32, 32),
            (48, 48), (64, 64),
            (128, 128), (256, 256)
        },
        "Unexpected application icon inventory"
    )


def populate(stage, payload, files):
    # Populate the private package staging tree, not the live system.
    runtime = stage / "usr/lib/datamanie-widget"
    documentation = stage / "usr/share/doc/datamanie-widget"

    for name in RUNTIME_FILES:
        copy_file(ROOT / name, runtime / name)

    copy_file(
        PACKAGING / "launcher.py",
        runtime / "launcher.py"
    )

    copy_file(
        PACKAGING / "datamanie-widget",
        stage / "usr/bin/datamanie-widget",
        0o755
    )

    copy_file(
        PACKAGING / "datamanie-widget.desktop",
        stage / "usr/share/applications/datamanie-widget.desktop"
    )

    # Install a separate unprivileged menu action using the same
    # native launcher and application icon. Package authorization
    # remains the responsibility of the later APT invocation.
    copy_file(
        PACKAGING / "datamanie-widget-uninstall.desktop",
        stage / "usr/share/applications/datamanie-widget-uninstall.desktop"
    )

    for name, source in files.items():
        if name.startswith("vendor/"):
            copy_file(source, runtime / name)

    for name in (
        "LICENSE",
        "README.md",
        "README.cs.md",
        "SECURITY.md",
    ):
        copy_file(ROOT / name, documentation / name)

    for name in (
        "copyright",
        "SYSTEM_REQUIREMENTS.md",
        "THIRD_PARTY_NOTICES_LINUX.md",
    ):
        copy_file(
            PACKAGING / name,
            documentation / name
        )

    for name in (
        "PROVENANCE.json",
        "PAYLOAD.sha256",
    ):
        copy_file(
            payload / name,
            documentation / name
        )

    for name in LICENSE_FILES:
        copy_file(
            payload / "vendor" / name,
            documentation / "licenses" / name
        )

    install_icon(stage)

    print("Application runtime staged")
    print("Upstream notice copies:", len(LICENSE_FILES))


def installed_size(stage):
    total = sum(
        (path.stat().st_size + 1023) // 1024
        for path in tree_files(stage).values()
    )

    directories = 1 + sum(
        path.is_dir()
        for path in stage.rglob("*")
    )

    return total + 4 * directories


def create_control(stage, version):
    template = (
        PACKAGING / "control.in"
    ).read_text(encoding="utf-8")

    require(
        template.count("@VERSION@") == 1
        and template.count("@INSTALLED_SIZE@") == 1,
        "Invalid control template"
    )

    control = template.replace(
        "@VERSION@", version
    ).replace(
        "@INSTALLED_SIZE@",
        str(installed_size(stage))
    )

    write_file(stage / "DEBIAN/control", control)
    # Maintainer scripts must remain executable after reproducible normalization.
    for name in ("postinst", "postrm"):
        copy_file(PACKAGING / name, stage / "DEBIAN" / name, 0o755)


def create_md5sums(stage):
    lines = []

    for name, path in tree_files(stage).items():
        if name.startswith("DEBIAN/"):
            continue

        digest = hashlib.md5(
            path.read_bytes(),
            usedforsecurity=False
        ).hexdigest()

        lines.append(f"{digest}  {name}\n")

    write_file(
        stage / "DEBIAN/md5sums",
        "".join(lines)
    )


def normalize(stage, epoch):
    paths = [stage, *stage.rglob("*")]

    for path in paths:
        mode = path.lstat().st_mode

        if stat.S_ISDIR(mode):
            set_mode(path, 0o755)
        else:
            regular_file(path)

            expected = (
                0o755
                if path in (stage / "usr/bin/datamanie-widget",
                            stage / "DEBIAN/postinst", stage / "DEBIAN/postrm")
                else 0o644
            )

            set_mode(path, expected)

    for path in reversed(paths):
        os.utime(
            path,
            (epoch, epoch),
            follow_symlinks=False
        )


def write_gzip(destination, content):
    destination.parent.mkdir(parents=True, exist_ok=True)

    with destination.open("xb") as stream:
        with gzip.GzipFile(
            filename="",
            mode="wb",
            compresslevel=9,
            fileobj=stream,
            mtime=0
        ) as compressed:
            compressed.write(content)

    set_mode(destination, 0o644)

    require(
        gzip.decompress(destination.read_bytes()) == content,
        f"Compressed documentation verification failed: {destination}"
    )


def install_distribution_documentation(stage, version, epoch):
    from datetime import datetime, timezone
    from email.utils import format_datetime

    docs = stage / "usr/share/doc/datamanie-widget"

    control = PACKAGING / "control.in"
    regular_file(control)

    maintainers = [
        line.split(":", 1)[1].strip()
        for line in control.read_text(
            encoding="utf-8"
        ).splitlines()
        if line.startswith("Maintainer:")
    ]

    require(
        len(maintainers) == 1 and maintainers[0],
        "Invalid maintainer field inventory"
    )

    date = format_datetime(
        datetime.fromtimestamp(epoch, timezone.utc)
    )

    changelog = PACKAGING / "changelog.in"
    regular_file(changelog)

    text = changelog.read_text(encoding="utf-8")

    replacements = {
        "@VERSION@": version,
        "@MAINTAINER@": maintainers[0],
        "@DATE@": date,
    }

    for placeholder, value in replacements.items():
        require(
            text.count(placeholder) == 1,
            f"Invalid changelog placeholder: {placeholder}"
        )
        text = text.replace(placeholder, value, 1)

    write_gzip(
        docs / "changelog.gz",
        text.encode("utf-8")
    )

    historical = ROOT / "CHANGELOG.md"
    regular_file(historical)

    write_gzip(
        docs / "CHANGELOG.md.gz",
        historical.read_bytes()
    )

    manual = PACKAGING / "datamanie-widget.1"
    regular_file(manual)

    write_gzip(
        stage / "usr/share/man/man1/datamanie-widget.1.gz",
        manual.read_bytes()
    )

    for name in (
        "DISTRIBUTION_POLICY.md",
        "PAYLOAD_VERIFICATION.md",
    ):
        copy_file(PACKAGING / name, docs / name)

    print("Distribution documentation staged")


def main():
    parser = argparse.ArgumentParser(
        description=__doc__
    )

    parser.add_argument(
        "--payload", type=Path, required=True
    )

    parser.add_argument(
        "--output-dir", type=Path, required=True
    )

    parser.add_argument(
        "--version", required=True
    )

    parser.add_argument(
        "--source-date-epoch",
        type=int,
        required=True
    )

    args = parser.parse_args()

    require(
        sys.platform == "linux",
        "Linux build environment required"
    )

    require(
        os.geteuid() != 0,
        "Do not build as root"
    )

    require(
        args.source_date_epoch >= 0,
        "Invalid source date epoch"
    )

    require(
        re.fullmatch(
            r"[0-9][0-9A-Za-z.+~-]*",
            args.version
        ) is not None,
        "Unsupported package version"
    )

    subprocess.run(
        [
            "dpkg", "--validate-version",
            args.version
        ],
        check=True
    )

    architecture = subprocess.check_output(
        ["dpkg", "--print-architecture"],
        text=True
    ).strip()

    require(
        architecture == "amd64",
        "Unsupported build architecture"
    )

    payload = args.payload.resolve(strict=True)
    output = args.output_dir.resolve(strict=True)

    require(
        output.is_dir(),
        "Output directory must exist"
    )

    require(
        not output.is_relative_to(ROOT)
        and not output.is_relative_to(payload),
        "Output must be outside source and payload"
    )

    filename = (
        f"datamanie-widget_{args.version}_amd64.deb"
    )

    destination = output / filename

    require(
        not os.path.lexists(destination),
        "Output package already exists"
    )

    files = verify_payload(payload)

    env = dict(os.environ)

    env["SOURCE_DATE_EPOCH"] = str(
        args.source_date_epoch
    )

    env["LC_ALL"] = "C.UTF-8"
    env["TZ"] = "UTC"

    with tempfile.TemporaryDirectory(
        prefix="datamanie-build-",
        dir="/tmp"
    ) as directory:

        work = Path(directory)
        set_mode(work, 0o700)

        stage = work / "stage"
        stage.mkdir()

        set_mode(stage, 0o755)

        populate(stage, payload, files)
        install_distribution_documentation(
            stage, args.version, args.source_date_epoch
        )
        create_control(stage, args.version)
        create_md5sums(stage)
        normalize(stage, args.source_date_epoch)

        package = work / filename

        subprocess.run(
            [
                "dpkg-deb",
                "--root-owner-group",
                "--uniform-compression",
                "--threads-max=1",
                "-Zxz",
                "-z9",
                "--build",
                str(stage),
                str(package)
            ],
            env=env,
            check=True
        )

        require(
            package.is_file()
            and package.stat().st_size > 0,
            "Package build produced no archive"
        )

        require(
            verify_payload(payload) == files,
            "Payload inventory changed during build"
        )

        # Publish on the destination filesystem without overwriting
        # an existing archive or exposing an incomplete final file.
        with tempfile.TemporaryDirectory(
            prefix=".datamanie-publish-",
            dir=output
        ) as publication:

            pending = Path(publication) / filename

            with package.open("rb") as source:
                with pending.open("xb") as target:
                    shutil.copyfileobj(source, target)
                    target.flush()
                    os.fsync(target.fileno())

            require(
                sha256(package) == sha256(pending),
                "Published package copy checksum mismatch"
            )

            os.link(pending, destination)

            require(
                sha256(destination) == sha256(package),
                "Final package checksum mismatch"
            )

    print("Package:", destination)
    print("Bytes:", destination.stat().st_size)
    print("SHA-256:", sha256(destination))

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
