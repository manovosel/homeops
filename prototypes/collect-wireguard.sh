#!/bin/sh
# Read-only WireGuard overview. Prints no secrets: only endpoints, allowed-ips, handshakes; peer keys truncated.
echo "## homeops-prototype collector=wireguard version=1 host=$(hostname) date=$(date -Is 2>/dev/null || date)"
trunc_keys() { sed -E 's/^([A-Za-z0-9+\/]{8})[A-Za-z0-9+\/]{35}=/\1.../'; }
for i in $(wg show interfaces); do
  echo "# $i"; ip -4 addr show "$i" | grep inet
  wg show "$i" endpoints | trunc_keys; wg show "$i" allowed-ips | trunc_keys; wg show "$i" latest-handshakes | trunc_keys
done
