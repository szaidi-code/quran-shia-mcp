#!/usr/bin/env bash
# Build the image, load it into the K3s node (no registry) and roll the deployment.
#   deploy/deploy.sh [version]      e.g. deploy/deploy.sh 1.4.1   (default: VERSION in server.py)
set -euo pipefail
cd "$(dirname "$0")/.."
K3S_HOST=${K3S_HOST:-root@192.168.1.152}
VERSION=${1:-$(sed -n 's/^VERSION *= *"\(.*\)"/\1/p' server.py | head -1)}
IMAGE=localhost/quran-shia-mcp:$VERSION
ENGINE=$(command -v podman || command -v docker)

"$ENGINE" build -t "$IMAGE" .
"$ENGINE" save "$IMAGE" | ssh "$K3S_HOST" k3s ctr images import -
sed "s#localhost/quran-shia-mcp:[0-9A-Za-z._-]*#$IMAGE#" deploy/k3s.yaml | ssh "$K3S_HOST" k3s kubectl apply -f -
ssh "$K3S_HOST" k3s kubectl -n quran-shia-mcp rollout status deploy/quran-shia-mcp --timeout=180s
