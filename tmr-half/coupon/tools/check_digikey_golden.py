#!/usr/bin/env python3
"""Compare the two-board CSVs against the independently reviewed manual BOM."""
from digikey_bom import HEADER, NAMES, ROOT, TOOLS, read_csv

FIXTURE = TOOLS / "digikey-two-board-golden.csv"


def main():
    rows = read_csv(FIXTURE)
    errors = []
    for mode, name in zip(("usb", "battery"), NAMES):
        expected = {r["digikey_pn"]: (r["mpn"], r[f"{mode}_quantity"], r[f"{mode}_need"])
                    for r in rows if r[f"{mode}_quantity"]}
        actual = {}
        for r in read_csv(ROOT / "fab" / name, HEADER):
            pn = r["Digi-Key Part Number"]
            if pn in actual:
                errors.append(f"{name} {pn}: duplicate SKU")
            actual[pn] = (r["Manufacturer Part Number"], r["Quantity"], r["Per-build Need (pieces)"])
        for pn in sorted(expected.keys() | actual.keys()):
            if expected.get(pn) != actual.get(pn):
                errors.append(f"{name} {pn}: expected (MPN, quantity, need) {expected.get(pn)}, got {actual.get(pn)}")
        if not expected:
            errors.append(f"{name}: no expected lines in {FIXTURE.name}")
    if errors:
        raise SystemExit("DigiKey two-board golden mismatch:\n" + "\n".join(errors))
    print("DigiKey two-board golden: both BOMs match the reviewed SKUs, MPNs, quantities and needs")


if __name__ == "__main__":
    main()
