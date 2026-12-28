"""Source of D3_component.svg (component diagram of the API server). Run: python docs/pa2/tools/draw_component_svg.py

Hand-placed grid: routers on the left are on the same row as the service they call, so most relationships are
straight lines. The other calls between modules are listed in D_architecture.md, Section 3.
"""
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "diagrams" / "D3_component.svg"
W, H = 1470, 1050
parts = []


def row(i: int) -> int:
    return 120 + 52 * i


def box(x, y, w, h, cls, title, sub="", sub2="", tcls="t"):
    parts.append(f'<rect class="{cls}" x="{x}" y="{y}" width="{w}" height="{h}" rx="7"/>')
    cx = x + w / 2
    if sub2:
        ty = y + h / 2 - 9
    elif sub:
        ty = y + h / 2 - 3
    else:
        ty = y + h / 2 + 5
    parts.append(f'<text class="{tcls}" x="{cx}" y="{ty}" text-anchor="middle">{title}</text>')
    if sub:
        parts.append(f'<text class="s" x="{cx}" y="{ty + 15}" text-anchor="middle">{sub}</text>')
    if sub2:
        parts.append(f'<text class="s" x="{cx}" y="{ty + 29}" text-anchor="middle">{sub2}</text>')


def arrow(d, dashed=False):
    style = ' style="stroke-dasharray:4 3"' if dashed else ""
    parts.append(f'<path class="ar" d="{d}" marker-end="url(#ah)"{style}/>')


def label(x, y, *lines, anchor="middle", bg=False, rotate=None):
    w = max(len(s) for s in lines) * 5.6 + 6
    h = 12 * len(lines) + 3
    g_open = f'<g transform="rotate({rotate} {x} {y})">' if rotate is not None else ""
    g_close = "</g>" if rotate is not None else ""
    out = g_open
    if bg:
        bx = x - w / 2 if anchor == "middle" else (x if anchor == "start" else x - w)
        out += f'<rect class="lbg" x="{bx:.0f}" y="{y - 10}" width="{w:.0f}" height="{h}"/>'
    for i, s in enumerate(lines):
        out += f'<text class="l" x="{x}" y="{y + 12 * i}" text-anchor="{anchor}">{s}</text>'
    parts.append(out + g_close)


def cylinder(x, y, w, h, title, sub):
    rx, ry = w / 2, 10
    parts.append(f'<path class="store" d="M{x},{y} v{h} a{rx},{ry} 0 0 0 {w},0 v{-h}"/>')
    parts.append(f'<ellipse class="store" cx="{x + rx}" cy="{y}" rx="{rx}" ry="{ry}"/>')
    parts.append(f'<text class="t" x="{x + rx}" y="{y + 28}" text-anchor="middle">{title}</text>')
    parts.append(f'<text class="s" x="{x + rx}" y="{y + 43}" text-anchor="middle">{sub}</text>')


# ---- frame ---------------------------------------------------------------------------------
parts.append(f'<rect x="0" y="0" width="{W}" height="{H}" fill="#ffffff"/>')
parts.append('<text class="h1" x="20" y="30">D3. Component diagram of the API server</text>')
parts.append('<text class="sub" x="20" y="50">Notation: C4 model, level 3. Component names are the modules of backend/app: '
             'routers.x is routers/x.py, services.x is services/x.py.</text>')
parts.append('<rect class="api" x="225" y="62" width="940" height="900" rx="12"/>')
parts.append('<text class="b" x="240" y="80">API server [Container: Python, FastAPI, Uvicorn], backend/app</text>')

# groups
parts.append('<rect class="grp" x="235" y="88" width="200" height="710" rx="9"/>')
parts.append('<text class="g" x="245" y="104">API routers</text>')
parts.append('<rect class="grp" x="500" y="150" width="240" height="594" rx="9"/>')
parts.append('<text class="g" x="510" y="166">Domain services</text>')
parts.append('<rect class="grp" x="890" y="150" width="255" height="250" rx="9"/>')
parts.append('<text class="g" x="900" y="166">Automation</text>')

# ---- C1 routers ----------------------------------------------------------------------------
X1, W1 = 245, 180
routers = {0: ("routers.auth", "/api/auth, OIDC"), 1: ("routers.users", "staff, schools"),
           2: ("routers.years", "years, schedule import"), 3: ("routers.lessons", "lesson CRUD, poster"),
           4: ("routers.attendance", "sheet, QR check-in"), 7: ("routers.materials", "uploads, /ai endpoints"),
           9: ("routers.feedback", "reviews, replies"), 10: ("routers.analytics", "analytics, export"),
           11: ("routers.admin", "settings, emails"), 12: ("routers.notifications", "in-app list")}
for i, (n, s) in routers.items():
    box(X1, row(i), W1, 40, "router", n, s)

