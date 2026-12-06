#!/usr/bin/env python3
"""Verify additional silk from the exported ZIP, before solder-mask clipping."""
from collections import Counter
from dataclasses import replace
import json
import sys
from zipfile import ZipFile

from gerbonara import ExcellonFile, GerberFile
from gerbonara.graphic_objects import Flash, Region
from shapely.geometry import Point, Polygon
from shapely.ops import unary_union

from build_variants import variant_outputs
from cam_geometry import copper_shape, outline_polygon
from check_gerber_silk import check as check_legend, MIN_EDGE
from check_silk import measure as check_inventory
from design import ROOT, STEM
from export_fab import NAME

sys.path.insert(0, str(ROOT.parent.parent / "silkscreen-patterns"))
from check_widths import plotted_widths

# Preserve the native 0.29 mm feature and 0.59 mm outer-edge gate; the general
# plotted 0.30 mm board-edge gate also applies at every routed window.
FEATURE_MIN, OUTER_MIN = 0.29, 0.59


def gerber(zip_, suffix):
    name = f"{STEM}-{suffix}"
    return GerberFile.from_string(zip_.read(name).decode(), filename=name)


def shape(obj):
    return copper_shape(obj if obj.polarity_dark else replace(obj, polarity_dark=True))


def positive(objects):
    # Read pre-clip ink. A later clear mask pass must not hide a violation
    # introduced in the positive decorative objects.
    return unary_union([shape(o) for o in objects if o.polarity_dark])


def key(obj):
    if isinstance(obj, Region):
        return ("region", obj.polarity_dark, shape(obj).normalize().wkb)
    # Aperture numbering can change when KiCad inserts the region aperture.
    return repr(replace(obj, aperture=replace(obj.aperture, original_number=None, _bounding_box=None)))


def decoration(reference, variant):
    pending = reference.copy()
    extra = []
    for obj in variant.objects:
        signature = key(obj)
        if pending[signature]:
            pending[signature] -= 1
        elif not obj.polarity_dark:
            raise SystemExit("variant changed clear silk objects")
        else:
            extra.append(obj)
    if any(pending.values()):
        raise SystemExit("variant lost or changed functional Gerber silk objects")
    if not extra:
        raise SystemExit("variant has no additional Gerber silk objects")
    return positive(extra)


def drill_hits(zip_):
    for kind in ("PTH", "NPTH"):
        name = f"{STEM}-{kind}.drl"
        file = ExcellonFile.from_string(zip_.read(name).decode(), filename=name, plated=kind == "PTH")
        for drill in file.objects:
            if not isinstance(drill, Flash):
                raise SystemExit(f"unsupported route in {name}")
            yield kind, (drill.x, drill.y, drill.aperture.diameter), Point(drill.x, drill.y).buffer(
                drill.aperture.diameter / 2, quad_segs=32)


def keepouts(ink, outline, mask, pads, drills, functional):
    outer = Polygon(outline.exterior)
    windows = unary_union([Polygon(r) for r in outline.interiors])
    distances = {
        "pads": ink.distance(pads),
        "mask openings": ink.distance(mask),
        "non-tented drills": ink.distance(drills),
        "functional silk": ink.distance(functional),
        "outer edge": ink.distance(outer.boundary) if outer.covers(ink) else 0,
        "routed windows": ink.distance(windows),
    }
    limits = {"outer edge": OUTER_MIN, "routed windows": MIN_EDGE}
    bad = [f"{name} {value:.6f} mm (min {limits.get(name, FEATURE_MIN):.2f})"
           for name, value in distances.items() if value < limits.get(name, FEATURE_MIN)]
    if not outline.covers(ink):
        bad.append("ink outside board or in routed window")
    return distances, bad


def check_plotted(directories, mode, native):
    failed = []
    with ZipFile(ROOT / "fab" / f"{NAME}-gerbers.zip") as base:
        outline = outline_polygon(gerber(base, "Edge_Cuts.gm1"))
        drills = list(drill_hits(base)) if mode == "gerber" else []
        vias = native["vias"]
        for side, silk_ext, mask_ext, copper_ext in (("F", "gto", "gts", "gtl"), ("B", "gbo", "gbs", "gbl")):
            suffix = f"{side}_Silkscreen.{silk_ext}"
            functional = gerber(base, suffix)
            reference = Counter(map(key, functional.objects))
            if mode == "gerber":
                functional_ink = positive(functional.objects)
                openings = gerber(base, f"{side}_Mask.{mask_ext}").objects
                if not openings or any(not obj.polarity_dark for obj in openings):
                    raise SystemExit(f"{side}: expected positive plotted mask opening geometry")
                mask = positive(openings)
                pads = positive(o for o in gerber(base, f"{side}_Cu.{copper_ext}").objects
                                if isinstance(o, Flash) and ".P" in o.attrs)
                bare_drills, tented_drills = [], []
                for kind, location, hole in drills:
                    # The Excellon writer rounds coordinates more coarsely
                    # than the PCB. Use the same registration bound as CAM.
                    is_via = kind == "PTH" and any(
                        max(abs(a - b) for a, b in zip(location, v)) <= 0.0006 for v in vias)
                    (tented_drills if is_via and mask.disjoint(hole) else bare_drills).append(hole)
                drill_geometry = unary_union(bare_drills)
            for directory in directories:
                name = directory.name
                with ZipFile(directory / f"{NAME}-{name}-gerbers.zip") as variant:
                    ink = decoration(reference, gerber(variant, suffix))
                if mode == "widths":
                    result = plotted_widths(ink, outline)
                    print(f"{name}/{side}: 0.30 mm local width: {result}", flush=True)
                    if any(r["isolated_subminimum"] or r["extended_subminimum"] for r in result.values()):
                        failed.append(f"{name}/{side}: decorative ink/gap below 0.30 mm local width")
                else:
                    distances, bad = keepouts(ink, outline, mask, pads, drill_geometry, functional_ink)
                    print(f"{name}/{side}: decorative clearance mm { {k: round(v, 4) for k,v in distances.items()} }; "
                          f"tented vias under decoration: {sum(ink.intersects(h) for h in tented_drills)}", flush=True)
                    if bad:
                        failed.append(f"{name}/{side}: plotted decorative keepout violation: " + "; ".join(bad))
    if failed:
        raise SystemExit("\n".join(failed))


def main(mode):
    directories = list(variant_outputs())
    if mode == "native":
        for directory in directories:
            check_inventory(directory / f"{STEM}.kicad_pcb", directory / "silk-clearance.json")
        return
    native = json.loads((ROOT / "build" / "native.json").read_text())
    check_plotted(directories, mode, native)
    if mode == "gerber":
        for directory in directories:
            with ZipFile(directory / f"{NAME}-{directory.name}-gerbers.zip") as variant:
                report = check_legend(None, native, load=lambda suffix: gerber(variant, suffix))
            (directory / "gerber-silk.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
            print(f"{directory.name}: Gerber silk: {json.dumps(report)}")
            if not report["passed"]:
                raise SystemExit(f"{directory.name}: Gerber silk failed")


if __name__ == "__main__":
    mode, = sys.argv[1:]
    if mode not in {"native", "gerber", "widths"}:
        raise SystemExit(f"invalid variant silk mode: {mode}")
    main(mode)
