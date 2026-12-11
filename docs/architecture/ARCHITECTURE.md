# HomeOps Architecture

## 1. Purpose

HomeOps is a safe, extensible command-line tool for checking, backing up, and maintaining self-hosted infrastructure.

It is intended for general public use and must not contain assumptions about a specific user's hosts, networks, sites, storage layout, or services.

HomeOps is designed around:

* multi-site self-hosted infrastructure;
* SSH-accessible Linux hosts;
* modular technology providers;
* read-only health checks;
* backup orchestration;
* restore verification;
* explicit safety controls for state-changing operations;
* interactive secret handling;
* human-readable and machine-readable output.

HomeOps is not intended to replace:

* Ansible or other configuration-management systems;
* Prometheus or long-running monitoring systems;
* dedicated secrets managers;
* native backup formats or backup engines;
* hypervisor management platforms;
* container orchestration systems.

---

## 2. Core Design Principles

### 2.1 Generic by design

No host names, network ranges, service names, site names, mount paths, credentials, or other environment-specific details may be hardcoded into HomeOps.

All infrastructure-specific information must come from inventory and configuration.

Example environments used in documentation must be fictional or clearly identified as examples.

### 2.2 Read-only checks

Commands under the following namespaces must never mutate local or remote state:

```text
homeops check
homeops status
homeops list
homeops report
```

A check may:

* connect to systems;
* query APIs;
* execute read-only remote commands;
* inspect files;
* inspect system status;
* inspect backup metadata;
* test connectivity;
* perform non-destructive temporary validation where explicitly documented.

A check must not:

* restart services;
* change configuration;
* delete data;
* create persistent state;
* prune resources;
* modify permissions;
* trigger upgrades;
* alter firewall or routing configuration.

---

## 3. CLI Model

Initial command model:

```text
homeops
├── list
├── check
│   ├── all
│   ├── network
│   ├── wireguard
│   ├── proxmox
│   ├── docker
│   ├── homeassistant
│   ├── storage
│   └── backup
├── backup
│   ├── config
│   ├── docker
│   ├── proxmox
│   └── homeassistant
├── restore-check
└── report
```

Examples:

```bash
homeops check all
homeops check docker
homeops check wireguard --site home
homeops check proxmox --host pve1

homeops backup config
homeops restore-check

homeops report
homeops report --json
```

The CLI hierarchy should remain predictable:

```text
homeops <action> <target> [scope] [options]
```

---

## 4. Inventory

Infrastructure is described through an inventory file.

TOML is preferred for the initial implementation because Python provides `tomllib` in the standard library.

Example:

```toml
[sites.home]
description = "Primary site"

[sites.remote]
description = "Remote site"

[hosts.router]
site = "home"
address = "router.example.internal"
ssh_user = "root"
roles = ["openwrt", "wireguard"]

[hosts.pve1]
site = "home"
address = "pve1.example.internal"
ssh_user = "ops"
roles = ["proxmox"]

[hosts.docker1]
site = "home"
address = "docker1.example.internal"
ssh_user = "ops"
roles = ["docker"]

[hosts.ha1]
site = "home"
address = "ha1.example.internal"
ssh_user = "ops"
roles = ["homeassistant"]
```

Inventory may contain:

* host addresses;
* SSH usernames;
* site definitions;
* technology roles;
* expected service state;
* thresholds;
* backup paths;
* service endpoints;
* non-secret provider configuration.

Inventory must never contain:

* passwords;
* access tokens;
* private keys;
* API secrets;
* session cookies;
* backup repository passwords.

---

## 5. Credentials

HomeOps must not implement its own persistent secret store.

Preferred authentication order for SSH:

1. existing OpenSSH configuration;
2. SSH agent;
3. configured SSH key;
4. interactive password entry.

Passwords and equivalent secrets must:

* be requested interactively;
* use hidden terminal input;
* never be accepted through CLI arguments;
* never be written to shell history;
* never be written to configuration;
* never be printed;
* never be written to logs;
* never appear in JSON output;
* remain in memory only as long as necessary.

Python `getpass.getpass()` should be used for interactive password input.

Where possible, HomeOps should use the system OpenSSH client rather than reimplement SSH.

This allows HomeOps to reuse:

* `~/.ssh/config`;
* `known_hosts`;
* SSH agents;
* ProxyJump;
* hardware-backed keys;
* existing OpenSSH security behavior.

---

## 6. Operation Safety Model

Every operation must have an explicit risk classification.

Initial classifications:

```text
READ_ONLY
SAFE_WRITE
DESTRUCTIVE
HIGH_RISK
```

Examples:

| Operation                      | Risk        |
| ------------------------------ | ----------- |
| Check Docker status            | READ_ONLY   |
| Query WireGuard peers          | READ_ONLY   |
| Check Proxmox storage          | READ_ONLY   |
| Inspect backup age             | READ_ONLY   |
| Create a new backup            | SAFE_WRITE  |
| Restart a service              | SAFE_WRITE  |
| Remove unused container images | DESTRUCTIVE |
| Prune backup snapshots         | DESTRUCTIVE |
| Delete VM/container            | HIGH_RISK   |
| Restore over existing files    | HIGH_RISK   |

Risk enforcement belongs in the HomeOps core.

Providers must not be able to bypass mandatory confirmation rules.

Conceptual interface:

```python
@operation(risk=Risk.DESTRUCTIVE)
def prune(...):
    ...
```

The CLI framework must perform required approval before invoking the implementation.

---

## 7. Confirmation Rules

Potentially destructive or state-changing actions must require explicit interactive approval.

Simple destructive operations may use:

```text
Continue? [y/N]
```

Higher-risk operations should require typed confirmation.

Example:

```text
WARNING: This operation will remove 17 backup snapshots.

Repository:
  restic repository

Snapshots to remove:
  17

Type 'delete snapshots' to continue:
```

Restore operations that overwrite existing data should require the user to type the actual destination path or another operation-specific confirmation phrase.

HomeOps must not initially provide destructive bypass flags such as:

```text
--yes
--force
--assume-yes
```

Unattended destructive operation support, if ever introduced, requires a separate architecture decision and threat analysis.

---

## 8. Dry Run

All operations capable of mutating or deleting state should support dry-run when technically possible.

Examples:

```bash
homeops backup prune --dry-run
homeops docker cleanup --dry-run
homeops restore ... --dry-run
```

Dry-run output should describe:

* targets;
* resources affected;
* expected changes;
* estimated reclaimed storage when available;
* commands or provider actions that would execute.

Dry-run must make no persistent changes.

---

## 9. Provider Architecture

Technology-specific behavior belongs in providers.

Initial provider candidates:

```text
generic_linux
network
wireguard
proxmox
docker
homeassistant
openwrt
restic
```

Possible future providers:

```text
podman
truenas
synology
opnsense
pfsense
proxmox_backup_server
borg
kopia
zfs
ceph
```

A provider should expose capabilities rather than forcing every provider into identical behavior.

Conceptually:

```python
class DockerProvider:
    def check(self, context):
        ...

    def backup(self, context):
        ...

    def cleanup(self, context):
        ...
```

Provider capability discovery should eventually allow HomeOps to determine which commands are available for a given host.

---

## 10. Internal Structure

Proposed repository structure:

```text
homeops/
├── pyproject.toml
├── README.md
├── LICENSE
├── ARCHITECTURE.md
├── ENGINEERING_PRINCIPLES.md
├── src/
│   └── homeops/
│       ├── __init__.py
│       ├── cli.py
│       ├── inventory.py
│       ├── credentials.py
│       ├── confirmation.py
│       ├── operations.py
│       ├── ssh.py
│       ├── results.py
│       ├── providers/
│       │   ├── generic_linux.py
│       │   ├── network.py
│       │   ├── wireguard.py
│       │   ├── proxmox.py
│       │   ├── docker.py
│       │   ├── homeassistant.py
│       │   ├── openwrt.py
│       │   └── restic.py
│       └── output/
│           ├── human.py
│           └── json.py
├── examples/
│   ├── simple-home.toml
│   ├── multi-site.toml
│   └── proxmox-docker.toml
└── tests/
```

---

## 11. Result Model

Checks should return structured results rather than printing directly from provider code.

Conceptual result:

```python
CheckResult(
    status="warning",
    provider="docker",
    host="docker1",
    check="filesystem_usage",
    message="Filesystem usage is 86%",
    details={
        "usage_percent": 86,
        "threshold": 85,
    },
)
```

Supported statuses:

```text
OK
WARNING
FAILURE
ERROR
SKIPPED
```

Output renderers convert these results into:

* human-readable terminal output;
* JSON.

This separation is required so providers remain independent of presentation.

---

## 12. Exit Codes

Initial exit-code contract:

```text
0 = all checks successful
1 = one or more warnings
2 = one or more failures
3 = HomeOps execution/configuration error
```