# ---- C2 domain services --------------------------------------------------------------------
X2, W2 = 510, 220
box(X2, row(1), W2, 40, "svc", "services.staff_directory", "staff import")
box(X2, row(2), W2, 40, "svc", "services.excel_io", "schedule and staff files")
box(X2, row(3), W2, 92, "svc", "services.lesson_logic", "statuses, deadlines, attendance,", "close_feedback")
box(X2, row(5), W2, 40, "svc", "services.poster", "PNG and PDF, QR (services.fonts)")
box(X2, row(9), W2, 40, "svc", "services.reports", "xlsx and pdf")
box(X2, row(10), W2, 40, "svc", "services.analytics", "aggregates by role scope")
box(X2, row(11), W2, 40, "svc", "services.app_settings", "deadline rules, policy")

# ---- C3 automation, AI, adapters -----------------------------------------------------------
X3, W3 = 900, 220
box(X3, 172, W3, 36, "svc", "services.scheduler", "APScheduler jobs")
box(X3, 232, W3, 36, "svc", "services.automation", "run_cycle")
box(X3, 292, W3, 36, "svc", "services.notify", "notifications, email outbox")
box(X3, 352, W3, 36, "svc", "services.email_backends", "console, SMTP, Graph")
parts.append(f'<rect class="ai" x="{X3}" y="{row(7)}" width="{W3}" height="82" rx="7"/>')
parts.append(f'<text class="t" x="{X3 + W3 / 2}" y="{row(7) + 18}" text-anchor="middle" style="fill:#78350f">services.ai</text>')
parts.append(f'<text class="sa" x="{X3 + W3 / 2}" y="{row(7) + 33}" text-anchor="middle">summarize_feedback, analyze_plan,</text>')
parts.append(f'<text class="sa" x="{X3 + W3 / 2}" y="{row(7) + 47}" text-anchor="middle">generate_invitation, fallback</text>')
parts.append(f'<rect x="{X3 + 50}" y="{row(7) + 57}" width="120" height="16" rx="8" fill="#d97706"/>')
parts.append(f'<text x="{X3 + W3 / 2}" y="{row(7) + 69}" text-anchor="middle" style="font-size:10px;font-weight:700;fill:#ffffff">RISKIEST PART, PoC</text>')
box(X3, row(9), W3, 40, "svc", "services.documents", "text of plans (docx, pdf)")
box(X3, row(10), W3, 40, "infra", "services.storage", "file I/O, size and type limits")

# ---- shared infrastructure -----------------------------------------------------------------
box(X1, 830, W1, 48, "infra", "deps", "session user, require_manager,", "require_analytics")
box(X2, 880, W2, 50, "infra", "app.db, app.models", "SQLAlchemy session and entities")

# ---- outside ---------------------------------------------------------------------------------
parts.append('<rect class="cont" x="15" y="360" width="140" height="60" rx="7"/>')
parts.append('<text class="tw" x="85" y="386" text-anchor="middle">Web app</text>')
parts.append('<text class="sw" x="85" y="401" text-anchor="middle">[Container]</text>')
X4, W4 = 1290, 165
box(X4, 114, W4, 44, "ext", "Microsoft Entra ID", "[External system]")
box(X4, 348, W4, 44, "ext", "Mail service", "[External system]")
box(X4, 503, W4, 44, "ext", "LLM provider", "[External system]")
cylinder(X4, 645, W4, 44, "File storage", "backend/storage")
cylinder(X4, 885, W4, 44, "Database", "SQLite by default")

# ---- relationships -------------------------------------------------------------------------
arrow("M155,390 H233"); label(195, 372, "REST calls", "[JSON, HTTPS]")
c1r = X1 + W1
arrow(f"M{c1r},136 H{X4 - 2}"); label(1228, 114, "OIDC login, callback", "[HTTPS]", bg=True)
for i, (a, b) in {1: ("imports", "staff"), 2: ("parses", "template"), 3: ("reschedule,", "annul, extend"),
                  4: ("registers,", "confirms"), 9: ("feedback", "PDF"), 10: ("computes", ""), 11: ("edits", "settings")}.items():
    y = row(i) + 20 + (0 if i != 4 else 0)
    arrow(f"M{c1r},{y} H{X2 - 2}")
    label(467, y - 17, a, b) if b else label(467, y - 6, a)
