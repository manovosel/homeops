#!/usr/bin/env bash
# Read-only inventory of a Proxmox node. Prints no secrets: config lines are whitelisted by key,
# WireGuard peer keys are truncated to 8 characters.
echo "## homeops-prototype collector=pve version=1 host=$(hostname) date=$(date -Is)"
trunc_keys() { sed -E 's/^([A-Za-z0-9+\/]{8})[A-Za-z0-9+\/]{35}=/\1.../'; }
echo "## pveversion";  pveversion
echo "## addresses";   ip -br addr; ip route
echo "## storage";     pvesm status
echo "## qm list";     qm list
echo "## pct list";    pct list
for id in $(qm list | awk 'NR>1{print $1}'); do
  echo "## qm config $id"
  qm config "$id" | grep -E '^(name|onboot|cores|memory|net[0-9]+|scsi[0-9]+|virtio[0-9]+|sata[0-9]+|ide[0-9]+|boot):'
done
for id in $(pct list | awk 'NR>1{print $1}'); do
  echo "## pct config $id"
  pct config "$id" | grep -E '^(hostname|onboot|cores|memory|net[0-9]+|rootfs|mp[0-9]+):'
  if pct status "$id" | grep -q running; then
    echo "# live addresses"; pct exec "$id" -- ip -4 -br addr 2>/dev/null
  fi
done
echo "## wireguard"
if command -v wg >/dev/null; then
  for i in $(wg show interfaces); do
    echo "# $i"; ip -4 addr show "$i" | grep inet
    wg show "$i" endpoints | trunc_keys; wg show "$i" allowed-ips | trunc_keys; wg show "$i" latest-handshakes | trunc_keys
  done
fi
echo "## backup jobs"; cat /etc/pve/jobs.cfg 2>/dev/null
