#!/usr/bin/env python3
"""Check each placed ref's orderable part against the independent coupon fixture."""
import csv
import json
import sys
from pathlib import Path

from design import circuit


def verify(path):
    intent = json.loads(Path(__file__).with_name("critical-connections.json").read_text())["lcsc"]
    refs, parts = intent["refs"], intent["parts"]
    if set(refs.values()) != parts.keys():
        raise ValueError("LCSC fixture references and part catalog disagree")
    manifest = {c["ref"]: (c["lcsc"], c["mpn"], c["value"]) for c in circuit()["components"]
                if c["fit"] == "jlc" and not c["dnp"]}
    bom = {}
    with path.open(newline="") as file:
        for row in csv.DictReader(file):
            for ref in row["Designator"].split(","):
                if ref in bom:
                    raise ValueError(f"Duplicate JLC BOM reference: {ref}")
                bom[ref] = row["LCSC Part #"], row["Comment"]
    failed = 0
    for ref in sorted(refs.keys() | manifest.keys() | bom.keys()):
        code = refs.get(ref)
        part = parts[code] if code else None
        expected_manifest = (code, part["mpn"], part["value"]) if part else None
        expected_bom = (code, part["mpn"]) if part else None
        if manifest.get(ref) != expected_manifest or bom.get(ref) != expected_bom:
            failed += 1
            print(f"CRITICAL ASSEMBLY {ref}: expected manifest {expected_manifest!r}, BOM {expected_bom!r}; "
                  f"got manifest {manifest.get(ref)!r}, BOM {bom.get(ref)!r}")
    print(f"critical assembly: {len(refs)} fitted refs, {len(parts)} part identities, {failed} mismatches")
    return bool(failed)


if __name__ == "__main__":
    sys.exit(verify(Path(sys.argv[1])))
