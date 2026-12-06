"""Screen thin ink and gaps at 20 pixels/mm (0.20 mm legacy, 0.30 mm overlays)."""
import argparse
import glob
import io
from pathlib import Path
import subprocess
import xml.etree.ElementTree as ET

import numpy as np
from PIL import Image

PX = 20  # px per mm (0.05 mm)
MAX_OVERLAY_THIN = 0.01  # raster allowance for rounded edges; physical keepouts are checked separately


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


def check(file, overlay):
    if overlay:
        width = float(ET.parse(file).getroot().get("width").removesuffix("mm"))
        png = subprocess.check_output(["rsvg-convert", "-b", "white", "-w", str(round(width * PX)), file])
    else:
        import cairosvg
        s = Path(file).read_text().replace(
            '<g clip-path', '<rect width="400" height="250" fill="#fff"/><g clip-path', 1)
        png = cairosvg.svg2png(bytestring=s.encode(), output_width=400 * PX)
    ink = np.asarray(Image.open(io.BytesIO(png)).convert("L")) < 128
    if not overlay:
        ink = ink[100:-100, 100:-100]
    gap = ~ink
    radius = 3 if overlay else 2
    thin_ink = (ink & ~opening(ink, radius)).sum() / max(1, ink.sum())
    thin_gap = (gap & ~opening(gap, radius)).sum() / max(1, gap.sum())
    print(f"{file}: ink {ink.mean()*100:.1f}%; thin ink {thin_ink*100:.3f}%; thin gap {thin_gap*100:.3f}%", flush=True)
    return not overlay or (ink.any() and max(thin_ink, thin_gap) <= MAX_OVERLAY_THIN)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--overlay", action="store_true", help="gate physical-size coupon overlays")
    parser.add_argument("patterns", nargs="+")
    args = parser.parse_args()
    files = sorted({file for pattern in args.patterns for file in glob.glob(pattern)})
    if not files:
        raise SystemExit("No SVG inputs for the width screen")
    if not all([check(file, args.overlay) for file in files]):
        raise SystemExit(f"Empty overlay or thin ink/gap exceeds {MAX_OVERLAY_THIN:.1%}")
