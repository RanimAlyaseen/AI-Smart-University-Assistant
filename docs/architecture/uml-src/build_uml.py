"""Builds every UML diagram of SAD V0.1 from its editable source.
  sequences.py (+ seq_render.py)  -> uml/SD-0x-*.svg|png and src/puml/SD-0x-*.puml (PlantUML export)
  *.dot (Graphviz)                -> uml/<name>.svg|png
Requires Graphviz `dot`; PNG files are rendered from the SVGs with headless Chromium (svg2png.js, Playwright) when Node is available."""
import os, re, subprocess, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__))
# output: <release>/diagrams/uml when run from uml-src/, else the parent folder (original layout)
_rel = os.path.join(os.path.dirname(HERE), "diagrams", "uml")
OUT = _rel if os.path.isdir(_rel) else os.path.dirname(HERE)
sys.path.insert(0, HERE)
from sequences import SD

SVGS = []
def png_from_svg(svg, png):
    SVGS.append(svg)          # rendered in one batch by svg2png.js (headless Chromium via Playwright)

def slug(s): return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:48]

for sd in SD:
    name = f"{sd.sid}-{slug(sd.title.split('(')[0])}"
    svg = os.path.join(OUT, name + ".svg")
    open(svg, "w", encoding="utf-8").write(sd.render_svg())
    png_from_svg(svg, os.path.join(OUT, name + ".png"))
    open(os.path.join(HERE, "puml", name + ".puml"), "w", encoding="utf-8").write(sd.to_puml())
    print("sequence", name)
for f in sorted(os.listdir(HERE)):
    if f.endswith(".dot"):
        base = f[:-4]
        subprocess.run(["dot", "-Tsvg", os.path.join(HERE, f), "-o", os.path.join(OUT, base + ".svg")], check=True)
        SVGS.append(os.path.join(OUT, base + ".svg"))
        print("graphviz", base)
if shutil.which("node"):
    subprocess.run(["node", os.path.join(HERE, "svg2png.js")] + SVGS, check=True)
else:
    print("node/Playwright not found: SVG only (open the SVG files, or export PNG from a browser)")
