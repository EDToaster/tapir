#!/usr/bin/env python3
"""Export independently plotted decoration-only variants from the finished base board."""
import json
import re
import shutil
import subprocess
import sys

from gerbonara import GerberFile
import pcbnew as k

from cam_geometry import copper_shape
from design import ROOT, STEM
from export_fab import NAME, make_gerbers
from place_board import H, ORIGIN, RADIUS, W, WINDOW_DY, WINDOW_H, WINDOW_W, key_xy
from silk_pattern import apply

BUILD = ROOT / "build"
VARIANTS = BUILD / "variants"


def specs():
    variants = json.loads((ROOT / "tools" / "silk-variants.json").read_text())
    names = [spec["id"] for spec in variants]
    if not names or len(set(names)) != len(names) or not all(
        re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name) for name in names
    ):
        raise ValueError(f"Invalid or duplicate variant names: {names}")
    return variants


def variant_outputs():
    """Return config-ordered outputs; do not silently check a partial or stale build."""
    names = [spec["id"] for spec in specs()]
    found = {entry.name for entry in VARIANTS.iterdir()}
    if found != set(names):
        raise SystemExit(f"Variant outputs differ from config: missing {sorted(set(names)-found)}, extra {sorted(found-set(names))}")
    for name in names:
        directory = VARIANTS / name
        svgs = {f.name for f in directory.glob("*-decoration.svg") if f.is_file()}
        if svgs != {"F-decoration.svg", "B-decoration.svg"}:
            raise SystemExit(f"{name}: expected exactly two decoration SVGs, got {sorted(svgs)}")
        for path in (directory / f"{STEM}.kicad_pcb", directory / f"{NAME}-{name}-gerbers.zip",
                     directory / "board-top.png", directory / "board-bottom.png"):
            if not path.is_file():
                raise SystemExit(f"{name}: missing variant output {path.name}")
        expected = {f"{NAME}-{name}-gerbers.zip", "board-top.png", "board-bottom.png"}
        publishable = {p.name for p in directory.iterdir() if p.suffix in {".zip", ".png"}}
        if publishable != expected:
            raise SystemExit(f"{name}: unexpected publishable variant outputs: {sorted(publishable-expected)}")
        yield directory


def mask_boxes():
    result = {}
    for side, extension in (("F", "gts"), ("B", "gbs")):
        gerber = GerberFile.open(ROOT / "fab" / "gerbers" / f"{STEM}-{side}_Mask.{extension}")
        if not gerber.objects or any(not obj.polarity_dark for obj in gerber.objects):
            raise ValueError(f"{side}: expected positive geometry for the Gerber mask openings")
        result[side] = [copper_shape(obj).bounds for obj in gerber.objects]
    return result


def render_board(pcb, out):
    for side, layer, extra in (("top", "F", []), ("bottom", "B", ["--mirror"])):
        svg = BUILD / "render" / f"{side}.svg"
        svg.parent.mkdir(exist_ok=True)
        subprocess.run(["kicad-cli", "pcb", "export", "svg", "--mode-single", "--fit-page-to-board",
                        "--exclude-drawing-sheet", "--layers", f"{layer}.Cu,{layer}.Silkscreen,Edge.Cuts",
                        *extra, "-o", str(svg), str(pcb)], check=True)
        subprocess.run(["rsvg-convert", "-b", "white", "-w", "2200", str(svg),
                        "-o", str(out / f"board-{side}.png")], check=True)


def render_base():
    svg_dir = BUILD / "render"
    svg_dir.mkdir(exist_ok=True)
    subprocess.run(["kicad-cli", "sch", "export", "svg", "--exclude-drawing-sheet",
                    "--no-background-color", "-o", str(svg_dir), f"{STEM}.kicad_sch"], check=True)
    subprocess.run(["rsvg-convert", "-b", "white", "-w", "3000", str(svg_dir / f"{STEM}.svg"),
                    "-o", str(ROOT / "docs" / "schematic.png")], check=True)
    render_board(ROOT / f"{STEM}.kicad_pcb", ROOT / "docs")


def render_decoration(board, out):
    """Write the actual native ink paths in physical millimetres for the width screen."""
    for side, layer in (("F", k.F_SilkS), ("B", k.B_SilkS)):
        paths = []
        for drawing in board.GetDrawings():
            if drawing.GetLayer() != layer or drawing.GetClass() != "PCB_SHAPE" or drawing.GetShape() != k.SHAPE_T_POLY:
                continue
            poly = drawing.GetPolyShape()
            for i in range(poly.OutlineCount()):
                chain = poly.Outline(i)
                coords = [f"{k.ToMM(p.x)-ORIGIN[0]:.6f},{k.ToMM(p.y)-ORIGIN[1]:.6f}"
                          for p in (chain.CPoint(j) for j in range(chain.PointCount()))]
                paths.append(f'<path fill="black" fill-rule="evenodd" d="M{" L".join(coords)} Z"/>')
        (out / f"{side}-decoration.svg").write_text(
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}mm" height="{H}mm" viewBox="0 0 {W} {H}">\n'
            + "\n".join(paths) + "\n</svg>\n"
        )


def build():
    variants = specs()
    mask = mask_boxes()
    if VARIANTS.exists():
        shutil.rmtree(VARIANTS)
    VARIANTS.mkdir()
    windows = [(x, y + WINDOW_DY, WINDOW_W, WINDOW_H) for x, y in (key_xy(n) for n in range(1, 7))]
    for spec in variants:
        out = VARIANTS / spec["id"]
        out.mkdir()
        pcb = out / f"{STEM}.kicad_pcb"
        project = pcb.with_suffix(".kicad_pro")
        shutil.copy2(ROOT / project.name, project)
        board = k.LoadBoard(str(ROOT / pcb.name))
        ink = apply(board, ORIGIN, (W, H, RADIUS), spec, optical_windows=windows, mask_boxes=mask)
        print(f"{spec['id']}: {ink}", flush=True)
        if not k.SaveBoard(str(pcb), board, True):
            raise OSError(pcb)
        make_gerbers(pcb, out / "gerbers", out / f"{NAME}-{spec['id']}-gerbers.zip")
        render_board(pcb, out)
        render_decoration(board, out)


if __name__ == "__main__":
    if sys.argv[1:] == ["--render-base"]:
        render_base()
    elif not sys.argv[1:]:
        build()
    else:
        raise SystemExit("usage: build_variants.py [--render-base]")
