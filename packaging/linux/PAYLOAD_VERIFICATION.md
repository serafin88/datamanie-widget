# Installed private payload verification

The original PAYLOAD.sha256 manifest describes the verified
payload before native package assembly.

The native package separates runtime files from documentation:

- vendor/ is installed under /usr/lib/datamanie-widget/.
- PROVENANCE.json and PAYLOAD.sha256 are installed under
  /usr/share/doc/datamanie-widget/.

Running sha256sum --check PAYLOAD.sha256 directly from the
documentation directory is therefore not sufficient.

The original manifest is retained without rewriting its paths.

Run the following read-only code with system Python 3.

    import hashlib
    import re
    from pathlib import Path, PurePosixPath

    docs = Path("/usr/share/doc/datamanie-widget")
    runtime = Path("/usr/lib/datamanie-widget")
    manifest = docs / "PAYLOAD.sha256"

    seen = set()

    for line in manifest.read_text(encoding="utf-8").splitlines():
        match = re.fullmatch(r"([0-9a-f]{64}) [ *](.+)", line)
        if match is None:
            raise RuntimeError("Invalid manifest entry")

        expected, name = match.groups()
        relative = PurePosixPath(name)

        if (
            relative.is_absolute()
            or ".." in relative.parts
            or relative.as_posix() != name
            or name in seen
        ):
            raise RuntimeError("Invalid manifest path")

        if name == "PROVENANCE.json":
            path = docs / name
        elif name.startswith("vendor/"):
            path = runtime / name
        else:
            raise RuntimeError("Unexpected manifest path")

        if not path.is_file():
            raise RuntimeError(f"Missing file: {name}")

        actual = hashlib.sha256(path.read_bytes()).hexdigest()

        if actual != expected:
            raise RuntimeError(f"Checksum mismatch: {name}")

        seen.add(name)

    if len(seen) != 240:
        raise RuntimeError("Unexpected manifest entry count")

    print("Installed payload checksums: PASS (240/240)")


This procedure checks the listed file contents. It does not
authenticate the manifest, check every installed package file,
verify ownership or permissions, or detect additional files.

For authenticity, compare the manifest and package checksums
with independently trusted distribution evidence.

The expected manifest SHA-256 for the current private payload is:

134de4b95f0c774b35fc7809b1265c155d28fc1e8290a58b259d0ccdb4904fe2