Exit codes should be stable and documented because users may integrate HomeOps with:

* cron;
* systemd;
* CI;
* notification scripts;
* external monitoring.

---

## 13. Network Checks

Generic network checks may include:

* host reachability;
* gateway reachability;
* DNS server reachability;
* DNS resolution;
* internet connectivity;
* cross-site connectivity;
* expected routes;
* selected TCP ports;
* HTTP/HTTPS endpoints;
* network-mounted storage reachability.

HomeOps should distinguish between:

```text
host reachable
```

and:

```text
expected service reachable
```

A ping response alone must not imply that a service is healthy.

---

## 14. WireGuard Checks

WireGuard checks may include:

* interface existence;
* expected peers;
* latest handshake;
* endpoint information;
* RX/TX counters;
* route existence;
* cross-site reachability;
* selected remote service reachability.

Handshake age alone must not determine health because idle peers may legitimately have old handshakes.

Provider logic should combine configuration state and actual connectivity.

---

## 15. Proxmox Checks

Possible read-only Proxmox checks:

* node availability;
* CPU load;
* memory usage;
* filesystem usage;
* configured storage status;
* guest state;
* expected guest state;
* backup freshness;
* failed backup jobs;
* stale snapshots;
* ZFS status;
* SMART status where available;
* trim configuration where relevant.

HomeOps should allow inventory to describe intentionally stopped guests to avoid false alarms.

---

## 16. Docker Checks

Possible Docker checks:

* Docker daemon availability;
* expected containers;
* stopped containers;
* restart loops;
* healthcheck state;
* restart count;
* Docker filesystem usage;
* image usage;
* volume usage;
* bind-mount availability;
* selected service endpoints.

Checks must never invoke cleanup automatically.

Cleanup must be a separate explicit operation.

---

## 17. Home Assistant Checks

Home Assistant checks depend on installation type.

Supported installation modes may eventually include:

* Home Assistant OS;
* Home Assistant Supervised;
* Home Assistant Container.

Possible checks:

* API/web availability;
* core health;
* configuration access;
* database health;
* database size;
* backup freshness.

Backup behavior must be installation-aware.

---

## 18. Backup Architecture

HomeOps is an orchestration layer, not a new backup format.

Where possible, it should use native tools:

```text
Proxmox     -> vzdump / native backup jobs
Restic      -> restic
Home Assistant -> native backup mechanism
Docker      -> persistent data + application-aware database dump where required
```

HomeOps responsibilities include:

* initiating supported backups;
* verifying command success;
* validating created artifacts;
* checking backup age;
* reporting failures;
* performing restore checks;
* coordinating configuration snapshots.

HomeOps must not assume that copying container filesystems is a valid Docker backup strategy.

---

## 19. Restore Verification

Restore verification is a first-class feature.

A basic restore-check flow may:

1. inspect backup repository;
2. select a known or configured test file;
3. restore into a temporary directory;
4. compare checksum or expected contents;
5. report result;
6. remove temporary files.

This provides stronger assurance than merely checking that a backup command completed successfully.

Restore verification should normally be non-destructive.

Restoring production data is a separate high-risk operation.

---

## 20. Logging

Logging must be structured so secrets cannot leak.

The following must be redacted:

* passwords;
* authorization headers;
* tokens;
* cookies;
* credentials embedded in URLs;
* sensitive subprocess arguments.

Debug logging does not override secret-redaction rules.

Providers should use central logging rather than direct printing.

---

## 21. Dependency Policy

Prefer the Python standard library where practical.

Initial preferred components:

```text
argparse
subprocess
json
tomllib
urllib
getpass
logging
dataclasses
enum
pathlib
```

External dependencies require justification.

Reasons to avoid unnecessary dependencies:

* smaller attack surface;
* easier packaging;
* easier auditing;
* easier licensing;
* fewer supply-chain risks.

---

## 22. Licensing

Preferred license:

```text
Apache License 2.0
```

Rationale:

* permissive;
* allows commercial use;
* allows modification and redistribution;
* explicit patent grant;
* suitable for an extensible infrastructure project.

Dependencies must use licenses compatible with Apache-2.0 distribution.

---

## 23. Initial Implementation Scope

The first meaningful release should focus on reliable read-only inspection.

Initial commands:

```text
homeops list
homeops check network
homeops check wireguard
homeops check proxmox
homeops check docker
homeops check all
homeops check backup
homeops report
homeops report --json
```

Backup execution, cleanup, maintenance, and restore functionality should follow only after the read-only foundation is stable.