# scheduler, automation, notify, email backends
arrow("M1010,208 V230"); label(1016, 223, "every 5 min", anchor="start")
arrow("M1010,268 V290"); label(1016, 283, "reminders, notices", anchor="start")
arrow("M1010,328 V350"); label(1016, 343, "delivers", anchor="start")
arrow(f"M{X3 + W3},190 H1134 V310 H{X3 + W3 + 2}"); label(1134, 250, "every 1 min: process_outbox", bg=True, rotate=-90)
arrow(f"M{X3 + W3},370 H{X4 - 2}"); label(1228, 362, "SMTP or Graph API", bg=True)
# automation to the domain services, lesson_logic to ai (one crossing, at x=820)
arrow(f"M{X3},242 H765 V300 H{X2 + W2 + 2}"); label(828, 224, "deadlines, policy,", "review window", bg=True)
arrow(f"M{X3},258 H850 V400 H{X2 + W2 + 2}"); label(844, 290, "posters", "3 days", "before", anchor="end")
arrow(f"M{X2 + W2},345 H820 V450 H960 V{row(7) - 2}"); label(890, 432, "summary when the", "review window closes", bg=True)
# materials
arrow(f"M{c1r},{row(7) + 12} H{X3 - 2}"); label(620, row(7) + 6, "plan analysis, summary on request")
arrow(f"M{c1r},{row(7) + 32} H870 V{row(10) + 20} H{X3 - 2}"); label(600, row(7) + 46, "saves uploads")
# ai, storage, adapters
arrow(f"M930,{row(7) + 82} V{row(9) - 2}"); label(936, row(9) - 8, "extracts plan text", anchor="start")
arrow(f"M{X3 + W3},{row(7) + 41} H{X4 - 2}"); label(1228, row(7) + 22, "chat completions,", "JSON schema [HTTPS]", bg=True)
arrow(f"M{X3 + W3},{row(10) + 20} H{X4 - 2}"); label(1228, row(10) + 12, "file I/O", bg=True)
arrow("M335,798 V828"); label(342, 817, "checks role and scope", anchor="start")
arrow("M620,744 V878"); label(627, 805, "ORM [SQLAlchemy],", "used by all routers", "and services", anchor="start")
arrow(f"M{X2 + W2},905 H{X4 - 2}"); label(1228, 897, "SQL", bg=True)

# ---- legend --------------------------------------------------------------------------------
lg = [("router", "Router component"), ("svc", "Service component"), ("infra", "Shared infrastructure"),
      ("ai", "Riskiest part (PoC)"), ("ext", "External system"), ("cont", "Other container")]
x = 90
parts.append('<text class="b" x="20" y="1003">Legend</text>')
for cls, txt in lg:
    parts.append(f'<rect class="{cls}" x="{x}" y="990" width="30" height="18" rx="4"/>')
    parts.append(f'<text class="d" x="{x + 36}" y="1003">{txt}</text>')
    x += 36 + len(txt) * 6.6 + 24
parts.append(f'<path class="ar" d="M{x},999 H{x + 34}" marker-end="url(#ah)"/><text class="d" x="{x + 42}" y="1003">Relationship (label)</text>')
parts.append('<text class="s" x="20" y="1030">Calls that are not drawn (for example routers.years to services.lesson_logic, routers.feedback to services.notify) are listed in D_architecture.md, Section 3.</text>')

STYLE = """
text{font-family:Onest,"Segoe UI",Arial,sans-serif}
.h1{font-size:20px;font-weight:700;fill:#12344f}
.sub{font-size:12.5px;fill:#475569}
.api{fill:#f4f6f9;stroke:#12344f;stroke-width:1.5}
.grp{fill:#ffffff;fill-opacity:.55;stroke:#94a3b8;stroke-width:1;stroke-dasharray:4 3}
.g{font-size:11.5px;font-weight:700;fill:#475569}
.router{fill:#ffffff;stroke:#1e6e99;stroke-width:1.4}
.svc{fill:#eef6fb;stroke:#185a80;stroke-width:1.3}
.infra{fill:#d6eaf5;stroke:#12344f;stroke-width:1.3}
.ai{fill:#fef3c7;stroke:#d97706;stroke-width:2.6}
.ext{fill:#ffffff;stroke:#64748b;stroke-width:1.5;stroke-dasharray:6 4}
.cont{fill:#1e6e99;stroke:#12344f;stroke-width:1.5}
.store{fill:#ffffff;stroke:#12344f;stroke-width:1.5}
.t{font-size:12.5px;font-weight:700;fill:#12344f}
.tw{font-size:12.5px;font-weight:700;fill:#ffffff}
.s{font-size:10.5px;fill:#334155}
.sw{font-size:10.5px;fill:#dbeafe}
.sa{font-size:10.5px;fill:#78350f}
.b{font-size:13px;font-weight:700;fill:#12344f}
.d{font-size:11.5px;fill:#1f2937}
.l{font-size:10px;fill:#185a80;font-weight:600}
.lbg{fill:#ffffff}
.ar{stroke:#334155;stroke-width:1.4;fill:none}
"""
svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" '
       f'aria-label="D3. Component diagram of the OpenLesson API server, C4 model level 3">\n<defs>\n'
       '<marker id="ah" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
       '<path d="M0,0 L10,5 L0,10 z" fill="#334155"/></marker>\n'
       f'<style>{STYLE}</style>\n</defs>\n' + "\n".join(parts) + "\n</svg>\n")
OUT.write_text(svg, encoding="utf-8")
print(OUT)
