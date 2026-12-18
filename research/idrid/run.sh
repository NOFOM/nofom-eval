#!/usr/bin/env bash
# Run on an ephemeral, dedicated Linux Docker worker for public research only.
set -euo pipefail
umask 077
files="$(cd "$(dirname "$0")" && pwd)"
target="${1:-$PWD/retinal-docker.json}"
[[ "$target" = /* && ! -e "$target" ]] || { echo 'Provide a new absolute result path' >&2; exit 2; }
root="${NOFOM_SRC:-$files/../runner}"
cd "$root"
test -f uv.lock
docker version >/dev/null
uv sync --locked --no-dev
scratch="$(mktemp -d)"
clean() {
  if mountpoint -q "$scratch"; then sudo umount "$scratch"; fi
  rmdir "$scratch"
}
trap clean EXIT
sudo mount -t tmpfs -o "size=64m,mode=0700,uid=$(id -u),gid=$(id -g),nodev,nosuid,noexec" tmpfs "$scratch"
uv run --locked --no-dev python -B "$files/check.py" "$scratch" "$target"
