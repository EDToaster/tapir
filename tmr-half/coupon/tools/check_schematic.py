#!/usr/bin/env python3
"""Compare KiCad's own netlist export of the schematic with the design manifest, pin by pin."""
import argparse
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from design import circuit

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("netlist")
parser.add_argument("--only", choices=("manifest", "critical"), help="run one independent CI gate")
args = parser.parse_args()

want, declared, manifest_values, manifest_dnp = {}, set(), {}, {}
pin_errors = []
checked = 0
reference = json.loads(Path(__file__).with_name("datasheet-pins.json").read_text())
seen = set()
for c in circuit()["components"]:
    manifest_values[c["ref"]] = c["value"]
    manifest_dnp[c["ref"]] = c["dnp"]
    if c["mpn"] in reference:
        seen.add(c["mpn"])
        expected = dict(entry.split(":") for entry in reference[c["mpn"]]["pins"].split())
        names = {p: d["name"] for p, d in c["pins"].items()}
        if names != expected:
            pin_errors.append((c["ref"], expected, names))
        checked += len(expected)
    for pad, pin in c["pins"].items():
        declared.add((c["ref"], pad))
        if pin["net"]:
            want[(c["ref"], pad)] = pin["net"]
got = {}
root = ET.parse(args.netlist).getroot()
components = root.findall("./components/comp")
schematic_values = {c.get("ref"): c.findtext("value") for c in components}
schematic_dnp = {c.get("ref"): c.find("property[@name='dnp']") is not None for c in components}
for net in root.iter("net"):
    name = net.get("name").lstrip("/")
    for node in net.iter("node"):
        if not name.startswith("unconnected-"):
            got[(node.get("ref"), node.get("pin"))] = name
bad = sorted(k for k in set(want) | set(got) if want.get(k) != got.get(k))
intent = json.loads(Path(__file__).with_name("critical-connections.json").read_text())
critical = intent["nets"]
critical_errors = []
for ref, pins in critical.items():
    for pin, expected in pins.items():
        k = (ref, pin)
        if k not in declared or want.get(k) != expected or got.get(k) != expected:
            critical_errors.append(k)
            print(f"CRITICAL CONNECTION {ref}.{pin}: expected {expected!r}, "
                  f"manifest {want.get(k)!r}, schematic {got.get(k)!r}")
value_errors = []
for ref, expected in intent["values"].items():
    manifest, schematic = manifest_values.get(ref), schematic_values.get(ref)
    if manifest != expected or schematic != expected:
        value_errors.append(ref)
        print(f"CRITICAL VALUE {ref}: expected {expected!r}, manifest {manifest!r}, schematic {schematic!r}")
dnp_errors = []
for ref, expected in intent["dnp"].items():
    manifest, schematic = manifest_dnp.get(ref), schematic_dnp.get(ref)
    if manifest != expected or schematic != expected:
        dnp_errors.append(ref)
        print(f"CRITICAL DNP {ref}: expected {expected!r}, manifest {manifest!r}, schematic {schematic!r}")
for k in bad:
    print("MISMATCH", k, "manifest", want.get(k), "schematic", got.get(k))
for part, expected, actual in pin_errors:
    print("DATASHEET MISMATCH", part, "reference", expected, "manifest", actual)
if unused := reference.keys() - seen:
    print("DATASHEET FIXTURES WITHOUT A MANIFEST MATCH", sorted(unused))
print(f"schematic netlist: {len(got)} connected pins, {len(set(got.values()))} nets, {len(bad)} mismatches; "
      f"datasheet: {checked} manifest pins checked, {len(pin_errors)} parts mismatch")
print(f"critical connections: {sum(map(len, critical.values()))} independent pin assertions, "
      f"{len(critical_errors)} mismatches")
print(f"critical values: {len(intent['values'])} independent passive assertions, {len(value_errors)} mismatches")
print(f"critical DNP: {len(intent['dnp'])} independent fit assertions, {len(dnp_errors)} mismatches")
manifest_failed = bad or pin_errors or unused
critical_failed = critical_errors or value_errors or dnp_errors
sys.exit(int(bool((args.only != "critical" and manifest_failed) or (args.only != "manifest" and critical_failed))))
