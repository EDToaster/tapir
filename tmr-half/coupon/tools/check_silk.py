#!/usr/bin/python3
"""Verify the reviewed functional legend inventory on the base and every variant."""
import argparse
from collections import Counter
import json
from pathlib import Path

import pcbnew as k

from design import ROOT, STEM

LAYERS = {k.F_SilkS: "F", k.B_SilkS: "B"}
FIXTURE = ROOT / "tools" / "functional-silk.json"


def describe(item):
    kind = item.GetClass()
    b = item.GetBoundingBox()
    placement = [b.GetLeft(), b.GetTop(), b.GetRight(), b.GetBottom()]
    if kind == "PCB_SHAPE":
        geom = [item.GetShapeStr(), item.GetWidth(), bool(item.IsAnyFill()),
                list(item.GetStart()), list(item.GetEnd())]
        # Pin-1 triangles and similar solid marks must retain their exact vertices.
        if item.GetShape() == k.SHAPE_T_POLY:
            p = item.GetPolyShape()
            geom.append([[list(p.Outline(i).CPoint(j)) for j in range(p.Outline(i).PointCount())]
                         for i in range(p.OutlineCount())])
    else:
        geom = [item.GetText(), item.GetTextThickness()]
    return [LAYERS[item.GetLayer()], kind, *geom, placement]


def inventory(board):
    extras = Counter()
    groups = {}
    board_items = []
    for item in board.GetDrawings():
        if item.GetLayer() in LAYERS:
            if item.GetClass() == "PCB_SHAPE" and item.GetShape() == k.SHAPE_T_POLY and item.IsAnyFill():
                extras[LAYERS[item.GetLayer()]] += 1
            else:
                board_items.append(describe(item))
    groups["board"] = sorted(board_items, key=lambda x: json.dumps(x))
    for footprint in board.GetFootprints():
        items = [describe(item) for item in [*footprint.GraphicalItems(), *footprint.GetFields()]
                 if item.GetLayer() in LAYERS and (item.GetClass() != "PCB_FIELD" or item.IsVisible())]
        if items:
            groups[footprint.GetReference()] = sorted(items, key=lambda x: json.dumps(x))
    return groups, extras


def measure(pcb, report, *, base=False, dump=False):
    actual, extras = inventory(k.LoadBoard(str(pcb)))
    if dump:
        print("{")
        for i, (ref, items) in enumerate(sorted(actual.items())):
            print(f"  {json.dumps(ref)}: {json.dumps(items)}" + ("," if i+1 < len(actual) else ""))
        print("}")
        return
    expected = json.loads(FIXTURE.read_text())
    changed = [ref for ref in sorted(expected.keys() | actual.keys()) if expected.get(ref) != actual.get(ref)]
    if changed:
        raise SystemExit("functional legend inventory differs for: " + ", ".join(changed))
    if base and extras:
        raise SystemExit("functional base contains decorative polygons")
    if not base and any(not extras[side] for side in ("F", "B")):
        raise SystemExit("variant must contain decorative polygons on both sides")
    # Keep the canonical base report stable; staged variant reports also show counts.
    out = {f"{side}.Silkscreen": {"areas": extras[side]} for side in ("F", "B")}
    report.write_text(json.dumps({"layers": out, "pass": True}, indent=1) + "\n")
    print(f"Functional legend: {sum(map(len, actual.values()))} reviewed elements; decoration {dict(extras)}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", action="store_true")
    parser.add_argument("--dump-inventory", action="store_true", help="print a candidate fixture for human review")
    parser.add_argument("--pcb", type=Path, default=ROOT / f"{STEM}.kicad_pcb")
    parser.add_argument("--report", type=Path, default=ROOT / "reports" / "silk-clearance.json")
    args = parser.parse_args()
    measure(args.pcb, args.report, base=args.base, dump=args.dump_inventory)
