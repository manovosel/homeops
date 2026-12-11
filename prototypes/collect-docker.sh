#!/usr/bin/env bash
# Read-only Docker host inventory. No inspect, no env output.
echo "## homeops-prototype collector=docker version=1 host=$(hostname) date=$(date -Is)"
ip -4 -br addr
df -h /
echo "## containers"
docker ps -a --format 'table {{.Names}}\t{{.Image}}\t{{.Status}}\t{{.Ports}}'
echo "## compose projects"; docker compose ls 2>/dev/null
echo "## volumes";  docker volume ls --format '{{.Name}}'
echo "## networks"; docker network ls --format '{{.Name}}\t{{.Driver}}'
