# Security Policy

## Supported versions

Security maintenance focuses on the latest stable public release
of Datamanie Widget.

| Version | Security maintenance |
| --- | --- |
| Latest stable public release | Supported |
| Older public releases | Not separately maintained |
| Development and unreleased versions | Not supported for production use |

See the [official releases](https://github.com/serafin88/datamanie-widget/releases)
for the current public version.

Support does not imply that a release is free of known or unknown
vulnerabilities. Users should consult the published security advisories
and release notes before installing or updating.

Security reports and fixes are handled according to severity,
technical feasibility and maintainer availability. No guaranteed
response time, remediation deadline or support period is provided.

## Reporting a vulnerability

Please report suspected security vulnerabilities privately through
[GitHub Private Vulnerability Reporting](https://github.com/serafin88/datamanie-widget/security/advisories/new).

Do not disclose suspected vulnerabilities in public GitHub issues
or discussions before coordinated disclosure.

Where possible, include:

- Affected application version and operating system.
- A description of the vulnerability and its potential impact.
- Reproduction steps using synthetic or redacted data.
- Relevant sanitized diagnostic information.

Do not include real account credentials, cookies, authentication
tokens, personal account identifiers or other private information.

The maintainer will review reports and coordinate disclosure
and remediation where appropriate.

Published security advisories are available on the
[GitHub Security Advisories page](https://github.com/serafin88/datamanie-widget/security/advisories).

## Account data and privacy

Credentials are stored through the OS keyring, not in settings.json.

The browser profile and cache may contain private account or
session data. Do not share them.

Do not publish credentials, cookies, HAR files, settings,
cache or logs.

Diagnostic error output is sanitized, but old logs are not
automatically sanitized. Review diagnostic material before sharing it.

Logout removes local credentials and session data; it does not
revoke all server sessions.

Failed session cleanup blocks loading until recovered.

## Security requirements for development

Never bypass login origin checks or add plaintext credential storage.

Before publication, inspect tracked Git files as well as .gitignore.

Security-sensitive changes must preserve the documented security
invariants and undergo appropriate regression verification.

## Release integrity

Download installers only from official project releases.

Verify the published SHA-256 checksum. A checksum verifies file
integrity against the published value; it does not authenticate
the publisher.

Consult the release documentation for digital-signature status,
known limitations and outstanding security considerations.

Do not disable operating-system security protections as an
installation workaround.
