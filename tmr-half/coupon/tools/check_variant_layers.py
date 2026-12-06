#!/usr/bin/env python3
"""Compare all nine non-silk members of each independently plotted Gerber archive."""
from zipfile import ZipFile

from build_variants import variant_outputs
from design import ROOT, STEM
from export_fab import NAME

SILK = {f"{STEM}-F_Silkscreen.gto", f"{STEM}-B_Silkscreen.gbo"}
REQUIRED = SILK | {f"{STEM}-{suffix}" for suffix in (
    "F_Cu.gtl", "B_Cu.gbl", "F_Mask.gts", "B_Mask.gbs", "F_Paste.gtp", "B_Paste.gbp",
    "PTH.drl", "NPTH.drl", "Edge_Cuts.gm1",
)}


def contents(path):
    with ZipFile(path) as archive:
        members = archive.namelist()
        if set(members) != REQUIRED or len(members) != len(REQUIRED):
            raise SystemExit(f"{path}: unexpected or duplicate archive members: {members}")
        return {member: archive.read(member) for member in members}


def main():
    base = contents(ROOT / "fab" / f"{NAME}-gerbers.zip")
    for directory in variant_outputs():
        name = directory.name
        variant = contents(directory / f"{NAME}-{name}-gerbers.zip")
        for layer in sorted(REQUIRED - SILK):
            if base[layer] != variant[layer]:
                raise SystemExit(f"{name}: non-silkscreen member differs from base: {layer}")
        if any(variant[layer] == base[layer] for layer in SILK):
            raise SystemExit(f"{name}: missing decorative changes on a silkscreen layer")
        print(f"{name}: all {len(REQUIRED-SILK)} non-silkscreen members are byte-identical")


if __name__ == "__main__":
    main()
