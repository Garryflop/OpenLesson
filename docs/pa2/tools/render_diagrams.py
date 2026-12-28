"""Rebuild docs/pa2/diagrams: run the draw_*.py generators, then make a 2400 px PNG of every SVG.

    python docs/pa2/tools/render_diagrams.py [path to msedge.exe or chrome.exe]

D1, D3, D4 and D5 come from draw_context_svg.py, draw_component_svg.py, draw_sequence_svg.py and
draw_data_model_svg.py. D2_container.svg is written by hand. A Mermaid .mmd file in the folder is still rendered
(Mermaid 11 from the jsDelivr CDN), but PA2 uses none. The PNG is a screenshot by a headless Edge or Chrome.
Only the Python standard library is used. The palette follows DESIGN.md (navy #12344f, blue #1e6e99, amber for
the riskiest part).
"""
from __future__ import annotations

import html
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parents[1] / "diagrams"
BROWSER = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1].endswith(".exe") else r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
CONFIG = {
    "startOnLoad": True,
    "theme": "base",
    "securityLevel": "loose",
    "themeVariables": {
        "fontFamily": "Onest, Segoe UI, Arial, sans-serif",
        "fontSize": "15px",
        "primaryColor": "#eef6fb",
        "primaryTextColor": "#12344f",
        "primaryBorderColor": "#185a80",
        "lineColor": "#475569",
        "secondaryColor": "#d6eaf5",
        "tertiaryColor": "#ffffff",
        "clusterBkg": "#f4f6f9",
        "clusterBorder": "#94a3b8",
        "edgeLabelBackground": "#ffffff",
        "actorBkg": "#eef6fb",
        "actorBorder": "#185a80",
        "noteBkgColor": "#fef3c7",
        "noteBorderColor": "#d97706",
    },
    "flowchart": {"curve": "basis", "nodeSpacing": 28, "rankSpacing": 60, "htmlLabels": True, "padding": 10},
    "sequence": {"mirrorActors": False, "messageFontSize": 14, "noteFontSize": 13, "actorFontSize": 14},
    "er": {"layoutDirection": "TB", "minEntityWidth": 110, "fontSize": 13},
}
PAGE = """<!DOCTYPE html><html><head><meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=Onest:wght@400;600;700&display=swap" rel="stylesheet">
<style>body{{margin:0;background:#fff}} .mermaid{{font-family:Onest,Segoe UI,Arial,sans-serif}}</style>
<script type="module">
import mermaid from "https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.esm.min.mjs";
mermaid.initialize({config});
</script></head><body><pre class="mermaid">{source}</pre></body></html>"""
SHOT = """<!DOCTYPE html><html><head><meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=Onest:wght@400;600;700&display=swap" rel="stylesheet">
<style>html,body{{margin:0;background:#fff}} svg{{display:block;width:{w}px !important;max-width:none !important;height:auto}}</style>
</head><body>{svg}</body></html>"""


def browser(*args: str) -> str:
    # a fresh profile per call, so a call is never handed to a browser that is still closing
    with tempfile.TemporaryDirectory(prefix="pa2-render-") as profile:
        cmd = [BROWSER, "--headless=new", "--disable-gpu", f"--user-data-dir={profile}", "--virtual-time-budget=20000", *args]
        return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", timeout=180).stdout


def render(mmd: Path) -> None:
    source = "\n".join(line for line in mmd.read_text(encoding="utf-8").splitlines() if not line.startswith("%%"))
    with tempfile.TemporaryDirectory() as tmp:
        page = Path(tmp) / "page.html"
        page.write_text(PAGE.format(config=json.dumps(CONFIG), source=html.escape(source)), encoding="utf-8")
        dom = browser("--dump-dom", page.as_uri())
        m = re.search(r"<svg[^>]*id=\"mermaid[^\"]*\".*?</svg>", dom, re.S) or re.search(r"<svg.*?</svg>", dom, re.S)
        if not m:
            raise SystemExit(f"{mmd.name}: Mermaid produced no SVG (syntax error?)")
        svg = m.group(0)
        if "Syntax error" in svg:
            raise SystemExit(f"{mmd.name}: Mermaid syntax error")
        svg = svg.replace("<br>", "<br/>")
        if "xmlns=" not in svg[:200]:
            svg = svg.replace("<svg", '<svg xmlns="http://www.w3.org/2000/svg"', 1)
        (mmd.with_suffix(".svg")).write_text(svg, encoding="utf-8")
        vb = re.search(r'viewBox="([\d.\-]+) ([\d.\-]+) ([\d.]+) ([\d.]+)"', svg)
        vw, vh = float(vb.group(3)), float(vb.group(4))
        width = 2400 if vw > vh else 1700
        height = int(width * vh / vw) + 4
        shot = Path(tmp) / "shot.html"
        shot.write_text(SHOT.format(w=width, svg=svg), encoding="utf-8")
        png = mmd.resolve().with_suffix(".png")
        png.unlink(missing_ok=True)
        browser(f"--screenshot={png}", f"--window-size={width},{height}", "--hide-scrollbars", shot.as_uri())
        if not png.exists():
            raise SystemExit(f"{mmd.name}: the browser wrote no screenshot")
        print(f"{mmd.name}: {png.name} {width}x{height}")


def png_only(svg_file: Path) -> None:
    """Hand-drawn SVG (no .mmd source): make the PNG only."""
    svg = svg_file.read_text(encoding="utf-8")
    vb = re.search(r'viewBox="([\d.\-]+) ([\d.\-]+) ([\d.]+) ([\d.]+)"', svg)
    vw, vh = float(vb.group(3)), float(vb.group(4))
    width = 2400
    height = int(width * vh / vw) + 4
    with tempfile.TemporaryDirectory() as tmp:
        shot = Path(tmp) / "shot.html"
        shot.write_text(SHOT.format(w=width, svg=svg), encoding="utf-8")
        png = svg_file.resolve().with_suffix(".png")
        png.unlink(missing_ok=True)
        browser(f"--screenshot={png}", f"--window-size={width},{height}", "--hide-scrollbars", shot.as_uri())
        if not png.exists():
            raise SystemExit(f"{svg_file.name}: the browser wrote no screenshot")
        print(f"{svg_file.name}: {png.name} {width}x{height} (hand-drawn)")


if __name__ == "__main__":
    for gen in sorted(Path(__file__).resolve().parent.glob("draw_*.py")):
        subprocess.run([sys.executable, str(gen)], check=True)
    for f in sorted(HERE.glob("*.mmd")):
        render(f)
    for f in sorted(HERE.glob("*.svg")):
        if not f.with_suffix(".mmd").exists():
            png_only(f)
