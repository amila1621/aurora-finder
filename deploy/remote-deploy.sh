#!/usr/bin/env bash
# Runs ON the server (streamed over ssh by .github/workflows/cd.yml, or by hand):
#   ssh root@<host> 'bash -s -- <image-tag>' < deploy/remote-deploy.sh
#
# Expects the images aurora-finder-backend:<tag> and aurora-finder-web:<tag> to be loaded already and
# /opt/aurora-finder/docker-compose.prod.yml to be current. Points `latest` at <tag>, recreates the
# containers that changed, waits for the stack to answer its health check, and rolls the images back
# to what was running before if it doesn't.
#
# Rollback only restores the *images*. Alembic migrations run on backend boot and are not reverted, so
# migrations must stay backward-compatible with the previous release (add columns/tables, don't drop
# or rename in the same release that stops using them).

set -euo pipefail

TAG=${1:?usage: remote-deploy.sh <image-tag>}
DIR=/opt/aurora-finder
HEALTH_URL=http://172.17.0.1:8090/api/health   # web container -> backend; same path the host nginx uses
IMAGES=(aurora-finder-backend aurora-finder-web)

cd "$DIR"
compose() { docker compose -f docker-compose.prod.yml "$@"; }

wait_healthy() {
  for _ in $(seq 1 40); do
    if curl -fsS -m 4 "$HEALTH_URL" >/dev/null 2>&1; then return 0; fi
    sleep 3
  done
  return 1
}

for img in "${IMAGES[@]}"; do
  docker image inspect "$img:$TAG" >/dev/null || { echo "missing image $img:$TAG" >&2; exit 1; }
done

# Remember what is running now (by ID, so the old image can't be lost when `latest` moves).
declare -A PREV
for img in "${IMAGES[@]}"; do
  PREV[$img]=$(docker image inspect -f '{{.Id}}' "$img:latest" 2>/dev/null || true)
done

for img in "${IMAGES[@]}"; do docker tag "$img:$TAG" "$img:latest"; done

echo "==> starting $TAG"
if compose up -d --no-build && wait_healthy; then
  echo "==> healthy: $TAG is live"
  compose ps
  # Keep the 3 newest tagged builds per image for manual rollback; leave everything else alone.
  for img in "${IMAGES[@]}"; do
    docker image ls "$img" --format '{{.Repository}}:{{.Tag}}' \
      | grep -vE ':(latest|<none>)$' | tail -n +4 | xargs -r docker rmi >/dev/null 2>&1 || true
  done
  exit 0
fi

echo "==> $TAG did not become healthy" >&2
compose ps >&2 || true
compose logs --tail=30 backend >&2 || true

if [ -n "${PREV[aurora-finder-backend]}" ] && [ -n "${PREV[aurora-finder-web]}" ]; then
  echo "==> rolling back to the previous images" >&2
  for img in "${IMAGES[@]}"; do docker tag "${PREV[$img]}" "$img:latest"; done
  compose up -d --no-build >&2 || true
  if wait_healthy; then echo "==> ROLLED BACK: previous release is live again" >&2
  else echo "==> ROLLBACK ALSO UNHEALTHY - manual intervention needed" >&2; fi
else
  echo "==> no previous images to roll back to" >&2
fi
exit 1
