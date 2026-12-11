# Security Policy

## Reporting a Vulnerability

Please do not publicly disclose suspected security vulnerabilities through the issue tracker, discussions, pull requests, or other public project channels.

Report vulnerabilities privately through GitHub's private vulnerability reporting: open the repository's Security tab and use "Report a vulnerability".

When reporting a vulnerability, include where possible:

- affected HomeOps version or commit;
- affected command or provider;
- operating system;
- steps required to reproduce the issue;
- expected behavior;
- observed behavior;
- potential impact;
- relevant logs with all credentials and private infrastructure details removed.

Do not include:

- passwords;
- API tokens;
- SSH private keys;
- session cookies;
- real backup credentials;
- private infrastructure information that is unnecessary to reproduce the problem.

## Security Scope

Security-sensitive issues include, but are not limited to:

- command injection;
- shell injection;
- credential leakage;
- secrets appearing in logs;
- secrets appearing in JSON output;
- secrets appearing in error messages;
- passwords being persisted unexpectedly;
- confirmation bypass;
- destructive operations executing without approval;
- checks modifying infrastructure;
- dry-run executing real changes;
- unsafe temporary-file handling;
- privilege escalation;
- unintended remote command execution;
- restore operations targeting the wrong destination;
- backup pruning affecting unintended snapshots;
- insecure handling of SSH host verification;
- unsafe parsing of inventory data.

## Security Design Principles

HomeOps follows several mandatory security rules.

### Read-only checks

Commands described as checks must not modify infrastructure.

Examples include:

```text
homeops check
homeops status
homeops list
homeops report
```

Repair, cleanup, restart, restore, or configuration changes must be separate explicit actions.

### Interactive credentials

Passwords must be requested interactively using hidden terminal input.

Passwords and equivalent secrets must not be accepted through normal CLI arguments.

HomeOps must not persist secrets in inventory or configuration.

### Secret handling

Secrets must never be written to:

- logs;
- terminal output;
- JSON output;
- configuration files;
- shell history;
- exception messages;
- temporary files unless a reviewed integration absolutely requires it.

Debug mode does not disable secret redaction.

### Explicit confirmation

Potentially destructive actions require interactive confirmation.

High-risk operations require stronger typed confirmation.

Failure to obtain valid confirmation must stop the operation.

EOF, invalid input, non-interactive execution, or timeout must never be treated as approval.

### Fail closed

Where ambiguity could result in state changes or data loss, HomeOps should refuse to continue.

Examples include:

- unclear restore destination;
- unexpected provider output;
- inventory ambiguity;
- inability to confirm affected resources;
- unsupported authentication behavior.

### Dry-run

Operations that support dry-run must guarantee that dry-run performs no persistent modifications.

Dry-run functionality should be covered by automated tests.

## Supported Versions

HomeOps is currently in pre-release development.

Until the first stable release, only the current development version should be considered supported.

| Version | Supported |
|---|---|
| Current development branch | Yes |
| Older development snapshots | No |

A formal supported-version policy should be introduced with the first stable release.

## Dependency Security

External dependencies should be minimized.

Dependencies should be:

- actively maintained;
- justified by functionality;
- compatible with the project license;
- reviewed for obvious security concerns.

Native platform tools should be preferred where appropriate rather than replacing mature security-sensitive functionality.

Examples include OpenSSH for SSH communication and Restic for supported backup repositories.

## Security Testing

The automated test suite should include explicit tests covering:

- destructive-action confirmation;
- failed/rejected confirmation;
- non-interactive destructive execution;
- dry-run behavior;
- secret redaction;
- password handling;
- command construction;
- inventory validation;
- provider failure behavior;
- separation of read-only checks from state-changing actions.

Security regressions should be treated as release-blocking defects.