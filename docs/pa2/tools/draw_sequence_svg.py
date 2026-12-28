"""Source of D4_sequence.svg (UML sequence diagram of the core scenario). Run: python docs/pa2/tools/draw_sequence_svg.py

The steps are a list below, so a change of the scenario is a change of one line. The layout is computed:
every message is one row, phases are shaded bands, alt fragments are frames.
"""
from html import escape
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "diagrams" / "D4_sequence.svg"

# key: (x, title, subtitle, is_actor)
P = {
    "M": (60, "Methodologist", "", True),
    "T": (165, "Teacher", "observed", True),
    "O": (270, "Observer", "colleague", True),
    "W": (390, "Web app", "[Container]", False),
    "R": (700, "API routers", "routers.*", False),
    "A": (895, "services.automation", "run_cycle, lesson_logic", False),
    "AI": (1060, "services.ai", "riskiest part, PoC", False),
    "DB": (1200, "Database", "[Container]", False),
    "MS": (1330, "Mail service", "[External]", False),
    "L": (1460, "LLM provider", "[External]", False),
}
W = 1530

STEPS = [
    ("phase", "1. Schedule import and approval (FR-3, FR-4)"),
    ("msg", "M", "W", "upload the filled Excel template"),
    ("msg", "W", "R", "POST /api/trimesters/{id}/import (routers.years)"),
    ("msg", "R", "DB", "insert draft lessons"),
    ("msg", "M", "W", "approve the trimester"),
    ("msg", "W", "R", "POST /api/trimesters/{id}/approve"),
    ("msg", "R", "DB", "status scheduled, materials_deadline set"),
    ("phase", "2. Materials and reminders (FR-6, FR-7, FR-8, FR-18)"),
    ("msg", "A", "DB", "run_cycle every 5 min: find the lessons due"),
    ("msg", "A", "DB", "pre_reminder (10 days) and reminder (7 days),|notification and email to the outbox"),
    ("msg", "A", "MS", "process_outbox every 1 min sends the emails"),
    ("msg", "T", "W", "upload the plan and the presentation"),
    ("msg", "W", "R", "POST /api/lessons/{id}/materials/{kind}|(routers.materials)"),
    ("msg", "R", "DB", "LessonMaterial stored, status materials_ready"),
    ("alt", "deadline passed without both files", 840, 1250),
    ("msg", "A", "DB", "apply annul_policy (auto, admin_confirm or grace)"),
    ("end",),
    ("phase", "3. Invitation (FR-10)"),
    ("self", "A", "3 days before: services.poster builds|the PNG and PDF poster with a QR code"),
    ("msg", "A", "MS", "poster email to the faculty list (once)"),
    ("phase", "4. Attendance (FR-11, FR-12)"),
    ("msg", "O", "W", "scan the QR code at the lesson"),
    ("msg", "W", "R", "POST /api/checkin/{token} (routers.attendance)"),
    ("msg", "R", "DB", "Attendance with source qr, waiting"),
    ("msg", "M", "W", "confirm the attendance list"),
    ("msg", "W", "R", "POST /api/lessons/{id}/attendance/confirm"),
    ("msg", "R", "DB", "observers confirmed, review forms opened"),
    ("phase", "5. Reviews and AI summary (FR-13, FR-22, NFR-8)"),
    ("msg", "O", "W", "fill the 8 scores and the comments"),
    ("msg", "W", "R", "POST /api/feedback/{id}/submit (routers.feedback)"),
    ("msg", "R", "DB", "Feedback submitted, notice to the teacher"),
    ("msg", "A", "DB", "review window closed: lesson_logic.close_feedback"),
    ("msg", "A", "AI", "summarize_feedback(lesson)|in the methodologist's language"),
    ("msg", "AI", "L", "chat completion with the FeedbackSummary JSON schema"),
    ("alt", "valid answer within ai_timeout (120 s)", 1000, 1505),
    ("reply", "L", "AI", "JSON summary"),
    ("msg", "AI", "DB", "AIAnalysis, provider local_llm or openai"),
    ("else", "error, timeout or invalid JSON"),
    ("self", "AI", "rule-based _local_feedback"),
    ("msg", "AI", "DB", "AIAnalysis, provider local, error text"),
    ("end",),
    ("msg", "A", "DB", "feedback_results notification and email to the teacher"),
    ("phase", "6. Results (FR-14, FR-22)"),
    ("msg", "T", "W", "open the lesson feedback"),
    ("msg", "W", "R", "GET /api/lessons/{id}/feedback"),
    ("msg", "R", "DB", "reviews and averages|(the AI summary is for the staff only)"),
    ("reply", "R", "W", "JSON"),
    ("reply", "W", "T", "feedback page"),
    ("msg", "T", "W", "reply to a reviewer"),
    ("msg", "W", "R", "POST /api/feedback/{id}/replies"),
    ("msg", "R", "DB", "FeedbackReply stored"),
]


