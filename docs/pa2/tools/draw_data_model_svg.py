"""Source of D5_data_model.svg (entity-relationship diagram of backend/app/models.py).
Run: python docs/pa2/tools/draw_data_model_svg.py

Class, table and column names are copied from backend/app/models.py. Columns that only record who did what and when
are left out (the legend lists the audit foreign keys). Relationships are drawn with orthogonal lines and crow's feet.
"""
from html import escape
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "diagrams" / "D5_data_model.svg"
W, H = 1550, 1360
HEAD, ROW = 26, 18
parts, lines_layer, labels = [], [], []
E = {}


def entity(key, x, y, w, table, rows, cls="ent"):
    h = HEAD + ROW * len(rows) + 4
    E[key] = (x, y, w, h)
    parts.append(f'<rect class="{cls}" x="{x}" y="{y}" width="{w}" height="{h}" rx="5"/>')
    parts.append(f'<path class="eh" d="M{x},{y + HEAD} V{y + 5} a5,5 0 0 1 5,-5 H{x + w - 5} a5,5 0 0 1 5,5 V{y + HEAD} Z"/>')
    parts.append(f'<text class="en" x="{x + 8}" y="{y + 17}">{key}</text>')
    parts.append(f'<text class="tn" x="{x + w - 8}" y="{y + 17}" text-anchor="end">{table}</text>')
    for i, (name, typ, k) in enumerate(rows):
        ry = y + HEAD + ROW * i
        if i:
            parts.append(f'<line class="sep" x1="{x}" y1="{ry}" x2="{x + w}" y2="{ry}"/>')
        cls_n = "cnk" if k == "PK" else "cn"
        parts.append(f'<text class="{cls_n}" x="{x + 8}" y="{ry + 13}">{escape(name)}</text>')
        parts.append(f'<text class="ct" x="{x + w * 0.64:.0f}" y="{ry + 13}">{typ}</text>')
        if k:
            parts.append(f'<text class="ck" x="{x + w - 8}" y="{ry + 13}" text-anchor="end">{k}</text>')


def marker(px, py, dx, dy, kind):
    """Crow's-foot end at (px, py); (dx, dy) points from the entity edge along the line."""
    nx, ny = -dy, dx
    out = []

    def bar(d):
        cx, cy = px + dx * d, py + dy * d
        out.append(f'<line class="rl" x1="{cx + nx * 6}" y1="{cy + ny * 6}" x2="{cx - nx * 6}" y2="{cy - ny * 6}"/>')

    def circle(d):
        out.append(f'<circle class="rc" cx="{px + dx * d}" cy="{py + dy * d}" r="4.5"/>')

    if kind == "one":
        bar(7); bar(12)
    elif kind == "zero_one":
        bar(7); circle(17)
    elif kind == "many0":
        tip_x, tip_y = px + dx * 12, py + dy * 12
        for s in (-7, 0, 7):
            out.append(f'<line class="rl" x1="{tip_x}" y1="{tip_y}" x2="{px + nx * s}" y2="{py + ny * s}"/>')
        circle(18)
    return out


def rel(points, a_kind, b_kind, dashed=False):
    d = "M" + " L".join(f"{x},{y}" for x, y in points)
    lines_layer.append(f'<path class="{"rd" if dashed else "rl"}" d="{d}" fill="none"/>')
    for (p, q, kind) in ((points[0], points[1], a_kind), (points[-1], points[-2], b_kind)):
        if kind:
            ln = ((q[0] - p[0]) ** 2 + (q[1] - p[1]) ** 2) ** 0.5
            lines_layer.extend(marker(p[0], p[1], (q[0] - p[0]) / ln, (q[1] - p[1]) / ln, kind))


def label(x, y, text, anchor="middle"):
    w = len(text) * 5.9 + 8
    bx = {"middle": x - w / 2, "start": x - 4, "end": x - w + 4}[anchor]
    labels.append(f'<rect class="lbg" x="{bx:.0f}" y="{y - 10}" width="{w:.0f}" height="14"/>'
                  f'<text class="rlab" x="{x}" y="{y}" text-anchor="{anchor}">{escape(text)}</text>')


