# Third-party notices - native Linux distribution

## Original application

Datamanie Widget is distributed under the MIT license.
Copyright (c) 2026 Tomáš Vafek (serafin88).

The original project LICENSE is included without modification.

Project:
https://github.com/serafin88/datamanie-widget

## Redistributed third-party runtime

The native Linux package includes Playwright 1.66.1 for Python
and its matching playwright-core 1.66.1 JavaScript driver.

Upstream package license declaration: Apache-2.0.

Upstream project:
https://github.com/microsoft/playwright-python
https://github.com/microsoft/playwright

Reference wheel:
playwright-1.66.1-py3-none-manylinux1_x86_64.whl

Reference wheel SHA-256:
e7914239af3b60589b8f6c19ee6fb04a9d65ee094d1be30e7e839f5e71440aa7

The native distribution payload is derived from this wheel.
The bundled Node.js executable is excluded.
The package RECORD is regenerated to describe the retained files.

The retained upstream runtime files are otherwise unchanged.
All eight identified upstream license and attribution files
are preserved, including the JavaScript bundle and WebP notices.

The distribution includes the payload provenance document
and SHA-256 manifest.

The original notices remain in their upstream runtime locations.
Copies are also provided in the package documentation directory.

The Apache-2.0 declaration does not replace the individual
license and attribution terms of embedded third-party components.

## System-provided dependencies

Python, Qt, PySide6, Shiboken6, greenlet, keyring,
SecretStorage, Node.js, Chromium, fonts and other system
dependencies are provided by the operating system.

Their binaries are not bundled in the Datamanie Widget DEB.
Their respective licenses and notices are maintained by
the distributors of those packages.

The application does not impose an additional mechanism
preventing compatible system library replacement.

## Verification scope

The payload was verified against the reference wheel RECORD
and the generated SHA-256 manifest.

These checks establish consistency with the local reference
artifact. They do not independently authenticate upstream
sources or establish exhaustive embedded component attribution,
complete legal compliance or native vulnerability absence.

The final installed package requires separate verification.
Historical Windows distribution evidence is maintained
separately in the project repository.
