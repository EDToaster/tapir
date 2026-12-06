#!/usr/bin/env python3
"""Use the real KiCad export to check procurement logic and fault rejection."""
import csv
import json
import shutil
import subprocess
import sys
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
                            row["Reference Designator"] = "Q1/Q2/Q3/Q4"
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
                line = dict(zip(HEADER, result))
                self.assertEqual((line["Quantity"], line["Per-build Need (pieces)"]), (quantity, need))

    def test_reference_fields_have_separate_limits(self):
        cap = self.fitted["C1"]
        refs = {f"C{i}": cap for i in (*range(1, 9), *range(25, 31))}
        line, = rows(refs, set(), 2)
        exported = dict(zip(HEADER, line))
        self.assertEqual(exported["Reference Designator"], "C1/C2/C3/C4/C5/C6/C7/C8/C25/C26/C27/C28/C29/C30")
        self.assertEqual(exported["Customer Reference"], "TMR-C1")
        accepted, = rows({"C" + "1" * 35: cap}, set(), 2)
        self.assertEqual(len(dict(zip(HEADER, accepted))["Customer Reference"]), 40)
        with self.assertRaisesRegex(ValueError, "Customer Reference .*got 41"):
            list(rows({"C" + "1" * 36: cap}, set(), 2))
        with self.assertRaisesRegex(ValueError, "Reference Designator .*got"):
            list(rows({f"C{i}": cap for i in range(1, 81)}, set(), 2))

    def test_listing_must_encode_the_exact_mpn(self):
        parsed = read_csv(TOOLS / "digikey-parts.csv")
        row = dict(parsed[0], listing=parsed[1]["listing"])
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "parts.csv"
            with path.open("w", newline="") as f:
                writer = csv.DictWriter(f, fieldnames=row)
                writer.writeheader()
                writer.writerow(row)
            with self.assertRaisesRegex(ValueError, f"Canadian product detail for MPN {row['mpn']}"):
                load_parts(path)

    def test_custom_run_does_not_overwrite_standard_lists(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            tools = root / "tools"
            tools.mkdir()
            fab = root / "fab"
            fab.mkdir()
            for name in ("digikey_bom.py", "digikey-parts.csv", "bom-options.json"):
                shutil.copyfile(TOOLS / name, tools / name)
            for name in NAMES:
                shutil.copyfile(ROOT / "fab" / name, fab / name)
            before = {name: (fab / name).read_bytes() for name in NAMES}
            command = [sys.executable, str(tools / "digikey_bom.py"), "--boards", "3",
                       "--bom", str(self.bom), "--netlist", str(self.netlist)]
            run = subprocess.run(command, capture_output=True, text=True)
            self.assertEqual(run.returncode, 0, run.stderr)
            for name in NAMES:
                generated = read_csv(root / "build" / "digikey-3" / name, HEADER)
                self.assertEqual(generated[0]["Per-build Need (pieces)"], "42")
            run = subprocess.run([*command, "--output", str(tools / ".." / "fab")],
                                 capture_output=True, text=True)
            self.assertEqual(run.returncode, 2)
            self.assertIn("fab/ is reserved for the standard two-board BOMs", run.stderr)
            self.assertEqual({name: (fab / name).read_bytes() for name in NAMES}, before)


if __name__ == "__main__":
    unittest.main()