def draw(P, STEPS, W, OUT, TITLE, SUBTITLE, N0=0, LEGEND_PHASE=True):
    """Lay out and write one sequence diagram. N0 is the number of the step before the first one drawn."""
    CHAR = 6.1  # average width of one character at 11.5px, used for label backgrounds
    HEAD_TOP, HEAD_H = 70, 58
    bands, tags, lifelines, frames, arrows, texts, numbers = [], [], [], [], [], [], []
    band_fill = ["#eef6fb", "#ffffff"]


    def label_lines(s: str) -> list[str]:
        return s.split("|")


    def text_block(x, y_last, lines, anchor, fill):
        """Label lines that end on baseline y_last, with a background in the colour of the band."""
        w = max(len(s) for s in lines) * CHAR + 8
        h = 14 * len(lines) + 2
        bx = {"middle": x - w / 2, "start": x - 4, "end": x - w + 4}[anchor]
        texts.append(f'<rect x="{bx:.0f}" y="{y_last - h + 4}" width="{w:.0f}" height="{h}" fill="{fill}"/>')
        for i, s in enumerate(lines):
            yy = y_last - 14 * (len(lines) - 1 - i)
            texts.append(f'<text class="m" x="{x}" y="{yy}" text-anchor="{anchor}">{escape(s)}</text>')


    def number(x, y, n):
        numbers.append(f'<circle cx="{x}" cy="{y}" r="8.5" fill="#12344f"/>'
                      f'<text class="n" x="{x}" y="{y + 3.5}" text-anchor="middle">{n}</text>')


    y = HEAD_TOP + HEAD_H + 16
    n = N0
    phase_i = -1
    phase_start = None
    alt_stack = []


    def close_phase(y_end):
        if phase_start is None:
            return
        y0, title, i = phase_start
        bands.append(f'<rect x="10" y="{y0}" width="{W - 20}" height="{y_end - y0}" fill="{band_fill[i % 2]}" stroke="#d6e2ec"/>')
        tags.append(f'<rect x="10" y="{y0}" width="{len(title) * 6.6 + 20:.0f}" height="22" fill="#12344f"/>')
        tags.append(f'<text class="ph" x="20" y="{y0 + 15}">{escape(title)}</text>')


    for step in STEPS:
        kind = step[0]
        if kind == "phase":
            close_phase(y + 6)
            y += 6
            phase_i += 1
            phase_start = (y, step[1], phase_i)
            y += 30
        elif kind in ("msg", "reply"):
            _, a, b, s = step
            lines = label_lines(s)
            fill = band_fill[phase_i % 2]
            y += 14 * len(lines) + 4
            xa, xb = P[a][0], P[b][0]
            n += 1
            direction = 1 if xb > xa else -1
            start = xa + direction * 9
            end = xb - direction * 2
            cls = "rp" if kind == "reply" else "ar"
            marker = "url(#open)" if kind == "reply" else "url(#ah)"
            arrows.append(f'<path class="{cls}" d="M{start},{y} H{end}" marker-end="{marker}"/>')
            number(xa, y, n)
            width = max(len(s) for s in lines) * CHAR + 8
            if width < abs(xb - xa) - 30:
                text_block((xa + xb) / 2, y - 6, lines, "middle", fill)
            elif direction > 0:
                text_block(xa + 16, y - 6, lines, "start", fill)
            else:
                text_block(xa - 16, y - 6, lines, "end", fill)
            y += 12
        elif kind == "self":
            _, a, s = step
            lines = label_lines(s)
            fill = band_fill[phase_i % 2]
            y += 8
            xa = P[a][0]
            n += 1
            arrows.append(f'<path class="ar" d="M{xa + 9},{y} H{xa + 40} V{y + 18} H{xa + 3}" marker-end="url(#ah)"/>')
            number(xa, y, n)
            text_block(xa + 48, y + 4 + 14 * (len(lines) - 1) // 2, lines, "start", fill)
            y += 18 + max(0, 14 * (len(lines) - 1) - 6) + 12
        elif kind == "alt":
            _, guard, x1, x2 = step
            y += 6
            alt_stack.append({"y0": y, "x1": x1, "x2": x2, "guards": [(y, guard)], "else": []})
            y += 30
        elif kind == "else":
            fr = alt_stack[-1]
            y += 6
            fr["else"].append(y)
            fr["guards"].append((y, step[1]))
            y += 26
        elif kind == "end":
            fr = alt_stack.pop()
            y += 8
            x1, x2, y0 = fr["x1"], fr["x2"], fr["y0"]
            frames.append(f'<rect class="fr" x="{x1}" y="{y0}" width="{x2 - x1}" height="{y - y0}"/>')
            frames.append(f'<path class="frt" d="M{x1},{y0} h34 v12 l-7,7 h-27 z"/>'
                          f'<text class="ft" x="{x1 + 6}" y="{y0 + 14}">alt</text>')
            for gy, g in fr["guards"]:
                frames.append(f'<text class="g" x="{x1 + 42}" y="{gy + 15}">[{escape(g)}]</text>')
            for ey in fr["else"]:
                frames.append(f'<line class="frd" x1="{x1}" y1="{ey}" x2="{x2}" y2="{ey}"/>')
            y += 4

    y += 14
    close_phase(y)
    FOOT_TOP = y + 14
    H_DIAG = FOOT_TOP + HEAD_H

    # participants, top and bottom, and lifelines
    heads = []
    for key, (x, title, sub, actor) in P.items():
        lifelines.append(f'<line class="life" x1="{x}" y1="{HEAD_TOP + HEAD_H}" x2="{x}" y2="{FOOT_TOP}"/>')
        for top in (HEAD_TOP, FOOT_TOP):
            if actor:
                cy = top + 8
                heads.append(f'<circle class="act" cx="{x}" cy="{cy}" r="7"/>'
                             f'<path class="act" d="M{x},{cy + 7} v14 M{x - 10},{cy + 12} h20 M{x},{cy + 21} l-8,10 M{x},{cy + 21} l8,10"/>')
                heads.append(f'<text class="pt" x="{x}" y="{top + 52}" text-anchor="middle">{title}</text>')
            else:
                w = max(len(title) * 7.4, len(sub) * 6.2) + 18
                cls = "pai" if key == "AI" else ("pext" if sub == "[External]" else "pbox")
                heads.append(f'<rect class="{cls}" x="{x - w / 2:.0f}" y="{top + 6}" width="{w:.0f}" height="{HEAD_H - 12}" rx="6"/>')
                heads.append(f'<text class="pt" x="{x}" y="{top + 26}" text-anchor="middle">{title}</text>')
                heads.append(f'<text class="ps" x="{x}" y="{top + 41}" text-anchor="middle">{escape(sub)}</text>')
            if actor and sub:
                pass

    # legend
    LY = H_DIAG + 30
    leg = [f'<text class="b" x="20" y="{LY + 4}">Legend</text>']
    lx = 95
    leg.append(f'<path class="ar" d="M{lx},{LY} H{lx + 40}" marker-end="url(#ah)"/><text class="d" x="{lx + 48}" y="{LY + 4}">Call or message</text>')
    lx += 160
    leg.append(f'<path class="rp" d="M{lx},{LY} H{lx + 40}" marker-end="url(#open)"/><text class="d" x="{lx + 48}" y="{LY + 4}">Reply</text>')
    lx += 105
    leg.append(f'<circle cx="{lx + 8}" cy="{LY}" r="8.5" fill="#12344f"/><text class="n" x="{lx + 8}" y="{LY + 3.5}" text-anchor="middle">7</text>'
               f'<text class="d" x="{lx + 24}" y="{LY + 4}">Step number</text>')
    lx += 125
    leg.append(f'<rect class="fr" x="{lx}" y="{LY - 10}" width="44" height="20"/><path class="frt" d="M{lx},{LY - 10} h22 v8 l-5,5 h-17 z"/>'
               f'<text class="d" x="{lx + 52}" y="{LY + 4}">alt fragment, [guard] and else branch</text>')
    lx += 300
    if LEGEND_PHASE:
        leg.append(f'<rect x="{lx}" y="{LY - 10}" width="44" height="20" fill="#12344f"/>'
                   f'<text class="d" x="{lx + 52}" y="{LY + 4}">Phase and the requirement IDs it covers (A_SRS.md)</text>')
    leg.append(f'<text class="s" x="20" y="{LY + 30}">Message names are the code names: HTTP paths of backend/app/routers, functions of backend/app/services, '
               f'classes of backend/app/models.py. The same flow is the core scenario of D2 and D3.</text>')
    H = LY + 50

    STYLE = """
    text{font-family:Onest,"Segoe UI",Arial,sans-serif}
    .h1{font-size:20px;font-weight:700;fill:#12344f}
    .sub{font-size:12.5px;fill:#475569}
    .ph{font-size:12px;font-weight:700;fill:#ffffff}
    .pbox{fill:#eef6fb;stroke:#185a80;stroke-width:1.4}
    .pai{fill:#fef3c7;stroke:#d97706;stroke-width:2.4}
    .pext{fill:#ffffff;stroke:#64748b;stroke-width:1.4;stroke-dasharray:6 4}
    .act{fill:#eef6fb;stroke:#12344f;stroke-width:1.6}
    .pt{font-size:12.5px;font-weight:700;fill:#12344f}
    .ps{font-size:10.5px;fill:#334155}
    .life{stroke:#94a3b8;stroke-width:1.2;stroke-dasharray:5 4}
    .m{font-size:11.5px;fill:#12344f}
    .n{font-size:9.5px;font-weight:700;fill:#ffffff}
    .ar{stroke:#334155;stroke-width:1.4;fill:none}
    .rp{stroke:#334155;stroke-width:1.3;fill:none;stroke-dasharray:5 4}
    .fr{fill:none;stroke:#185a80;stroke-width:1.3}
    .frt{fill:#d6eaf5;stroke:#185a80;stroke-width:1.1}
    .frd{stroke:#185a80;stroke-width:1.1;stroke-dasharray:6 4}
    .ft{font-size:11px;font-weight:700;fill:#12344f}
    .g{font-size:11px;font-style:italic;fill:#185a80}
    .b{font-size:13px;font-weight:700;fill:#12344f}
    .d{font-size:11.5px;fill:#1f2937}
    .s{font-size:11px;fill:#475569}
    """
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" '
           f'aria-label="D4. Sequence diagram of the core scenario, UML">\n<defs>\n'
           '<marker id="ah" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
           '<path d="M0,0 L10,5 L0,10 z" fill="#334155"/></marker>\n'
           '<marker id="open" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" orient="auto-start-reverse">'
           '<path d="M0,0 L10,5 L0,10" fill="none" stroke="#334155" stroke-width="1.5"/></marker>\n'
           f'<style>{STYLE}</style>\n</defs>\n'
           f'<rect x="0" y="0" width="{W}" height="{H}" fill="#ffffff"/>\n'
           f'<text class="h1" x="20" y="30">{escape(TITLE)}</text>\n'
           f'<text class="sub" x="20" y="50">{escape(SUBTITLE)}</text>\n'
           + "\n".join(bands + lifelines + tags + heads + frames + arrows + texts + numbers + leg) + "\n</svg>\n")
    OUT.write_text(svg, encoding="utf-8")
    print(OUT, f"{n - N0} steps, height {H}")


