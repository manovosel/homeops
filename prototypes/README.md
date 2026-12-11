# HomeOps collector prototypes

These three scripts are the **reference prototypes** the HomeOps providers were derived from:

| Script                  | Origin of              |
| ----------------------- | ---------------------- |
| `collect-pve.sh`        | Proxmox provider (#13) |
| `collect-docker.sh`     | Docker provider (#12)  |
| `collect-wireguard.sh`  | WireGuard provider (#11) |

They are **not** the providers and they are **not shipped**: nothing under `src/homeops` imports or
executes them, and they live outside the packaged `homeops*` packages.

## Properties

- **Read-only.** Every command only queries state (`pveversion`, `qm`/`pct config`, `ip`, `pvesm`,
  `docker ps`/`volume ls`/`network ls`, `wg show`, `cat /etc/pve/jobs.cfg`). Nothing is created,
  changed, restarted or deleted.
- **No secrets.** Proxmox config lines are whitelisted by key, `docker inspect` and environment
  output are never used, and WireGuard peer keys are truncated to their first 8 characters.
- **Output is stdout.** The scripts write no files themselves.

## Running

Run a collector on the host you want to inventory and redirect stdout into one file per run,
named `<collector>-<hostname>-<YYYY-MM-DD>.txt`:

```bash
./collect-pve.sh       > "pve-$(hostname)-$(date +%F).txt"
./collect-docker.sh    > "docker-$(hostname)-$(date +%F).txt"
./collect-wireguard.sh > "wireguard-$(hostname)-$(date +%F).txt"
```

`collect-wireguard.sh` is POSIX sh and must also work under OpenWrt/busybox.

## Checking output for secrets

`check-secrets.sh <files...>` scans the given files for secret-shaped content. It prints only
`file:line: pattern-name` - never the matching text - and exits 1 if anything matched:

```bash
./check-secrets.sh *.txt
```

Patterns:

- a PEM private key header;
- a 44-character base64 value ending in `=` (WireGuard-style key);
- a case-insensitive `password|passwd|secret|token|apikey|api_key|psk|preshared` key/value shape.

A plain word such as a volume called `filegator_private` does not match.

## Fixtures

`tests/fixtures/prototype/` holds sanitized copies of real collector output, used by
`tests/test_prototype_secrets.py`.

They come from **version-0 output**: they have no `## homeops-prototype collector=... version=1`
header line (the node and Docker fixtures start with `## host: <name> | <date>` instead), and the
pve fixtures no longer contain a `## wireguard` section.

All host names, IP addresses and MAC addresses in the fixtures are fictional replacements, and the
fixtures contain no WireGuard peer keys. The real-to-fictional mapping table is a de-anonymization
key and is deliberately kept outside this repository.
