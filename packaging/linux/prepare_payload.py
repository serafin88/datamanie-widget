#!/usr/bin/env python3
"""Reconstruct the approved private Linux Playwright payload.

Only the exact reviewed upstream wheel is accepted. No upstream
code is imported, installed or executed.

The generated payload must match the identities enforced by
build_deb.py. Updating Playwright requires a separate review
of the wheel, exclusions, licenses and expected output hashes.
"""

import argparse
import base64
import csv
import hashlib
import io
import json
import os
import shutil
import stat
import tempfile
import zipfile
from pathlib import Path, PurePosixPath


VERSION = "1.66.1"
WHEEL_NAME = "playwright-1.66.1-py3-none-manylinux1_x86_64.whl"
WHEEL_SHA256 = (
    "e7914239af3b60589b8f6c19ee6fb04a9d65ee094d1be30e7e839f5e71440aa7"
)
RECORD_SHA256 = (
    "986f92da964ac40f659fb2dc93f4081c863776950bce88ccd028b85fd3dec229"
)
PROVENANCE_SHA256 = (
    "d078b1c63cdf471178ca048cb79fed8558e08c864c91478619b7461fb2e24ec1"
)
MANIFEST_SHA256 = (
    "134de4b95f0c774b35fc7809b1265c155d28fc1e8290a58b259d0ccdb4904fe2"
)

DIST_INFO = f"playwright-{VERSION}.dist-info"
RECORD = f"{DIST_INFO}/RECORD"
NODE = "playwright/driver/node"

EXCLUSIONS = {
    RECORD: "Regenerated for modified payload",
    NODE: "Replaced by system Node.js",
}

LICENSE_FILES = (
    f"{DIST_INFO}/licenses/LICENSE",
    "playwright/driver/LICENSE",
    "playwright/driver/package/LICENSE",
    "playwright/driver/package/NOTICE",
    "playwright/driver/package/ThirdPartyNotices.txt",
    "playwright/driver/package/lib/serverRegistry.js.LICENSE",
    "playwright/driver/package/lib/utilsBundle.js.LICENSE",
    "playwright/driver/package/lib/webp_codec.LICENSE",
)

ALLOWED_ROOTS = {"playwright", DIST_INFO}


def require(condition, message):
    """Enforce validation even when Python optimization is enabled."""
    if not condition:
        raise RuntimeError(message)


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def stream_sha256(stream):
    digest = hashlib.sha256()
    for chunk in iter(lambda: stream.read(1024 * 1024), b""):
        digest.update(chunk)
    return digest.hexdigest()


def file_sha256(path):
    with path.open("rb") as stream:
        return stream_sha256(stream)


def validate_archive(archive):
    """Reject unexpected paths, duplicate names and special files."""
    entries = archive.infolist()
    seen = set()
    files = {}
    directories = set()

    require(len(entries) == 280, "Unexpected archive entry count")

    for entry in entries:
        name = entry.filename
        relative = name[:-1] if entry.is_dir() else name
        path = PurePosixPath(relative)
        mode = entry.external_attr >> 16
        kind = stat.S_IFMT(mode)

        require(relative not in seen, f"Duplicate path: {name}")
        seen.add(relative)

        require(
            bool(path.parts)
            and not path.is_absolute()
            and ".." not in path.parts
            and "\\" not in name
            and ":" not in name
            and not any(ord(char) < 32 for char in name)
            and path.as_posix() == relative,
            f"Unsafe archive path: {name}",
        )

        require(
            path.parts[0] in ALLOWED_ROOTS,
            f"Unexpected archive root: {name}",
        )
        require(
            not entry.flag_bits & 1,
            f"Encrypted archive entry: {name}",
        )

        if entry.is_dir():
            require(
                kind in (0, stat.S_IFDIR),
                f"Invalid directory type: {name}",
            )
            directories.add(relative)
        else:
            require(
                kind in (0, stat.S_IFREG),
                f"Unsupported file type: {name}",
            )
            files[relative] = entry

    require(len(files) == 240, "Unexpected wheel file count")
    require(len(directories) == 40, "Unexpected directory count")
    require(set(EXCLUSIONS) <= files.keys(), "Missing exclusions")
    require(set(LICENSE_FILES) <= files.keys(), "Missing licenses")

    for name in seen:
        for parent in PurePosixPath(name).parents:
            require(
                parent.as_posix() not in files,
                f"File/directory collision: {name}",
            )

    retained = {
        name: entry
        for name, entry in files.items()
        if name not in EXCLUSIONS
    }

    require(len(retained) == 238, "Unexpected retained file count")
    require(
        sum(entry.file_size for entry in retained.values()) == 17537930,
        "Unexpected retained byte count",
    )

    return files, retained


