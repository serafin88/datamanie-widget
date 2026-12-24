# Release audit
| ID | Status | Evidence / remaining work |
|---|---|---|
| DEP-03 | PASS (reference Python environment) | pip-audit 2.10.1: no known vulnerabilities; not native binaries |
| DEP-04 | OPEN / publication blocker | Automated notice collection added; renderer provenance verified (8/8 PE sections); LGPL source availability and correspondence remain open; Microsoft runtime excluded, Windows verification pending |
| SEC | Partial | Origin and sanitization regression tests; prior Windows session-reset test; final runtime regression pending |
| PRIV | Partial | Source scan reviewed: six findings are scanner syntax, keyring entry name and synthetic test inputs. Final tracked-file and binary review pending |
| ARCH/CODE | Partial | TEST9 runtime retained except version; no comprehensive independent code audit |
| FUNC/UI | Prior build PASS | User confirmed TEST9 refresh and diagnostics; final build pending |
| DIST | OPEN | Windows build, installer and checksum pending |
| DOC | Partial | Bilingual quick guides and screenshots added; final release links pending |
| TEST | Partial | Dependency-free checks; final Windows regression pending |
Native Mesa/LLVM are old; assess exposure and replacement/removal before release. Version strings do not establish patch status.
