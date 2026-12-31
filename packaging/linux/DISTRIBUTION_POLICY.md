# Native Linux distribution policy

## Scope

Datamanie Widget uses system Python, Qt, Node.js, Chromium
and desktop integration utilities. Its private Playwright
payload is retained with the original upstream file contents.

## Archive permissions

The native package uses the following normalized permissions:

- Directories: 0755.
- Native application launcher and DEBIAN/postinst and DEBIAN/postrm: 0755.
- Other regular files: 0644.
- Archive ownership: root:root.

The build must verify the actual staging permissions.
A successful chmod call alone is insufficient.

The staging tree is created on a filesystem supporting
POSIX permissions. The completed package may be published
to a different filesystem after checksum verification.

## Upstream helper scripts

The following retained upstream files intentionally use 0644:

- `playwright/driver/package/bin/reinstall_chrome_beta_linux.sh`
- `playwright/driver/package/bin/reinstall_chrome_beta_mac.sh`
- `playwright/driver/package/bin/reinstall_chrome_stable_linux.sh`
- `playwright/driver/package/bin/reinstall_chrome_stable_mac.sh`
- `playwright/driver/package/bin/reinstall_msedge_beta_linux.sh`
- `playwright/driver/package/bin/reinstall_msedge_beta_mac.sh`
- `playwright/driver/package/bin/reinstall_msedge_dev_linux.sh`
- `playwright/driver/package/bin/reinstall_msedge_dev_mac.sh`
- `playwright/driver/package/bin/reinstall_msedge_stable_linux.sh`
- `playwright/driver/package/bin/reinstall_msedge_stable_mac.sh`
- `playwright/driver/package/cli.js`
- `playwright/driver/package/lib/xdg-open`

### Browser installation scripts

The ten reinstall shell scripts belong to upstream browser
installation functionality. Browser installation through
Playwright is outside the supported application workflow.

Datamanie Widget requires system Chromium and does not
provide automatic browser installation or a bundled browser.

The original helper contents remain present to preserve
the verified private payload.

### JavaScript driver

The Python driver resolves the Node.js executable and
the JavaScript entry point separately.

The native launcher selects /usr/bin/node through
PLAYWRIGHT_NODEJS_PATH.

The transport starts Node.js with cli.js and run-driver
as arguments. Direct execution of cli.js is not required.

### Desktop opening utility

The upstream open implementation checks executable access
to its local xdg-open candidate and supports selecting the
system xdg-open command instead.

The native package depends on xdg-utils.

The application itself also invokes the system xdg-open
command for desktop integration.

### Security limitations

Non-executable file permissions are not a security sandbox.
Readable scripts can still be passed to an interpreter.

The permissions policy must not be interpreted as preventing
all possible execution of retained upstream helper code.

The Chromium sandbox remains mandatory.

## Lintian assessment

The script-not-executable findings for the twelve listed
upstream files are intentional packaging-policy deviations.

The original upstream contents are retained, and executable
permissions are not granted solely to silence diagnostics.

These findings remain visible in Lintian output.
No Lintian overrides are introduced for them.

This assessment is based on the verified Playwright 1.66.1
payload and must be reconsidered when the payload changes.

The installed application and desktop integration still
require practical runtime acceptance testing.

## Reproducibility

Two independent builds of the same candidate on the same
verified environment produced byte-identical DEB archives.

This does not establish reproducibility across different
toolchain versions or operating system environments.
