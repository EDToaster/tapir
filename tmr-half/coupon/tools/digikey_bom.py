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
from urllib.parse import unquote, urlsplit

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parent
NAMES = ("digikey-bom-usb-only.csv", "digikey-bom-with-battery.csv")
HEADER = ("Quantity", "Digi-Key Part Number", "Manufacturer Part Number", "Description",
          "Reference Designator", "Customer Reference", "Per-build Need (pieces)", "Notes")
SIDE_KEYS = ("Ref", "MPN", "DNP")
STANDARD_BOARDS = 2
CUSTOMER_REFERENCE_LIMIT = 40
DESIGNATOR_LIMIT = 255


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
                or min(part.pack, part.multiple, part.spares) < 1 or part.pn in seen_pn):
            raise ValueError(f"invalid or duplicate DigiKey listing: {part.pn}")
        listing = urlsplit(row["listing"])
        product = re.fullmatch(r"/en/products/detail/[^/]+/([^/]+)/[0-9]+/?", unquote(listing.path))
        if (listing.scheme, listing.netloc) != ("https", "www.digikey.ca") or not product or product[1] != part.mpn:
            raise ValueError(f"DigiKey listing URL must be a Canadian product detail for MPN {part.mpn}: {row['listing']}")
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


def check_reference_length(field, value, limit):
    if not value or len(value) > limit:
        raise ValueError(f"{field} must have 1–{limit} characters (got {len(value)}): {value}")


def rows(fitted, omitted, boards):
    groups = defaultdict(list)
    for ref, part in fitted.items():
        if ref not in omitted:
            groups[part].append(ref)
    for part, refs in sorted(groups.items(), key=lambda entry: min(map(ref_order, entry[1]))):
        refs.sort(key=ref_order)
        need = len(refs) * boards
        designators, customer_ref = "/".join(refs), f"TMR-{refs[0]}"
        check_reference_length("Reference Designator", designators, DESIGNATOR_LIMIT)
        check_reference_length("Customer Reference", customer_ref, CUSTOMER_REFERENCE_LIMIT)
        yield (part.order_quantity(need), part.pn, part.mpn, part.description,
               designators, customer_ref, need, part.notes)


def verify_outputs(output, fitted, battery, boards):
    inventories = []
    for name in NAMES:
        seen, suppliers = set(), set()
        for row in read_csv(output / name, HEADER):
            designators = row["Reference Designator"]
            check_reference_length("Reference Designator", designators, DESIGNATOR_LIMIT)
            check_reference_length("Customer Reference", row["Customer Reference"], CUSTOMER_REFERENCE_LIMIT)
            refs = designators.split("/")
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
    parser.add_argument("--boards", type=int, help="custom board count (default: 2)")
    parser.add_argument("--bom", type=Path, default=ROOT / "build" / "digikey-schematic.csv")
    parser.add_argument("--netlist", type=Path, default=ROOT / "build" / "netlist.xml")
    parser.add_argument("--output", type=Path, help="default: fab/ for a standard run, build/digikey-N for --boards")
    args = parser.parse_args()
    boards = STANDARD_BOARDS if args.boards is None else args.boards
    if boards < 1:
        parser.error("--boards must be positive")
    standard_output = ROOT / "fab"
    output = args.output or (standard_output if args.boards is None else ROOT / "build" / f"digikey-{boards}")
    if boards != STANDARD_BOARDS and output.resolve() == standard_output.resolve():
        parser.error("fab/ is reserved for the standard two-board BOMs; choose an output under build/")
    try:
        options = json.loads((TOOLS / "bom-options.json").read_text())
        fitted = fitted_parts(args.bom, load_parts(TOOLS / "digikey-parts.csv"), options["not_purchased"])
        verify_schematic_coverage(args.bom, args.netlist)
        group = battery_group(options, fitted, args.netlist)
        lists = [list(rows(fitted, omitted, boards)) for omitted in (group, set())]
        output.mkdir(parents=True, exist_ok=True)
        for name, lines in zip(NAMES, lists):
            with (output / name).open("w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f, lineterminator="\n")
                writer.writerow(HEADER)
                writer.writerows(lines)
        verify_outputs(output, fitted, group, boards)
    except (ValueError, KeyError, ET.ParseError, OSError) as e:
        parser.exit(1, f"DigiKey BOM: {e}\n")
    print(f"DigiKey BOMs ({boards} boards): {len(lists[0])} USB-only lines, "
          f"{len(lists[1])} battery lines; exact battery delta {sorted(group, key=ref_order)}")


if __name__ == "__main__":
    main()
