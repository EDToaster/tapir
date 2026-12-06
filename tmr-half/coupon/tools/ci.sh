#!/bin/sh
# One coupon build/check stage. Run the same stages locally with tools/build.sh.
set -eu
here=$(cd "$(dirname "$0")/.." && pwd)
cd "$here"
test "$#" -eq 1 || { echo "usage: tools/ci.sh STAGE" >&2; exit 2; }
export TAPIR_KICAD_IMAGE=tapir-coupon-ci:local
k=tools/kicad.sh
pcb=tmr-coupon.kicad_pcb
sch=tmr-coupon.kicad_sch
netlist=build/netlist.xml

case "$1" in
    image)
        docker build --platform linux/amd64 -t "$TAPIR_KICAD_IMAGE" -f tools/ci.Dockerfile tools
        ;;
    generate-schematic)
        mkdir -p build reports docs routing
        "$k" sh -ec '
            python3 tools/design.py
            python3 tools/bom.py
            python3 tools/footprints.py
            python3 tools/project.py
            python3 tools/schematic.py
            kicad-cli sch export netlist --format kicadxml -o build/netlist.xml tmr-coupon.kicad_sch
            kicad-cli sch export bom --fields Reference,MPN,DNP --labels Ref,MPN,DNP \
                --ref-range-delimiter "" -o build/digikey-schematic.csv tmr-coupon.kicad_sch
        '
        ;;
    erc)
        "$k" kicad-cli sch erc --severity-all --exit-code-violations --format report -o reports/erc.rpt "$sch"
        sed -i -E '1s/\([^,]*, Encoding/(Encoding/' reports/erc.rpt
        ;;
    schematic-manifest)
        "$k" python3 tools/check_schematic.py --only manifest "$netlist"
        ;;
    critical-connections)
        "$k" python3 tools/check_schematic.py --only critical "$netlist"
        ;;
    led-faults)
        "$k" python3 tools/check_led_faults.py "$netlist"
        ;;
    critical-faults)
        "$k" python3 tools/check_critical_faults.py "$netlist"
        ;;
    digikey-boms)
        "$k" python3 tools/digikey_bom.py
        ;;
    digikey-bom-faults)
        "$k" python3 tools/test_digikey_bom.py
        ;;
    generate-board)
        "$k" sh -ec 'python3 tools/place_board.py; python3 tools/frozen_copper.py'
        ;;
    drc)
        "$k" kicad-cli pcb drc --all-track-errors --severity-all --exit-code-violations \
            --format json -o build/drc-layout.json "$pcb"
        ;;
    parity)
        # Retain KiCad's full parity-aware DRC report as the canonical report.
        "$k" kicad-cli pcb drc --schematic-parity --all-track-errors --severity-all --exit-code-violations \
            --format json -o reports/drc.json "$pcb"
        sed -i -E '/^[[:space:]]+"date": /d' reports/drc.json
        ;;
    base-silk)
        "$k" python3 tools/check_silk.py --base
        ;;
    analog)
        "$k" python3 tools/check_analog.py
        ;;
    mechanical)
        "$k" python3 tools/check_mechanical.py
        ;;
    export-fab)
        "$k" python3 tools/export_fab.py
        ;;
    cam)
        "$k" python3 tools/check_cam.py
        ;;
    bom)
        "$k" python3 tools/check_assembly_bom.py fab/tmr-coupon-revA-bom-jlc.csv
        ;;
    cpl)
        "$k" python3 tools/check_cpl.py
        ;;
    base-gerber-silk)
        "$k" python3 tools/check_gerber_silk.py
        ;;
    render-base)
        "$k" python3 tools/build_variants.py --render-base
        ;;
    variants)
        "$k" python3 tools/build_variants.py
        ;;
    variant-silk)
        "$k" python3 tools/check_variant_silk.py native
        ;;
    variant-gerber-silk)
        "$k" python3 tools/check_variant_silk.py gerber
        ;;
    variant-widths)
        "$k" python3 tools/check_variant_silk.py widths
        ;;
    silk-faults)
        "$k" python3 tools/test_silk_geometry.py
        ;;
    variant-layers)
        "$k" python3 tools/check_variant_layers.py
        ;;
    reproducibility)
        set -- bom.csv tmr-coupon.kicad_pcb "$sch" tmr-coupon.kicad_pro tmr-coupon.kicad_dru \
            fp-lib-table sym-lib-table TmrHalfSymbols.kicad_sym TmrHalf.pretty/*.kicad_mod fab/tmr-coupon-revA-gerbers.zip \
            fab/tmr-coupon-revA-bom-jlc.csv fab/tmr-coupon-revA-cpl-jlc.csv \
            fab/digikey-bom-usb-only.csv fab/digikey-bom-with-battery.csv \
            docs/board-top.png docs/board-bottom.png docs/schematic.png reports/*
        git ls-files --error-unmatch -- "$@" >/dev/null
        if ! git diff --exit-code HEAD -- "$@"; then
            echo "Committed coupon outputs are stale. Run tools/build.sh and commit the regenerated outputs." >&2
            exit 1
        fi
        # Reject any leftover checked-in, untracked or ignored output, except
        # the known intermediate trees and machine-local caches.
        prefix=$(git rev-parse --show-prefix)
        status=$(git status --porcelain --untracked-files=all --ignored=matching -- .)
        unexpected=$(printf '%s\n' "$status" | while IFS= read -r entry; do
            case "$entry" in
                ''|"!! ${prefix}build/"|"!! ${prefix}fab/gerbers/"|\
                "!! ${prefix}tmr-coupon.kicad_prl"|"!! ${prefix}tools/__pycache__/") ;;
                *) printf '%s\n' "$entry" ;;
            esac
        done)
        if [ -n "$unexpected" ]; then
            printf 'Coupon build left unexpected files or edits:\n%s\n' "$unexpected" >&2
            exit 1
        fi
        ;;
    *) echo "Unknown coupon stage: $1" >&2; exit 2 ;;
esac