# ---- entities ------------------------------------------------------------------------------
XL, XM, XC, XR = 20, 470, 860, 1290
entity("School", XL, 80, 230, "schools", [("id", "int", "PK"), ("name", "str", "UK"), ("short_name", "str", ""),
                                          ("name_kz", "str", ""), ("name_en", "str", "")])
entity("User", XL, 260, 230, "users", [("id", "int", "PK"), ("email", "str", "UK"), ("full_name", "str", ""),
                                       ("roles", "json", ""), ("language", "str", ""), ("department_id", "int", "FK"),
                                       ("managed_school_id", "int", "FK"), ("oidc_subject", "str", "")])
entity("Department", XM, 80, 220, "departments", [("id", "int", "PK"), ("name", "str", ""), ("school_id", "int", "FK")])
entity("Attendance", XM, 470, 220, "attendances", [("id", "int", "PK"), ("lesson_id", "int", "FK"), ("user_id", "int", "FK"),
                                                   ("source", "str", ""), ("status", "str", "")])
entity("Notification", XM, 620, 220, "notifications", [("id", "int", "PK"), ("user_id", "int", "FK"), ("lesson_id", "int", "FK"),
                                                       ("kind", "str", ""), ("read_at", "datetime", "")])
entity("EmailMessage", XM, 770, 220, "email_messages", [("id", "int", "PK"), ("to_user_id", "int", "FK"), ("lesson_id", "int", "FK"),
                                                        ("kind", "str", ""), ("status", "str", ""), ("attempts", "int", "")])
entity("Feedback", XM, 940, 220, "feedbacks", [("id", "int", "PK"), ("lesson_id", "int", "FK"), ("author_id", "int", "FK"),
                                               ("status", "str", ""), ("scores", "json", ""), ("strengths", "text", ""),
                                               ("improvements", "text", "")])
entity("FeedbackReply", XM, 1135, 220, "feedback_replies", [("id", "int", "PK"), ("feedback_id", "int", "FK"),
                                                            ("author_id", "int", "FK"), ("text", "text", "")])
entity("AcademicYear", XC, 80, 240, "academic_years", [("id", "int", "PK"), ("name", "str", "UK"), ("is_current", "bool", "")])
entity("Trimester", XC, 210, 240, "trimesters", [("id", "int", "PK"), ("year_id", "int", "FK"), ("number", "int", ""),
                                                 ("status", "str", ""), ("approved_by_id", "int", "FK")])
entity("OpenLesson", XC, 390, 240, "open_lessons", [("id", "int", "PK"), ("trimester_id", "int", "FK"), ("teacher_id", "int", "FK"),
                                                    ("department_id", "int", "FK"), ("location_id", "int", "FK"), ("topic", "str", ""),
                                                    ("date", "date", ""), ("status", "str", ""), ("materials_deadline", "datetime", ""),
                                                    ("qr_token", "str", "UK"), ("feedback_due_at", "datetime", ""),
                                                    ("poster_png", "str", "")], cls="hub")
entity("AIAnalysis", XC, 690, 240, "ai_analyses", [("id", "int", "PK"), ("lesson_id", "int", "FK"), ("kind", "str", ""),
                                                   ("provider", "str", ""), ("status", "str", ""), ("result", "json", "")], cls="ai")
entity("FeedbackCriterion", XC, 960, 240, "feedback_criteria", [("id", "int", "PK"), ("title", "str", ""), ("title_en", "str", ""),
                                                                ("title_kk", "str", ""), ("order", "int", ""), ("is_active", "bool", "")])
entity("Location", XR, 80, 240, "locations", [("id", "int", "PK"), ("code", "str", "UK"), ("building", "str", ""),
                                              ("floor", "int", ""), ("map_key", "str", "")])
