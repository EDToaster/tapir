#!/usr/bin/env python3
"""Generate and validate the DigiKey hand-build lists from KiCad exports."""
import argparse
import csv
import json
import re
import xml.etree.ElementTree as ET
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parent
NAMES = ("digikey-bom-usb-only.csv", "digikey-bom-with-battery.csv")
HEADER = ("Quantity", "Digi-Key Part Number", "Manufacturer Part Number", "Description",
          "Customer Reference", "Per-build Need (pieces)", "Notes")
SIDE_KEYS = ("Ref", "MPN", "DNP")


@dataclass(frozen=True)
class Part:
    mpn: str
    pn: str
    description: str
    pack: int
    multiple: int
    spares: int
    notes: str

    def order_quantity(self, need):
        pieces_per_break = self.pack * self.multiple
        return ((need + self.spares + pieces_per_break - 1) // pieces_per_break) * self.multiple


def read_csv(path, expected=None):
    with path.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        if expected is not None and tuple(reader.fieldnames or ()) != expected:
            raise ValueError(f"{path}: unexpected columns {reader.fieldnames}")
        return list(reader)


def load_parts(path):
    parts, seen_pn = {}, set()
    for row in read_csv(path):
        part = Part(row["mpn"], row["digikey_pn"], row["description"],
                    int(row["pieces_per_unit"]), int(row["order_multiple"]), int(row["spares"]), row["notes"])
        if (not part.mpn or not part.pn.endswith("-ND") or not part.description
                or not row["listing"].startswith("https://www.digikey.ca/")
                or min(part.pack, part.multiple, part.spares) < 1 or part.pn in seen_pn):
            raise ValueError(f"invalid or duplicate DigiKey listing: {part.pn}")
        seen_pn.add(part.pn)
        for key in [part.mpn, *row["schematic_aliases"].split()]:
            if key in parts:
                raise ValueError(f"duplicate schematic MPN mapping: {key}")
            parts[key] = part
    return parts


def fitted_parts(bom, parts, not_purchased):
    fitted, seen = {}, set()
    for row in read_csv(bom, SIDE_KEYS):
        ref, mpn, dnp = (row[key] for key in SIDE_KEYS)
        if not re.fullmatch(r"[A-Z]+[0-9]+", ref) or ref in seen or dnp not in ("", "DNP"):
            raise ValueError(f"unexpected KiCad BOM row: {row}")
        seen.add(ref)
        if dnp:
            continue
        if ref in not_purchased:
            if mpn:
                raise ValueError(f"{ref}: unexpected MPN {mpn} for non-purchased schematic ref")
            continue
        if mpn not in parts:
            raise ValueError(f"{ref}: no DigiKey mapping for {mpn or 'missing MPN'}")
        fitted[ref] = parts[mpn]
    return fitted


def verify_schematic_coverage(bom, netlist):
    # KiCad's CSV can omit symbols marked exclude-from-BOM. A separately
    # exported netlist makes a fitted MPN omission visible rather than silent.
    expected = {}
    for comp in ET.parse(netlist).findall("./components/comp"):
        mpn = comp.findtext("fields/field[@name='MPN']")
        if mpn and comp.find("property[@name='dnp']") is None:
            expected[comp.attrib["ref"]] = mpn
    actual = {r["Ref"]: r["MPN"] for r in read_csv(bom, SIDE_KEYS) if r["MPN"] and not r["DNP"]}
    mismatch = [ref for ref in expected.keys() | actual.keys() if expected.get(ref) != actual.get(ref)]
    if not expected or mismatch:
        raise ValueError(f"KiCad BOM fitted MPNs disagree with schematic netlist: {sorted(mismatch)}")


def battery_group(options, fitted, netlist):
    refs = options["battery"]
    group = set(refs)
    if not group or len(group) != len(refs) or group - fitted.keys():
        raise ValueError(f"battery group must contain unique fitted refs; missing {sorted(group - fitted.keys())}")
    touched = defaultdict(set)
    has_module_battery_input = False
    for net in ET.parse(netlist).findall("./nets/net"):
        name = net.attrib["name"].lstrip("/")
        if name.startswith("unconnected-"):
            continue
        for node in net.findall("node"):
            ref, pin = node.attrib["ref"], node.attrib["pin"]
            if (ref, pin, name) == ("A1", "24", "BAT_SW"):
                has_module_battery_input = True
                continue
            touched[ref].add(name)
    schematic_group = {ref for ref, nets in touched.items() if any(n.startswith("BAT_") for n in nets)}
    shared = {ref for ref in group if any(n != "GND" and not n.startswith("BAT_") for n in touched[ref])}
    if not has_module_battery_input or schematic_group != group or shared:
        raise ValueError(f"battery group disagrees with schematic battery nets: "
                         f"missing {sorted(schematic_group - group)}, extra {sorted(group - schematic_group)}, "
                         f"shared {sorted(shared)}, module B+ present: {has_module_battery_input}")
    return group


def ref_order(ref):
    prefix, num = re.fullmatch(r"([A-Z]+)([0-9]+)", ref).groups()
    return prefix, int(num)


def rows(fitted, omitted, boards):
    groups = defaultdict(list)
    for ref, part in fitted.items():
        if ref not in omitted:
            groups[part].append(ref)
    for part, refs in sorted(groups.items(), key=lambda entry: min(map(ref_order, entry[1]))):
        need = len(refs) * boards
        yield (part.order_quantity(need), part.pn, part.mpn, part.description,
               "/".join(sorted(refs, key=ref_order)), need, part.notes)


def verify_outputs(output, fitted, battery, boards):
    inventories = []
    for name in NAMES:
        seen, suppliers = set(), set()
        for row in read_csv(output / name, HEADER):
            refs = row["Customer Reference"].split("/")
            pn = row["Digi-Key Part Number"]
            if len(set(refs)) != len(refs) or seen.intersection(refs) or pn in suppliers:
                raise ValueError(f"{name}: duplicate refs or DigiKey PN: {refs}")
            need = len(refs) * boards
            if (int(row["Per-build Need (pieces)"]) != need
                    or any(ref not in fitted or fitted[ref].pn != pn
                           or fitted[ref].mpn != row["Manufacturer Part Number"] for ref in refs)
                    or int(row["Quantity"]) != fitted[refs[0]].order_quantity(need)):
                raise ValueError(f"{name}: wrong part or quantity for {refs}")
            seen.update(refs)
            suppliers.add(pn)
        inventories.append(seen)
    usb, full = inventories
    if usb & battery or full - usb != battery or full != fitted.keys() or usb - full:
        raise ValueError("DigiKey BOM refs do not match the USB-only and with-battery inventories")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--boards", type=int, default=2)
    parser.add_argument("--bom", type=Path, default=ROOT / "build" / "digikey-schematic.csv")
    parser.add_argument("--netlist", type=Path, default=ROOT / "build" / "netlist.xml")
    parser.add_argument("--output", type=Path, default=ROOT / "fab")
    args = parser.parse_args()
    if args.boards < 1:
        parser.error("--boards must be positive")
    try:
        options = json.loads((TOOLS / "bom-options.json").read_text())
        fitted = fitted_parts(args.bom, load_parts(TOOLS / "digikey-parts.csv"), options["not_purchased"])
        verify_schematic_coverage(args.bom, args.netlist)
        group = battery_group(options, fitted, args.netlist)
        args.output.mkdir(parents=True, exist_ok=True)
        counts = []
        for name, omitted in zip(NAMES, (group, set())):
            with (args.output / name).open("w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f, lineterminator="\n")
                writer.writerow(HEADER)
                lines = list(rows(fitted, omitted, args.boards))
                writer.writerows(lines)
                counts.append(len(lines))
        verify_outputs(args.output, fitted, group, args.boards)
    except (ValueError, KeyError, ET.ParseError) as e:
        parser.exit(1, f"DigiKey BOM: {e}\n")
    print(f"DigiKey BOMs ({args.boards} boards): {counts[0]} USB-only lines, "
          f"{counts[1]} battery lines; exact battery delta {sorted(group, key=ref_order)}")


if __name__ == "__main__":
    main()