def reconstruct(wheel, staging):
    """Generate and verify all payload files in a private staging tree."""
    vendor = staging / "vendor"
    vendor.mkdir()

    # Verify and read the same open wheel rather than reopening
    # an independently resolved pathname after checksum validation.
    with wheel.open("rb") as stream:
        require(
            stat.S_ISREG(os.fstat(stream.fileno()).st_mode),
            "Wheel is not a regular file",
        )
        require(
            stream_sha256(stream) == WHEEL_SHA256,
            "Upstream wheel SHA-256 mismatch",
        )
        stream.seek(0)

        with zipfile.ZipFile(stream) as archive:
            files, retained = validate_archive(archive)

            excluded = []
            for name in sorted(EXCLUSIONS):
                with archive.open(files[name]) as member:
                    checksum = stream_sha256(member)

                excluded.append({
                    "bytes": files[name].file_size,
                    "path": name,
                    "reason": EXCLUSIONS[name],
                    "sha256": checksum,
                })

            # Extract regular files individually. Never use extractall
            # or restore archive-supplied permissions.
            for name, entry in sorted(retained.items()):
                target = vendor / name
                target.parent.mkdir(parents=True, exist_ok=True)

                with archive.open(entry) as member:
                    with target.open("xb") as output:
                        shutil.copyfileobj(member, output)

                require(
                    target.stat().st_size == entry.file_size,
                    f"Extracted size mismatch: {name}",
                )

    # RECORD uses lexical string ordering and LF line endings.
    # Its own entry is appended without a checksum or size.
    buffer = io.StringIO(newline="")
    writer = csv.writer(buffer, lineterminator="\n")

    for name in sorted(retained):
        data = (vendor / name).read_bytes()
        checksum = base64.urlsafe_b64encode(
            hashlib.sha256(data).digest()
        ).decode("ascii").rstrip("=")

        writer.writerow([name, "sha256=" + checksum, len(data)])

    writer.writerow([RECORD, "", ""])
    record_data = buffer.getvalue().encode("utf-8")

    require(
        sha256(record_data) == RECORD_SHA256,
        "Regenerated RECORD SHA-256 mismatch",
    )
    (vendor / RECORD).write_bytes(record_data)

    provenance = {
        "component": "Playwright",
        "distribution": "private vendored runtime",
        "excluded_upstream_files": excluded,
        "modified_upstream_source_files": 0,
        "retained_license_files": list(LICENSE_FILES),
        "retained_upstream_bytes": 17537930,
        "retained_upstream_files": 238,
        "system_chromium_path": "/usr/bin/chromium",
        "system_node_path": "/usr/bin/node",
        "upstream_license_expression": "Apache-2.0",
        "upstream_wheel": WHEEL_NAME,
        "upstream_wheel_sha256": WHEEL_SHA256,
        "version": VERSION,
    }

    provenance_data = (
        json.dumps(provenance, indent=2, sort_keys=True) + "\n"
    ).encode("utf-8")

    require(
        sha256(provenance_data) == PROVENANCE_SHA256,
        "Generated provenance SHA-256 mismatch",
    )
    (staging / "PROVENANCE.json").write_bytes(provenance_data)

    # Unlike RECORD, PAYLOAD.sha256 uses path component ordering.
    paths = sorted(
        (path.relative_to(staging)
         for path in staging.rglob("*")
         if path.is_file()),
        key=lambda path: path.parts,
    )

    require(len(paths) == 240, "Unexpected manifest entry count")

    manifest_data = "".join(
        f"{file_sha256(staging / path)}  {path.as_posix()}\n"
        for path in paths
    ).encode("utf-8")

    require(
        sha256(manifest_data) == MANIFEST_SHA256,
        "Generated payload manifest SHA-256 mismatch",
    )
    (staging / "PAYLOAD.sha256").write_bytes(manifest_data)

    require(
        not (vendor / NODE).exists(),
        "Bundled Node.js must be absent",
    )

    for path in staging.rglob("*"):
        path.chmod(0o755 if path.is_dir() else 0o644)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--wheel", required=True, type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    args = parser.parse_args()

    try:
        require(os.getuid() != 0, "Do not run as root")
        require(args.wheel.name == WHEEL_NAME, "Unexpected wheel name")
        require(
            args.wheel.is_file() and not args.wheel.is_symlink(),
            "Wheel must be a regular non-symlink file",
        )

        output = args.output_dir.absolute()

        require(output.parent.is_dir(), "Output parent must exist")
        require(
            not os.path.lexists(output),
            "Output directory already exists",
        )

        # A private temporary tree contains incomplete reconstruction.
        # Reserve the final destination exclusively before copying.
        # An existing output directory is never overwritten.
        with tempfile.TemporaryDirectory(
            prefix=".payload-",
            dir=output.parent,
        ) as temporary:
            staging = Path(temporary)
            reconstruct(args.wheel, staging)

            output.mkdir(mode=0o700, exist_ok=False)

            try:
                shutil.copytree(
                    staging, output, dirs_exist_ok=True
                )
                output.chmod(0o755)

                require(
                    file_sha256(output / "PAYLOAD.sha256")
                    == MANIFEST_SHA256,
                    "Published manifest mismatch",
                )

                for line in (
                    output / "PAYLOAD.sha256"
                ).read_text(encoding="utf-8").splitlines():
                    checksum, name = line.split("  ", 1)
                    require(
                        file_sha256(output / name) == checksum,
                        f"Published file mismatch: {name}",
                    )

            except BaseException:
                # Remove only the directory created by this invocation.
                shutil.rmtree(output)
                raise

        print("Upstream wheel: VERIFIED")
        print("Retained upstream files: 238")
        print("Retained license files: 8")
        print("Regenerated RECORD: VERIFIED")
        print("Generated provenance: VERIFIED")
        print("Generated manifest: VERIFIED")
        print("Payload files: 241")
        print("Manifest entries: 240/240 VERIFIED")
        print(f"Output: {output}")
        return 0

    except (OSError, RuntimeError, zipfile.BadZipFile) as exc:
        parser.exit(1, f"Payload reconstruction failed: {exc}\n")


if __name__ == "__main__":
    raise SystemExit(main())
