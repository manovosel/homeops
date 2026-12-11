# HomeOps Engineering Principles

## 1. Safety before convenience

HomeOps manages infrastructure where mistakes may cause:

- service outages;
- loss of backups;
- configuration loss;
- data loss;
- network isolation.

A convenient command is never more important than making potentially harmful behavior explicit.

---

## 2. Read-only means read-only

Commands described as checks must not repair, restart, clean, modify, or optimize systems.

If HomeOps detects a problem, it reports the problem.

Repair is always a separate explicit operation.

Bad:

```text
check detects stopped container
-> automatically restart container
```

Good:

```text
check detects stopped container
-> report failure
-> user may later run an explicit restart command
```

---

## 3. No hidden state changes

Every state-changing action must be discoverable from the command the user intentionally executed.

Do not hide mutation behind:

- health checks;
- startup hooks;
- inventory loading;
- provider discovery;
- reporting;
- automatic "self-healing".

---

## 4. Explicit approval

Potentially destructive operations require interactive approval.

High-risk operations require typed confirmation.

The user must understand:

- what will change;
- where it will change;
- what resources are affected;
- whether the action is reversible.

Silence, EOF, timeout, or malformed input means rejection.

---

## 5. No secret persistence

HomeOps does not store passwords.

Do not place secrets in:

- CLI arguments;
- TOML inventory;
- environment variables;
- logs;
- JSON output;
- temporary files;
- exception messages.

Prefer external authentication systems already designed for the task.

For SSH, prefer OpenSSH configuration and SSH agent support.

---

## 6. Secret input must be interactive

When a password is necessary, request it in the terminal using hidden input.

Never echo a secret.

Never print it in debug logs.

Never copy it into a subprocess argument if a safer stdin/pipe mechanism exists.

---

## 7. Use native tools instead of recreating them

HomeOps orchestrates established tools.

Examples:

```text
SSH         -> OpenSSH
Docker      -> Docker CLI/API
Proxmox     -> Proxmox native tools/API
Restic      -> Restic
WireGuard   -> wg
Home Assistant -> supported native backup/API mechanisms
```

Do not create proprietary backup formats or replacement protocols without a compelling reason.

---

## 8. Providers do technology-specific work

Core HomeOps code owns:

- CLI behavior;
- inventory;
- credential handling;
- confirmation;
- risk enforcement;
- logging;
- result model;
- output rendering.

Providers own:

- technology-specific discovery;
- command generation;
- parsing;
- technology-specific health interpretation.

Providers must not independently implement safety rules that belong in core.

---

## 9. Structured data first

Provider code should return structured results.

Provider code should not directly format terminal output.

This enables:

- CLI output;
- JSON;
- tests;
- future integrations;
- consistent severity handling.

---

## 10. Fail safely

When uncertain, HomeOps should prefer not to modify anything.

Examples:

- unknown resource state -> abort mutation;
- confirmation cannot be obtained -> abort;
- inventory ambiguous -> error;
- provider output cannot be parsed -> report error;
- destination for restore unclear -> abort.

Do not guess when guessing can cause a state change.

---

## 11. Partial failure should remain observable

Independent checks should continue where safe.

If checking one Docker host fails, HomeOps should still inspect unrelated hosts where possible.

The final result must make partial failure obvious.

---

## 12. Dry-run is part of the design

Mutating providers should separate:

```text
plan
```

from:

```text
execute
```

where possible.

This enables:

- review;
- dry-run;
- confirmation;
- better testing.

---

## 13. Avoid shell injection

Remote and local command construction must treat user/inventory values as untrusted input.

Prefer argument arrays.

Avoid:

```python
subprocess.run(f"ssh {host} {command}", shell=True)
```

Prefer controlled argument passing.

Where remote shells are unavoidable, inputs must be validated and correctly escaped.

---

## 14. Minimal dependencies

Every dependency increases:

- supply-chain risk;
- installation complexity;
- compatibility burden;
- licensing work.

Use the Python standard library unless an external dependency provides substantial value.

---

## 15. Good error messages are part of the API

Errors should explain:

- what failed;
- where it failed;
- which provider was involved;
- whether anything changed;
- what the user can inspect next.

Avoid raw tracebacks in normal CLI operation.

Debug mode may provide tracebacks but must still redact secrets.

---

## 16. Tests must cover safety behavior

Safety requirements require automated tests.

At minimum test:

- checks never execute mutation;
- destructive operations cannot bypass confirmation;
- rejected confirmation prevents execution;
- password input is not echoed;
- secrets are absent from output;
- secrets are absent from logs;
- dry-run does not execute changes;
- dangerous operations fail closed in non-interactive contexts.

---

## 17. Generic product, real-world validation

HomeOps should be generic.

Real infrastructure may be used to validate design decisions, but implementation must not become coupled to a single deployment.

If a feature only works because of one user's naming scheme or topology, the abstraction is wrong.

---

## 18. Backward compatibility matters after release

Before the first stable release, architecture may evolve freely.

After stable public release, treat these as public interfaces:

- CLI command names;
- exit codes;
- inventory schema;
- JSON output fields;
- provider behavior documented as stable.

Breaking changes require deliberate versioning.

---

## 19. Security reports

The project should eventually include a `SECURITY.md` explaining how vulnerabilities should be reported.

Security-sensitive bugs include:

- credential leaks;
- confirmation bypass;
- command injection;
- unsafe restore behavior;
- accidental destructive behavior.

---

## 20. Licensing

Project code should use Apache License 2.0 unless explicitly changed by project decision.

New dependencies must be checked for compatible licensing before addition.

---

## 21. Scope discipline

Do not turn HomeOps into:

- a monitoring server;
- an Ansible replacement;
- a secrets manager;
- a backup engine;
- a CMDB;
- a dashboard platform;
- a general orchestration framework.

Add functionality only when it directly improves safe inspection, backup, restore verification, or explicit maintenance of self-hosted infrastructure.