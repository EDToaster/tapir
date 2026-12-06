#!/bin/sh
# Regenerate the coupon and variants with the same pinned tools and gates as CI.
# Run "sh tools/ci.sh reproducibility" afterwards to compare with the current commit.
set -eu
[ "$#" -eq 0 ] || { echo "Usage: tools/build.sh (no arguments; replays the checked-in copper)" >&2; exit 2; }
here=$(cd "$(dirname "$0")/.." && pwd)
cd "$here"
for stage in image generate-schematic erc schematic-manifest critical-connections led-faults critical-faults \
    digikey-boms digikey-bom-golden digikey-bom-faults \
    generate-board drc parity base-silk analog mechanical export-fab cam bom cpl base-gerber-silk render-base \
    variants variant-silk variant-gerber-silk variant-widths silk-faults variant-layers; do
    echo "== $stage =="
    sh tools/ci.sh "$stage"
done
echo "build ok"