draw(P, STEPS, W, OUT,
     "D4. Sequence diagram of the core scenario: one open lesson from the schedule to the AI summary",
     "Notation: UML 2 sequence diagram. Lifelines are the containers and components of D2 and D3. "
     "Six phases, each with the requirement IDs it covers.")

# Extract for the report and the slides: phase 5 only, with the step numbers of D4
P5 = {k: (x, *P[k][1:]) for k, x in (("O", 55), ("W", 160), ("R", 380), ("A", 560), ("AI", 720), ("DB", 860), ("L", 985))}
STEPS5 = [
    ("phase", "5. Reviews and AI summary (FR-13, FR-22, NFR-8)"),
    ("msg", "O", "W", "fill the 8 scores|and the comments"),
    ("msg", "W", "R", "POST /api/feedback/{id}/submit|(routers.feedback)"),
    ("msg", "R", "DB", "Feedback submitted, notice to the teacher"),
    ("msg", "A", "DB", "review window closed:|lesson_logic.close_feedback"),
    ("msg", "A", "AI", "summarize_feedback(lesson)|in the methodologist's language"),
    ("msg", "AI", "L", "chat completion with the|FeedbackSummary JSON schema"),
    ("alt", "valid answer within ai_timeout (120 s)", 665, 1040),
    ("reply", "L", "AI", "JSON summary"),
    ("msg", "AI", "DB", "AIAnalysis, provider|local_llm or openai"),
    ("else", "error, timeout or invalid JSON"),
    ("self", "AI", "rule-based|_local_feedback"),
    ("msg", "AI", "DB", "AIAnalysis, provider|local, error text"),
    ("end",),
    ("msg", "A", "DB", "feedback_results notification|and email to the teacher"),
]
draw(P5, STEPS5, 1050, OUT.with_name("D4_sequence_phase5.svg"),
     "D4, phase 5. Reviews and the AI summary, with the fallback of the riskiest part",
     "Notation: UML 2 sequence diagram. Extract of D4 (steps 22 to 32). Full diagram: docs/pa2/diagrams/D4_sequence.svg",
     N0=21, LEGEND_PHASE=False)