entity("LessonMaterial", XR, 450, 240, "lesson_materials", [("id", "int", "PK"), ("lesson_id", "int", "FK"), ("kind", "str", ""),
                                                            ("size", "int", ""), ("on_time", "bool", "")])
entity("LessonEvent", XR, 600, 240, "lesson_events", [("id", "int", "PK"), ("lesson_id", "int", "FK"), ("kind", "str", ""),
                                                      ("message", "text", ""), ("actor_id", "int", "FK")])
entity("AppSetting", XR, 960, 240, "app_settings", [("key", "str", "PK"), ("value", "json", "")])
parts.append(f'<text class="note" x="{XR}" y="1046">Key-value settings read by services.app_settings:</text>')
parts.append(f'<text class="note" x="{XR}" y="1061">deadline rules, annul_policy, reminder days.</text>')
parts.append(f'<text class="note" x="{XR}" y="1076">No foreign keys.</text>')


def mid_y(key):
    x, y, w, h = E[key]
    return y + h / 2


# ---- relationships -------------------------------------------------------------------------
# left column and the top row
rel([(250, 120), (470, 120)], "zero_one", "many0"); label(360, 114, "has")
rel([(135, 200), (135, 260)], "zero_one", "many0"); label(141, 234, "dean manages", "start")
rel([(500, 164), (500, 330), (250, 330)], "zero_one", "many0"); label(375, 324, "employs")
rel([(690, 130), (830, 130), (830, 405), (860, 405)], "zero_one", "many0"); label(760, 124, "owns")
rel([(250, 420), (860, 420)], "one", "many0"); label(560, 414, "teaches")
rel([(980, 164), (980, 210)], "one", "many0"); label(986, 192, "has", "start")
rel([(980, 330), (980, 390)], "one", "many0"); label(986, 368, "schedules", "start")
rel([(1410, 200), (1410, 410), (1100, 410)], "zero_one", "many0"); label(1416, 300, "hosts", "start")
# user to the entities of the middle column (staircase lanes)
for lane, key, y, kind, text in ((235, "Attendance", 530, "one", "attends"), (205, "Notification", 680, "one", "receives"),
                                 (175, "EmailMessage", 830, "zero_one", "receives"), (145, "Feedback", 985, "one", "writes"),
                                 (115, "FeedbackReply", 1180, "one", "writes")):
    rel([(lane, 434), (lane, y), (470, y)], kind, "many0")
    label(400, y - 6, text)
# open lesson to the entities of the middle column
rel([(860, 530), (690, 530)], "one", "many0"); label(775, 524, "has")
for exit_y, lane, key, y, kind, text in ((560, 760, "Notification", 680, "zero_one", "triggers"),
                                         (585, 790, "EmailMessage", 830, "zero_one", "triggers"),
                                         (610, 820, "Feedback", 975, "one", "receives")):
    rel([(860, exit_y), (lane, exit_y), (lane, y), (690, y)], kind, "many0")
    label(lane - 8, y - 6, text, "end")
rel([(980, 636), (980, 690)], "one", "many0"); label(986, 668, "has AI results", "start")
rel([(580, 1096), (580, 1135)], "one", "many0"); label(586, 1120, "gets", "start")
rel([(860, 1060), (690, 1060)], None, None, dashed=True); label(775, 1054, "keys of scores")
labels.append('<text class="rlab" x="775" y="1074" text-anchor="middle">(JSON, no FK)</text>')
# open lesson to the right column
rel([(1100, 510), (1290, 510)], "one", "many0"); label(1195, 504, "has plan, presentation")
rel([(1100, 625), (1290, 625)], "one", "many0"); label(1195, 619, "logs")

# ---- title and legend ----------------------------------------------------------------------
head = ['<text class="h1" x="20" y="30">D5. Data model of OpenLesson</text>',
        '<text class="sub" x="20" y="50">Notation: entity-relationship diagram, crow\'s foot. Entity names are the SQLAlchemy classes of '
        'backend/app/models.py, with the table name on the right of each header.</text>']
