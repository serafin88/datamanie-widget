# Source Inventory

## Purpose

The source inventory provides a reproducible navigation index
of the actual project working tree. It reduces implementation
assumptions during development, maintenance and project handover.

It is a development tool, not a production runtime component,
security audit or replacement for source inspection.

## Tools

- generate_source_inventory.py: static inventory generator.
- test_source_inventory.py: permanent unittest regression suite.

The generator uses Python standard-library facilities and Git.
Analyzed application modules are not imported or executed.

## Generation

Run from the repository using the development Python interpreter.

    python -B generate_source_inventory.py --output-dir ../inventory-snapshot

The output directory must be new, outside the source repository,
and its parent directory must already exist.

Existing snapshots must never be overwritten.

## Verification

    python -B generate_source_inventory.py --verify-dir ../inventory-snapshot

A successful verification means that every expected artifact
matches a fresh rendering of the current source inventory.

A failed verification means the inventory must not be treated
as current. Investigate the failure or generate a new snapshot.

Historical snapshots may be retained as development evidence.

## Regression tests

    python -B -m unittest -v test_source_inventory

The dedicated suite contains 31 tests using disposable Git
repositories. Linux execution has been verified. Windows
execution remains to be verified.

## Artifact reference

| Artifact | Purpose |
| --- | --- |
| INDEX.md | Snapshot identity and navigation |
| FILE_INVENTORY.md | File paths, categories, sizes and checksums |
| CODE_MAP.md | Lexical symbols and source locations |
| DEPENDENCY_MAP.md | Import statements |
| LOCALIZATION_MAP.md | Literal translations and references |
| GUI_MAP.md | GUI-related lexical candidates |
| CONFIGURATION_MAP.md | Configuration-related lexical candidates |
| SECURITY_MAP.md | Security-related lexical candidates |
| TEST_MAP.md | Test-named source symbols |
| BUILD_MAP.md | Build and distribution file candidates |
| DOCUMENTATION_MAP.md | Documentation file candidates |
| INVENTORY.json | Machine-readable structural inventory |
| MAPS.json | Machine-readable thematic maps |
| SOURCE_MANIFEST.sha256 | Source file checksums |
| INVENTORY_MANIFEST.sha256 | Export artifact checksums |

## Source identity

Git HEAD alone does not identify an uncommitted working tree.

The inventory identity includes the schema version, branch,
HEAD, inventoried file records and excluded entries.

Tracked and non-ignored untracked files are included.
Ignored files are outside the inventory scope.

The identity is not a complete representation of all Git
index metadata, filesystem metadata or runtime dependencies.

## Mandatory development workflow

1. Consult the current inventory before locating implementation.
2. Verify its identity before relying on source locations.
3. If stale, regenerate it or inspect the current source directly.
4. Read the actual relevant source before modifying implementation.
5. Never infer implementation solely from a function name,
   a lexical match or a historical handover.
6. Regenerate the inventory at significant development milestones
   and before project handover.
7. Preserve historical manifests and accepted evidence.

Regeneration is not required after every individual edit if
the current affected source is inspected directly.

## Mandatory handover information

Every project handover must identify:

- The latest verified inventory directory.
- Its source identity and Git HEAD.
- The inventory manifest SHA-256 checksum.
- The generator and permanent regression test identities.
- Whether the inventory matches the current working tree.
- Known limitations and any excluded entries.
- The current project stage and immediate next action.

Include INDEX.md and the relevant thematic maps with the handover,
or provide accessible copies of the complete inventory.

A local filesystem path alone does not give a new assistant
access to those files.

## Architecture and security interpretation

Keep verified source facts separate from approved architecture,
security requirements, historical decisions and runtime evidence.

The existing project architecture, security requirements and
accepted development decisions remain authoritative.

Keyword-based maps do not establish security invariants.
Import statements do not establish runtime dependency resolution.
Test candidates do not establish executed test coverage.

The inventory does not replace the scheduled independent audit.

## Confidentiality and limitations

General exports omit literal values and arbitrary docstrings.
The localization map intentionally includes translation text.

Identifiers, file paths and structural expressions are not
anonymized. The output is not certified free of sensitive data.

Review artifacts before sharing them outside the development
environment. Do not add user profiles, credentials or account
data to the inventory scope.

Use a trusted repository and trusted output parent directory.
Do not modify the source tree concurrently during generation.

Publication is not atomic against forced process termination.
An incomplete snapshot must fail subsequent verification.

The generator is a development-only tool. It must not be
added to production runtime payloads.

## Maintenance

Update the regression suite when changing inventory behavior.
Preserve existing source integrity and historical evidence.

Do not modify application behavior merely to accommodate
the inventory generator.
