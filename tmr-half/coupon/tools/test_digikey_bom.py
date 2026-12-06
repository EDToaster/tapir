#!/usr/bin/env python3
"""Use the real KiCad export to check procurement logic and fault rejection."""
import csv
import json
import tempfile
import unittest
from pathlib import Path

from digikey_bom import (HEADER, NAMES, ROOT, SIDE_KEYS, TOOLS, battery_group,
                         fitted_parts, load_parts, read_csv, rows, verify_outputs,
                         verify_schematic_coverage)


class DigiKeyBomTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bom = ROOT / "build" / "digikey-schematic.csv"
        cls.netlist = ROOT / "build" / "netlist.xml"
        cls.options = json.loads((TOOLS / "bom-options.json").read_text())
        cls.parts = load_parts(TOOLS / "digikey-parts.csv")
        cls.fitted = fitted_parts(cls.bom, cls.parts, cls.options["not_purchased"])
        cls.battery = battery_group(cls.options, cls.fitted, cls.netlist)

    def test_missing_mapping_fails_even_for_battery_only(self):
        parts = {k: v for k, v in self.parts.items() if v != self.fitted["R15"]}
        with self.assertRaisesRegex(ValueError, "R15: no DigiKey mapping"):
            fitted_parts(self.bom, parts, self.options["not_purchased"])

    def test_missing_mpn_and_dnp_are_distinct(self):
        for ref, must_fail in (("C17", True), ("C11", False)):
            with self.subTest(ref=ref), tempfile.TemporaryDirectory() as tmp:
                bom = Path(tmp) / "schematic.csv"
                with bom.open("w", newline="") as f:
                    writer = csv.DictWriter(f, fieldnames=SIDE_KEYS)
                    writer.writeheader()
                    writer.writerows(row | ({"MPN": ""} if row["Ref"] == ref else {})
                                     for row in read_csv(self.bom, SIDE_KEYS))
                if must_fail:
                    with self.assertRaisesRegex(ValueError, "C17: no DigiKey mapping"):
                        fitted_parts(bom, self.parts, self.options["not_purchased"])
                else:
                    self.assertNotIn(ref, fitted_parts(bom, self.parts, self.options["not_purchased"]))

    def test_battery_ref_must_exist_and_match_battery_nets(self):
        for bad_ref, error in (("R999", "unique fitted refs"), ("R16", "schematic battery nets")):
            with self.subTest(ref=bad_ref), self.assertRaisesRegex(ValueError, error):
                battery_group({"battery": [*self.battery, bad_ref]}, self.fitted, self.netlist)

    def test_schematic_coverage_catches_ref_hidden_from_bom(self):
        with tempfile.TemporaryDirectory() as tmp:
            bom = Path(tmp) / "schematic.csv"
            with bom.open("w", newline="") as f:
                writer = csv.DictWriter(f, fieldnames=SIDE_KEYS)
                writer.writeheader()
                writer.writerows(r for r in read_csv(self.bom, SIDE_KEYS) if r["Ref"] != "R18")
            with self.assertRaisesRegex(ValueError, "disagree with schematic netlist: .*R18"):
                verify_schematic_coverage(bom, self.netlist)

    def test_written_inventory_catches_leak_across_shared_sku(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp)
            for name in NAMES:
                values = read_csv(ROOT / "fab" / name, HEADER)
                if name == NAMES[0]:
                    for row in values:
                        if row["Digi-Key Part Number"] == "785-1001-1-ND":
                            # Same SKU and rounded order quantity, but wrong refs for USB-only.
                            row["Customer Reference"] = "Q1/Q2/Q3/Q4"
                            row["Per-build Need (pieces)"] = "8"
                with (output / name).open("w", newline="") as f:
                    writer = csv.DictWriter(f, fieldnames=HEADER)
                    writer.writeheader()
                    writer.writerows(values)
            with self.assertRaisesRegex(ValueError, "BOM refs do not match"):
                verify_outputs(output, self.fitted, self.battery, 2)

    def test_pack_counts_allow_spares_even_at_exact_multiple(self):
        pixels = {ref: part for ref, part in self.fitted.items() if part.mpn == "4960"}
        for boards, quantity, need in ((1, 1, 6), (2, 2, 12), (5, 4, 30)):
            with self.subTest(boards=boards):
                result, = rows(pixels, set(), boards)
                self.assertEqual((result[0], result[5]), (quantity, need))


if __name__ == "__main__":
    unittest.main()