LY = 1290
leg = [f'<text class="b" x="20" y="{LY + 4}">Legend</text>']
x = 95
for kinds, text in ((("one", "many0"), "exactly one to zero or many"), (("zero_one", "many0"), "zero or one to zero or many")):
    leg.append(f'<path class="rl" d="M{x},{LY} H{x + 70}"/>')
    leg.extend(marker(x, LY, 1, 0, kinds[0]))
    leg.extend(marker(x + 70, LY, -1, 0, kinds[1]))
    leg.append(f'<text class="d" x="{x + 80}" y="{LY + 4}">{text}</text>')
    x += 80 + len(text) * 6.6 + 30
leg.append(f'<path class="rd" d="M{x},{LY} H{x + 50}" fill="none"/><text class="d" x="{x + 58}" y="{LY + 4}">link without a foreign key</text>')
x += 58 + 26 * 6.6 + 30
leg.append(f'<text class="d" x="{x}" y="{LY + 4}">PK primary key, FK foreign key, UK unique</text>')
x += 290
leg.append(f'<rect class="hub" x="{x}" y="{LY - 9}" width="26" height="18" rx="3"/><text class="d" x="{x + 32}" y="{LY + 4}">central entity</text>')
x += 140
leg.append(f'<rect class="ai" x="{x}" y="{LY - 9}" width="26" height="18" rx="3"/><text class="d" x="{x + 32}" y="{LY + 4}">AI output (PoC)</text>')
leg.append(f'<text class="s" x="20" y="{LY + 30}">Values: User.roles admin, methodist, teacher, dean, leadership. User.language kk, ru, en. '
           'Attendance.source manual, qr. AIAnalysis.kind plan, feedback, invitation. AIAnalysis.provider openai, local_llm, local.</text>')
leg.append(f'<text class="s" x="20" y="{LY + 48}">Not drawn: audit foreign keys to User (Trimester.approved_by_id, OpenLesson.attendance_confirmed_by_id, '
           'LessonMaterial.uploaded_by_id, LessonEvent.actor_id, Attendance.registered_by_id and confirmed_by_id) and timestamp columns.</text>')

STYLE = """
text{font-family:Onest,"Segoe UI",Arial,sans-serif}
.h1{font-size:20px;font-weight:700;fill:#12344f}
.sub{font-size:12.5px;fill:#475569}
.ent{fill:#ffffff;stroke:#185a80;stroke-width:1.3}
.hub{fill:#ffffff;stroke:#12344f;stroke-width:2.4}
.ai{fill:#fffbeb;stroke:#d97706;stroke-width:2.2}
.eh{fill:#d6eaf5}
.en{font-size:12.5px;font-weight:700;fill:#12344f}
.tn{font-size:10px;fill:#475569;font-style:italic}
.sep{stroke:#e2e8f0;stroke-width:1}
.cn{font-size:11px;fill:#1f2937}
.cnk{font-size:11px;fill:#12344f;font-weight:700;text-decoration:underline}
.ct{font-size:10.5px;fill:#64748b}
.ck{font-size:10px;font-weight:700;fill:#1e6e99}
.rl{stroke:#334155;stroke-width:1.3;fill:none}
.rd{stroke:#334155;stroke-width:1.3;stroke-dasharray:6 4}
.rc{fill:#ffffff;stroke:#334155;stroke-width:1.3}
.rlab{font-size:10.5px;fill:#185a80;font-weight:600}
.lbg{fill:#ffffff}
.note{font-size:10.5px;fill:#475569}
.b{font-size:13px;font-weight:700;fill:#12344f}
.d{font-size:11.5px;fill:#1f2937}
.s{font-size:11px;fill:#475569}
"""
svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" '
       f'aria-label="D5. Data model of OpenLesson, entity-relationship diagram">\n<defs><style>{STYLE}</style></defs>\n'
       f'<rect x="0" y="0" width="{W}" height="{H}" fill="#ffffff"/>\n'
       + "\n".join(head + lines_layer + parts + labels + leg) + "\n</svg>\n")
OUT.write_text(svg, encoding="utf-8")
print(OUT)
