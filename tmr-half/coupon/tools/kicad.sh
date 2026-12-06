#!/bin/sh
# Run a command inside the pinned KiCad 10.0.8 image with this coupon folder mounted at the same path.
# Usage: tools/kicad.sh python3 tools/place_board.py   |   tools/kicad.sh kicad-cli version
set -eu
here=$(cd "$(dirname "$0")/.." && pwd)
repo=$(git -C "$here" rev-parse --show-toplevel 2>/dev/null || (cd "$here/../.." && pwd))
image=${TAPIR_KICAD_IMAGE:-kicad/kicad:10.0.8@sha256:3f4a01786dfbe803a65f345c3342b765db9add913f5e9448f8356793714ddc34}
exec docker run --rm -u "$(id -u):$(id -g)" -e HOME=/tmp -e KICAD10_3DMODEL_DIR=/usr/share/kicad/3dmodels \
  -v "$repo":"$repo" -w "$here" "$image" "$@"
