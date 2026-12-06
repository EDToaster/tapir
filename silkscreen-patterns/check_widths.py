"""Legacy SVG width diagnostic and geometric width gate for plotted overlays."""
import argparse
import glob
import io
from pathlib import Path

import numpy as np
from PIL import Image

PX = 20  # px per mm (0.05 mm)


def polygons(geometry):
    if geometry.is_empty:
        return
    if geometry.geom_type == "Polygon":
        yield geometry
    elif hasattr(geometry, "geoms"):
        for part in geometry.geoms:
            yield from polygons(part)


def plotted_widths(ink, board, minimum=0.30):
    """Open physical polygons with a minimum-diameter disc, then test each local residue.

    An isolated feature that cannot contain the disc fails. For connected features,
    a corner may round within one probe diameter; an extended sliver cannot borrow
    an area budget from the rest of the artwork. One micron covers chord/boolean noise.
    """
    import math

    def span(polygon):
        corners = list(polygon.minimum_rotated_rectangle.exterior.coords)
        return max(math.dist(a, b) for a, b in zip(corners, corners[1:]))

    result = {}
    for label, geometry in (("ink", ink), ("gap", board.difference(ink))):
        radius = minimum / 2
        core = geometry.buffer(-radius, quad_segs=24)
        opened = core.buffer(radius, quad_segs=24)
        residue = geometry.difference(opened.buffer(0.001, quad_segs=16))
        sizes = [span(p) for p in polygons(residue)]
        unprintable = sum(1 for p in polygons(geometry) if p.disjoint(core))
        result[label] = {
            "isolated_subminimum": unprintable,
            "longest_residue_mm": round(max(sizes, default=0), 6),
            "extended_subminimum": sum(s > minimum + 0.001 for s in sizes),
        }
    return result


def opening(bits, radius):
    a = np.pad(bits, 4)
    disk = [(y, x) for y in range(-radius, radius+1) for x in range(-radius, radius+1) if x*x + y*y <= radius**2]
    eroded = a.copy()
    for offset in disk:
        eroded &= np.roll(a, offset, axis=(0, 1))
    opened = eroded.copy()
    for offset in disk:
        opened |= np.roll(eroded, offset, axis=(0, 1))
    return opened[4:-4, 4:-4]


def check(file):
    import cairosvg
    s = Path(file).read_text().replace(
        '<g clip-path', '<rect width="400" height="250" fill="#fff"/><g clip-path', 1)
    png = cairosvg.svg2png(bytestring=s.encode(), output_width=400 * PX)
    ink = np.asarray(Image.open(io.BytesIO(png)).convert("L")) < 128
    ink = ink[100:-100, 100:-100]
    gap = ~ink
    radius = 2
    thin_ink = (ink & ~opening(ink, radius)).sum() / max(1, ink.sum())
    thin_gap = (gap & ~opening(gap, radius)).sum() / max(1, gap.sum())
    print(f"{file}: ink {ink.mean()*100:.1f}%; thin ink {thin_ink*100:.3f}%; thin gap {thin_gap*100:.3f}%", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("patterns", nargs="+")
    args = parser.parse_args()
    files = sorted({file for pattern in args.patterns for file in glob.glob(pattern)})
    if not files:
        raise SystemExit("No SVG inputs for the width screen")
    for file in files:
        check(file)
