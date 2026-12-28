"""Source of D1_context.svg (C4 system context diagram). Run: python docs/pa2/tools/draw_context_svg.py"""
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "diagrams" / "D1_context.svg"
W, H = 1440, 700
parts = []


def box(x, y, w, h, cls, title, *subs, tcls="t", scls="s"):
    parts.append(f'<rect class="{cls}" x="{x}" y="{y}" width="{w}" height="{h}" rx="9"/>')
    n = len(subs)
    ty = y + h / 2 - 8 * n + 4
    parts.append(f'<text class="{tcls}" x="{x + w / 2}" y="{ty}" text-anchor="middle">{title}</text>')
    for i, s in enumerate(subs):
        parts.append(f'<text class="{scls}" x="{x + w / 2}" y="{ty + 17 + 16 * i}" text-anchor="middle">{s}</text>')


def label(x, y, *lines, anchor="middle"):
    w = max(len(s) for s in lines) * 6.3 + 10
    h = 15 * len(lines) + 4
    bx = {"middle": x - w / 2, "start": x - 5, "end": x - w + 5}[anchor]
    parts.append(f'<rect class="lbg" x="{bx:.0f}" y="{y - 12}" width="{w:.0f}" height="{h}"/>')
    for i, s in enumerate(lines):
        parts.append(f'<text class="l" x="{x}" y="{y + 15 * i}" text-anchor="{anchor}">{s}</text>')


def arrow(d):
    parts.append(f'<path class="ar" d="{d}" marker-end="url(#ah)"/>')


parts.append(f'<rect x="0" y="0" width="{W}" height="{H}" fill="#ffffff"/>')
parts.append('<text class="h1" x="20" y="30">D1. System context diagram of OpenLesson</text>')
parts.append('<text class="sub" x="20" y="50">Notation: C4 model, level 1. Persons are the roles of the Role enum in '
             'backend/app/models.py. Labels name the purpose and the protocol of each relationship.</text>')

# persons
persons = [("Teacher", "[Person, role teacher]", "observed teacher and observer"),
           ("Methodologist", "[Person, role methodist]", "Academic-Methodological Department"),
           ("Administrator", "[Person, role admin]", "system administrator"),
           ("Dean", "[Person, role dean]", "dean or deputy dean of one school"),
           ("University leadership", "[Person, role leadership]", "rector's office, vice-rectors")]
py = [80, 186, 292, 398, 504]
for (t, s1, s2), y in zip(persons, py):
    box(20, y, 230, 86, "per", t, s1, s2)

# system
SX = 680
box(SX, 250, 230, 170, "sys", "OpenLesson", "[Software system]", "plans, monitors and analyses", "faculty open lessons",
    "in Kazakh, Russian, English", tcls="tw", scls="sw")

# external systems
EX = 1180
box(EX, 150, 240, 86, "ext", "Microsoft Entra ID", "[External system]", "university accounts, OIDC")
box(EX, 292, 240, 86, "ext", "Mail service", "[External system]", "Microsoft 365, SMTP or Graph")
box(EX, 434, 240, 86, "ext", "LLM provider", "[External system]", "OpenAI API or local Ollama")

# person relationships: the label sits on the straight part, the curve is in the band 540 to 640
links = [(123, 275, ("uploads materials, checks in,", "writes and reads reviews [HTTPS]")),
         (229, 305, ("imports and approves the schedule,", "sets deadlines, confirms attendance,", "reads AI summaries [HTTPS]")),
         (335, 335, ("manages staff, settings, criteria", "and the email outbox [HTTPS]")),
         (441, 365, ("views lessons and analytics", "of the own school [HTTPS]")),
         (547, 395, ("views and exports analytics", "of all schools [HTTPS]"))]
for y0, y1, lines in links:
    arrow(f"M250,{y0} H540 C600,{y0} 590,{y1} 640,{y1} H{SX - 2}")
    label(395, y0 - 9 - 15 * (len(lines) - 1), *lines)

# system relationships: the curve is in the band 910 to 970, the label on the straight part
for ys, ye, lines in ((290, 193, ("signs staff in", "[OIDC, HTTPS]")),
                      (335, 335, ("sends reminders, posters,", "notices [SMTP or Graph API]")),
                      (380, 477, ("asks for review summaries,", "plan analysis, invitation text", "[HTTPS, JSON]"))):
    arrow(f"M{SX + 230},{ys} H920 C960,{ys} 950,{ye} 990,{ye} H{EX - 2}")
    label(1085, ye - 9 - 15 * len(lines), *lines)

# legend
LY = 640
parts.append(f'<text class="b" x="20" y="{LY + 4}">Legend</text>')
x = 90
for cls, txt in (("per", "Person (role)"), ("sys", "Software system in scope"), ("ext", "External system")):
    parts.append(f'<rect class="{cls}" x="{x}" y="{LY - 9}" width="30" height="20" rx="4"/>')
    parts.append(f'<text class="d" x="{x + 36}" y="{LY + 4}">{txt}</text>')
    x += 36 + len(txt) * 6.8 + 28
parts.append(f'<path class="ar" d="M{x},{LY} H{x + 36}" marker-end="url(#ah)"/><text class="d" x="{x + 44}" y="{LY + 4}">Relationship: purpose [protocol]</text>')
parts.append('<text class="s2" x="20" y="675">D2 opens the OpenLesson box into its containers. Source: docs/pa2/tools/draw_context_svg.py</text>')

STYLE = """
text{font-family:Onest,"Segoe UI",Arial,sans-serif}
.h1{font-size:20px;font-weight:700;fill:#12344f}
.sub{font-size:12.5px;fill:#475569}
.per{fill:#eef6fb;stroke:#185a80;stroke-width:1.5}
.sys{fill:#12344f;stroke:#12344f;stroke-width:1.5}
.ext{fill:#ffffff;stroke:#64748b;stroke-width:1.5;stroke-dasharray:6 4}
.t{font-size:14px;font-weight:700;fill:#12344f}
.tw{font-size:16px;font-weight:700;fill:#ffffff}
.s{font-size:11.5px;fill:#334155}
.sw{font-size:12px;fill:#dbeafe}
.s2{font-size:11px;fill:#475569}
.b{font-size:13px;font-weight:700;fill:#12344f}
.d{font-size:12px;fill:#1f2937}
.l{font-size:11px;fill:#185a80;font-weight:600}
.lbg{fill:#ffffff}
.ar{stroke:#334155;stroke-width:1.5;fill:none}
"""
svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" '
       f'aria-label="D1. System context diagram of OpenLesson, C4 model level 1">\n<defs>\n'
       '<marker id="ah" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
       '<path d="M0,0 L10,5 L0,10 z" fill="#334155"/></marker>\n'
       f'<style>{STYLE}</style>\n</defs>\n' + "\n".join(parts) + "\n</svg>\n")
OUT.write_text(svg, encoding="utf-8")
print(OUT)
