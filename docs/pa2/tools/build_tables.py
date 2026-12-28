"""Single source of the PA2 numbers: backlog, sprint plan, risk register and traceability.

Edit the data below and run (from the repository root):

    python docs/pa2/tools/build_tables.py

It rewrites B_backlog.md, C_risk_register.md, G_effort_sprint_plan.md, H_traceability.md and
backlog/pa2-backlog.csv, and stops with an error if a sprint exceeds a member's capacity, if the Must
items exceed the capacity, or if a requirement has no backlog item, component or test.
Only the Python standard library is used.
"""
from __future__ import annotations

import csv
import re
from pathlib import Path

PA2 = Path(__file__).resolve().parents[1]

# ---------- team and capacity (Sketch 6) -----------------------------------------------------

MEMBERS = {  # key: (full name, role, hours per week)
    "D": ("Dana Shokobalinova", "Project manager, research, QA", 10),
    "N": ("Nurdaulet Saparbekov", "Backend, architecture", 12),
    "A": ("Amina Sergazina", "Frontend, UI/UX", 10),
}
RESERVE = 0.15  # kept for the risks of the register
SPRINTS = [  # id, dates, weeks, course week, goal, milestone at the end
    ("S0", "21 Dec 2026 to 3 Jan 2027", 2, "W3 to W4", "PA2 package and the proof of concept of the AI service", "PA2 design review"),
    ("S1", "4 Jan to 10 Jan 2027", 1, "W5", "MVP demonstration with the PoC decision and the first security tests", "MTR"),
    ("S2", "11 Jan to 24 Jan 2027", 2, "W6 to W7", "Staging deployment, remaining MVP tests, preparation of the usability study and of RQ2", "PA3"),
    ("S3", "25 Jan to 7 Feb 2027", 2, "W8 to W9", "Usability study (RQ1) and RQ2 evaluation, fixes from the results", "PA4"),
    ("S4", "8 Feb to 14 Feb 2027", 1, "W10", "End-term report and preparation of the final defense", "ETR, then final defense (exam session 15 to 27 Feb 2027)"),
]

# ---------- rates and prices (sources in C_risk_register.md) ----------------------------------

WAGE_ICT = 851_076  # KZT per month, Information and communication, II quarter 2026, stat.gov.kz
HOURS_MONTH = 40 * 52 / 12  # 40-hour week, Labour Code of the Republic of Kazakhstan, art. 68
RATE = round(WAGE_ICT / HOURS_MONTH)  # KZT per hour
USD = 464.08  # KZT per USD, National Bank of Kazakhstan official rate for 23 Dec 2026
PRICE = {"gpt-4o-mini": (0.15, 0.60), "gpt-4o": (2.50, 10.00)}  # USD per 1M input and output tokens
TOKENS = (1008, 473)  # measured mean input and output tokens per summary, PoC 22 Dec 2026
TOKENS_KK = (1592, 650)  # measured for the Kazakh set
LESSONS_YEAR = 34  # lessons in the unified open lesson schedule 2026-2027 (docs/data)


def api_usd(model: str, calls: int, tokens=TOKENS) -> float:
    pin, pout = PRICE[model]
    return calls * (tokens[0] * pin + tokens[1] * pout) / 1_000_000


# ---------- requirements (A_SRS.md) and architecture components (D_architecture.md) ----------

REQS = {  # id: (short title, priority, components, tests)
    "FR-1": ("Sign-in with Entra ID (OIDC) and sign-out", "M", "routers.auth, LoginPage, Microsoft Entra ID", "TC-01, TC-02, TC-32"),
    "FR-2": ("Staff import, schools and departments", "M", "routers.users, services.staff_directory, services.excel_io, UsersPage", "TC-03, TC-04, TC-05, TC-33"),
    "FR-3": ("Schedule template and import", "M", "routers.years, services.excel_io, AdminSchedulePage", "TC-06, TC-07"),
    "FR-4": ("Schedule approval and deadlines", "M", "routers.years, services.lesson_logic, AdminSchedulePage", "TC-06, TC-23"),
    "FR-5": ("Browse schedule, public status only", "M", "routers.lessons, SchedulePage", "TC-08, TC-09, TC-10"),
    "FR-6": ("Upload plan and presentation", "M", "routers.materials, services.storage, File storage, LessonPage", "TC-11, TC-34, TC-40, TC-50"),
    "FR-7": ("Deadline reminders", "M", "services.scheduler, services.automation, services.notify", "TC-11"),
    "FR-8": ("Missed-deadline policy and decision", "M", "services.automation, services.lesson_logic, routers.lessons, ControlPage", "TC-12, TC-13, TC-14"),
    "FR-9": ("Deadline rules and settings, methodist keys", "S", "routers.admin, services.app_settings, SettingsPage", "TC-23, TC-35, TC-40, TC-49"),
    "FR-10": ("Invitation poster with QR code", "M", "services.poster, services.fonts, services.automation, services.notify", "TC-11, TC-12"),
    "FR-11": ("QR check-in", "S", "routers.attendance, CheckinPage", "TC-16"),
    "FR-12": ("Attendance sheet and confirmation", "M", "routers.attendance, LessonPage", "TC-15, TC-17"),
    "FR-13": ("Submit a review", "M", "routers.feedback, FeedbackFormPage", "TC-11, TC-17, TC-18"),
    "FR-14": ("Read reviews and reply", "M", "routers.feedback, services.reports, FeedbackListPage", "TC-11, TC-19, TC-20, TC-48"),
    "FR-15": ("Missing reviews and reminders", "S", "routers.feedback, services.automation, ControlPage", "TC-11, TC-37"),
    "FR-16": ("Edit review criteria", "S", "routers.feedback, SettingsPage", "TC-36"),
    "FR-17": ("Notifications in the user's language", "M", "services.notify, routers.notifications, routers.auth, NotificationsPage", "TC-21, TC-22"),
    "FR-18": ("Email outbox and resend", "S", "services.notify, services.email_backends, routers.admin, EmailsPage, Mail service", "TC-11, TC-38"),
    "FR-19": ("Analytics by role scope", "M", "routers.analytics, services.analytics, AnalyticsPage", "TC-07, TC-23, TC-39"),
    "FR-20": ("Report export xlsx and pdf", "S", "routers.analytics, services.reports", "TC-07, TC-39"),
    "FR-21": ("Room on the campus map", "C", "MapPage, CampusMap, routers.admin (locations)", "TC-44"),
    "FR-22": ("AI summary of reviews for the staff, with fallback", "M", "services.ai, routers.materials, routers.feedback, deps (can_view_as_staff), LLM provider", "TC-11, TC-25, TC-26, TC-27, TC-30, TC-47, TC-48"),
    "FR-23": ("AI analysis of the lesson plan", "S", "services.ai, services.documents, routers.materials", "TC-11"),
    "FR-24": ("AI draft of the invitation", "C", "services.ai, routers.lessons", "TC-24"),
    "NFR-1": ("Usability: 90% task success, SUS 70", "M", "Web app (all pages)", "TC-45"),
    "NFR-2": ("Role-based access, dean scope", "M", "deps (require_admin, require_manager, require_analytics), all routers", "TC-15, TC-23, TC-39, TC-40, TC-48, TC-50"),
    "NFR-3": ("No passwords, no dev login in production", "M", "app.main (startup check), app.config, routers.auth", "TC-41"),
    "NFR-4": ("Local LLM keeps reviews in the network", "M", "services.ai, LLM provider (Ollama)", "TC-28"),
    "NFR-5": ("Kazakh, Russian and English everywhere", "M", "i18n (frontend/src/i18n), app.i18n", "TC-21, TC-22, TC-42"),
    "NFR-6": ("p95 at most 2 s for 50 users", "S", "routers.lessons, app.db, Database", "TC-43"),
    "NFR-7": ("Repeatable scheduled jobs, email retries", "M", "services.automation, services.notify, app.models (sent_at markers)", "TC-11, TC-38"),
    "NFR-8": ("AI faithfulness: 0 invented points", "M", "services.ai", "TC-46, TC-47"),
}

# ---------- backlog: id, title, requirement ids, MoSCoW, sprint, hours per member, state ------

ITEMS = [
    ("PB-01", "Proof of concept of the AI summary (Sketch 4 experiment)", "FR-22 NFR-4 NFR-8", "Must", "S0", {"N": 6, "D": 2, "A": 2}, "Done, first run 22 Dec 2026"),
    ("PB-03", "Test that production refuses the dev login (TC-41)", "NFR-3", "Must", "S0", {"N": 1}, "To do"),
    ("PB-02", "AI summary after the PoC: team rating, prompt variant B decision, provider for Kazakh (ADR-2)", "FR-22 NFR-8", "Must", "S1", {"N": 4, "D": 2}, "To do"),
    ("PB-04", "Email outbox retry and resend test (TC-38)", "NFR-7 FR-18", "Must", "S1", {"N": 3}, "To do"),
    ("PB-05", "Schedule import: error list with row numbers on the screen", "FR-3 FR-4", "Must", "S1", {"A": 3}, "Partly done"),
    ("PB-06", "Schedule filters by school and date", "FR-5", "Must", "S1", {"A": 2}, "Partly done"),
    ("PB-07", "Missed-deadline policy: agree the default with the client and record it", "FR-7 FR-8", "Must", "S1", {"D": 2}, "To do"),
    ("PB-08", "Entra ID sign-in: mocked identity provider test (TC-32) and setup guide for AITU IT", "FR-1", "Must", "S2", {"N": 6}, "Partly done"),
    ("PB-09", "Schools and departments are admin-only (TC-33)", "FR-2", "Must", "S2", {"N": 2}, "To do"),
    ("PB-10", "Upload limits and progress test (TC-34)", "FR-6", "Must", "S2", {"D": 3, "A": 1}, "To do"),
    ("PB-11", "Poster email check in three mail clients (console backend)", "FR-10 NFR-7", "Must", "S2", {"A": 2}, "To do"),
    ("PB-12", "Attendance sheet walkthrough with a methodologist", "FR-12", "Must", "S2", {"A": 2}, "To do"),
    ("PB-13", "Access tests: dean scope (TC-39) and role matrix (TC-40)", "FR-19 FR-20 NFR-2", "Must", "S2", {"D": 7}, "In progress, matrix for 18 actions on 27 Dec 2026"),
    ("PB-14", "i18n key check in CI (TC-42), missing keys, Kazakh texts read by a native speaker", "NFR-5 FR-17", "Must", "S2", {"A": 4, "D": 2}, "To do"),
    ("PB-15", "Staging deployment: HTTPS, local LLM server, backups", "NFR-4 NFR-6", "Must", "S2", {"N": 8}, "To do"),
    ("PB-16", "Usability study UT-1: protocol, five tasks, consent form, recruit 6 staff", "NFR-1", "Must", "S2", {"A": 5, "D": 1}, "To do"),
    ("PB-17", "RQ2 data: 7 more synthetic review sets (10 with the PoC sets) and rating guide", "NFR-8", "Must", "S3", {"N": 4, "D": 1}, "To do"),
    ("PB-18", "Usability sessions with 6 staff, task success, time and SUS analysis", "NFR-1", "Must", "S3", {"A": 9, "D": 6, "N": 3}, "To do"),
    ("PB-19", "RQ2 evaluation: two models, two raters, agreement and usefulness", "NFR-8 FR-22", "Must", "S3", {"N": 6, "D": 5, "A": 5}, "To do"),
    ("PB-20", "Review form and reply fixes from the usability results", "FR-13 FR-14", "Must", "S3", {"N": 4}, "To do"),
    # Should and Could: taken from the reserve after the MTR only if no risk has used it
    ("PB-21", "Settings change moves the deadline (TC-35)", "FR-9", "Should", "stretch", {"N": 2}, "To do"),
    ("PB-22", "QR check-in on three phone models", "FR-11", "Should", "stretch", {"A": 2}, "Done in code, not checked on phones"),
    ("PB-23", "Feedback control lists missing reviews (TC-37)", "FR-15", "Should", "stretch", {"D": 2}, "To do"),
    ("PB-24", "Criteria edit keeps submitted scores (TC-36)", "FR-16", "Should", "stretch", {"D": 2}, "To do"),
    ("PB-25", "Email outbox screen: resend check", "FR-18", "Should", "stretch", {"A": 1}, "To do"),
    ("PB-26", "Report export reviewed with the client", "FR-20", "Should", "stretch", {"D": 2}, "To do"),
    ("PB-27", "Plan analysis checked on 5 real lesson plans", "FR-23", "Should", "stretch", {"N": 3}, "To do"),
    ("PB-28", "Load test LT-1 with 50 users (TC-43)", "NFR-6", "Should", "stretch", {"N": 6}, "To do"),
    ("PB-29", "Campus map check with 10 room codes (TC-44)", "FR-21", "Could", "stretch", {"A": 3}, "To do"),
    ("PB-30", "Invitation text prompt review", "FR-24", "Could", "stretch", {"D": 2}, "To do"),
    ("PB-31", "Native mobile apps", "W-1", "Won't", "none", {}, "Not planned"),
    ("PB-32", "Video recording of lessons", "W-2", "Won't", "none", {}, "Not planned"),
    ("PB-33", "Synchronisation with AITU Digital University", "W-3", "Won't", "none", {}, "Not planned"),
    ("PB-34", "AI decisions without a person", "W-4", "Won't", "none", {}, "Not planned"),
    ("PB-35", "Poster emails through the real Microsoft 365 tenant", "FR-10", "Won't", "none", {}, "Moved to the diploma pilot"),
]
COURSE = [  # course deliverables: no requirement id, priority Must for the course
    ("CW-1", "PA2 package A to I, report, slides and design review", "S0", {"D": 14, "N": 12, "A": 13}),
    ("CW-2", "MTR presentation and demonstration", "S1", {"D": 2, "N": 2, "A": 2}),
    ("CW-3", "PA3 report", "S2", {"D": 3, "N": 3, "A": 2}),
    ("CW-4", "PA4 report with the evaluation results", "S3", {"D": 4, "N": 2, "A": 2}),
    ("CW-5", "End-term report and slides", "S4", {"D": 5, "N": 6, "A": 5}),
    ("CW-6", "Final defense preparation and rehearsal", "S4", {"D": 2, "N": 3, "A": 2}),
] + [(f"CW-7.{i}", "Sprint planning and review", s[0], {"D": 1, "N": 1, "A": 1}) for i, s in enumerate(SPRINTS)]

# scope reduction made during planning (first estimate -> plan)
CUTS = [
    ("Usability sessions with 6 instead of 8 participants (RQ1 asks for 5 to 8)", "PB-18", 4),
    ("Poster emails through the real Microsoft 365 tenant moved to the diploma pilot (depends on R-3)", "PB-35", 3),
    ("Load test LT-1 (NFR-6) moved from Must to Should", "PB-28", 6),
    ("Settings test (FR-9) moved from Must to Should", "PB-21", 2),
]

# ---------- risks --------------------------------------------------------------------------

RISKS = [  # id, risk, category, cause, consequence, probability, hours, direct USD, cost note, owner, strategy, trigger, action
    ("R-2", "AI summaries in Kazakh are not reliable", "technical",
     "Kazakh is a low-resource language for the 7B local model qwen2.5:7b.",
     "Invented or distorted points, so SC3 and NFR-8 fail and the RQ2 result is negative.",
     0.70, 24, api_usd("gpt-4o", 90, TOKENS_KK),
     "24 h of prompt and evaluation rework, plus 90 Kazakh calls to gpt-4o for reruns",
     "N", "Mitigate",
     "Any invented point in a Kazakh summary in the team rating of the PoC. The pre-check of 22 Dec 2026 found invented points in Kazakh with the production prompt (1) and with prompt variant B (3), so the trigger is expected to fire.",
     "Sketch 4 fail action, per ADR-2: Kazakh reviews are not summarised by qwen2.5:7b. Test gpt-4o-mini on the same sets (PB-02, about 0.01 USD). If it passes and the client agrees to send Kazakh review texts to OpenAI, it becomes the provider for Kazakh. Otherwise a summary in Kazakh is the rule-based summary."),
    ("R-1", "Staff are not available for the usability sessions", "schedule",
     "Teachers and methodologists are busy with classes and exams, and the sessions are voluntary.",
     "The RQ1 study moves past Week 8, so PA4 has no usability data and NFR-1 cannot be checked.",
     0.40, 30, 0.0, "30 h of new recruitment, rescheduling and later analysis",
     "A", "Mitigate",
     "Fewer than 4 confirmed participants on 18 Jan 2027, one week before Sprint 3.",
     "Recruit through the Academic-Methodological Department and the dean offices, offer 30-minute remote sessions in Teams, invite methodologists of other schools. Keep the minimum of 5 participants."),
    ("R-4", "The client adds new reports or forms during the course", "scope",
     "The Academic-Methodological Department sees the demo at the MTR and asks for more.",
     "Must items slip, and the usability study or RQ2 runs late.",
     0.50, 20, 0.0, "20 h of unplanned work",
     "D", "Avoid",
     "A request that adds more than 4 h to a sprint.",
     "The request goes to the backlog as Should or Could. The Must list is frozen after the MTR. The supervisor approves any swap of a Must item."),
    ("R-3", "No access to the university Microsoft tenant", "dependency",
     "The AITU IT department has not registered the application in Microsoft Entra ID.",
     "Real sign-in and Microsoft 365 email cannot be tested, and staff cannot use the pilot.",
     0.50, 16, 0.0, "16 h for demo accounts, later integration and retesting",
     "D", "Mitigate",
     "No client ID of the registered application on 11 Jan 2027, start of Sprint 2.",
     "Escalate through the supervisor. Test sign-in with a mocked identity provider (TC-32) and keep the dev login on staging only."),
    ("R-9", "Usability results are below the target", "quality",
     "Screens designed by developers, first contact of real staff with the system.",
     "SUS below 70 or task success below 90%, so NFR-1 fails.",
     0.30, 16, 0.0, "16 h of redesign and a short retest with 3 users",
     "A", "Mitigate",
     "Pilot session with 1 participant in Sprint 2 shows a task that fails.",
     "Fix the failing task before Sprint 3, report the result honestly if the target is still missed."),
    ("R-6", "A team member is unavailable for a week", "people",
     "Illness, or exams and deadlines of other courses.",
     "Items of that member slip by one sprint.",
     0.30, 14, 0.0, "one week of the largest capacity (12 h) plus 2 h of re-planning",
     "D", "Accept, with mitigation",
     "A member reports less than half of the planned hours in a sprint review.",
     "Every Must item has a second person who knows it. The reserve covers the loss."),
    ("R-5", "The local LLM is too slow on a server without a GPU", "technical",
     "The university server may have no GPU. The PoC measured 17 to 34 s per summary on a laptop GPU (RTX 4050).",
     "Summaries exceed ai_timeout (120 s) and fall back to the rule-based summary.",
     0.40, 10, api_usd("gpt-4o-mini", 2 * LESSONS_YEAR),
     "10 h to configure and test the cloud provider and the consent text, plus gpt-4o-mini for 2 summaries per lesson of the year",
     "N", "Mitigate",
     "A summary on the staging server takes more than 60 s.",
     "Use the OpenAI provider for summaries after the consent of the client (ADR-2), or a smaller local model."),
    ("R-7", "Kazakh translations are incomplete or wrong", "quality",
     "Most texts were written in Russian first.",
     "Kazakh-speaking staff see mixed languages, NFR-5 fails.",
     0.30, 8, 0.0, "8 h of translation fixes and a native speaker review",
     "A", "Mitigate",
     "The i18n check (TC-42) reports missing keys, or a reviewer finds more than 10 wrong strings.",
     "Fix keys in CI, ask a Kazakh-speaking colleague to review the glossary (docs/i18n-glossary.md)."),
    ("R-8", "Personal data leaks", "legal",
     "The real staff export or real reviews reach the repository, a cloud LLM or recordings without consent.",
     "Breach of the Law on Personal Data and Their Protection, loss of trust of the client.",
     0.10, 12, 0.0, "12 h to purge the history, rotate secrets, notify the supervisor and rebuild synthetic data",
     "N", "Avoid",
     "A file from backend/data/private or a real name appears in a commit or a prompt log.",
     "Keep private data out of git (.gitignore), use synthetic data in tests and in the PoC, use the local LLM for real reviews."),
]


# ---------- calculations and checks ----------------------------------------------------------

def hours(h: dict) -> int:
    return sum(h.values())


def capacity(sprint) -> dict:
    weeks = sprint[2]
    return {m: round(MEMBERS[m][2] * weeks * (1 - RESERVE), 1) for m in MEMBERS}


def load(sprint_id: str) -> dict:
    out = {m: 0 for m in MEMBERS}
    for it in ITEMS:
        if it[4] == sprint_id and it[3] == "Must":
            for m, h in it[5].items():
                out[m] += h
    for cw in COURSE:
        if cw[2] == sprint_id:
            for m, h in cw[3].items():
                out[m] += h
    return out


def risk_cost(r) -> tuple[float, float, float]:
    labour = r[6] * RATE
    direct = r[7] * USD
    total = labour + direct
    return labour, direct, total


def check() -> None:
    for s in SPRINTS:
        cap, ld = capacity(s), load(s[0])
        for m in MEMBERS:
            assert ld[m] <= cap[m], f"{s[0]}: {MEMBERS[m][0]} has {ld[m]} h, capacity {cap[m]} h"
    covered = {r for it in ITEMS for r in it[2].split()}
    missing = [r for r in REQS if r not in covered]
    assert not missing, f"requirements without a backlog item: {missing}"
    for rid, (_, _, comp, tests) in REQS.items():
        assert comp and tests, f"{rid} has no component or test"
    owners = {r[9] for r in RISKS}
    assert len(owners) == len(MEMBERS), "every member owns at least one risk"


def kzt(x: float) -> str:
    return f"{x:,.0f}".replace(",", " ")


def md_table(head: list[str], rows: list[list]) -> str:
    lines = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    lines += ["| " + " | ".join(str(c) for c in row) + " |" for row in rows]
    return "\n".join(lines)


# ---------- documents ---------------------------------------------------------------------------

def must_total() -> tuple[int, int]:
    product = sum(hours(it[5]) for it in ITEMS if it[3] == "Must")
    course = sum(hours(cw[3]) for cw in COURSE)
    return product, course


def total_capacity() -> float:
    return round(sum(sum(capacity(s).values()) for s in SPRINTS), 1)


def backlog_md() -> str:
    order = {"Must": 0, "Should": 1, "Could": 2, "Won't": 3}
    sprint_order = {s[0]: i for i, s in enumerate(SPRINTS)}
    items = sorted(ITEMS, key=lambda it: (order[it[3]], sprint_order.get(it[4], 9), it[0]))
    rows = []
    for n, it in enumerate(items, 1):
        owner = ", ".join(f"{MEMBERS[m][0].split()[0]} {h}" for m, h in it[5].items()) or "none"
        rows.append([n, it[0], it[1], it[2].replace(" ", ", "), it[3], hours(it[5]), owner, it[4], it[6]])
    product, course = must_total()
    by_prio = {p: sum(hours(it[5]) for it in ITEMS if it[3] == p) for p in order}
    count = {p: sum(1 for it in ITEMS if it[3] == p) for p in order}
    cw_rows = [[cw[0], cw[1], cw[2], hours(cw[3]), ", ".join(f"{MEMBERS[m][0].split()[0]} {h}" for m, h in cw[3].items())] for cw in COURSE]
    return f"""# B. Product backlog

**Task board.** YouTrack, project of the team. The items below are imported with [backlog/youtrack_import.py](backlog/youtrack_import.py) from [backlog/pa2-backlog.csv](backlog/pa2-backlog.csv). The summary of every card starts with the item ID and the requirement IDs, for example `PB-08 [FR-1] ...`, the MoSCoW priority is a tag, and the estimate is the Estimation field.
**Source.** Generated by [tools/build_tables.py](tools/build_tables.py) from the same data as the sprint plan and the traceability table.

## 1. Rules
* Every requirement of [A_SRS.md](A_SRS.md) has at least one item that carries its ID (checked by the script).
* Priority is MoSCoW. The **Must** items are the MVP. Should and Could items are done only with hours left from the reserve after the MTR.
* Estimates are the hours still needed from 21 December 2026. Most features already run from the earlier increment of the project, so many estimates cover tests, checks with users and fixes, not new code. The state column shows this.
* Order: Must before Should before Could before Won't, and inside a priority by sprint.

## 2. Ordered backlog

{md_table(["Rank", "ID", "Item", "Requirements", "Priority", "Estimate, h", "Owner, h", "Sprint", "State"], rows)}

## 3. Summary

{md_table(["Priority", "Items", "Estimate, h"], [[p, count[p], by_prio[p]] for p in order])}

The MVP is the {count['Must']} Must items with {product} h. With the course deliverables below ({course} h) the Must work is {product + course} h, against a capacity of {total_capacity()} h after the 15% reserve (see [G_effort_sprint_plan.md](G_effort_sprint_plan.md)).

## 4. Course deliverables (planned in the same sprints)

{md_table(["ID", "Work", "Sprint", "Estimate, h", "Owner, h"], cw_rows)}
"""


def risk_md() -> str:
    ranked = sorted(RISKS, key=lambda r: -r[5] * risk_cost(r)[2])
    rows, calc = [], []
    for r in ranked:
        labour, direct, total = risk_cost(r)
        emv = r[5] * total
        rows.append([r[0], r[1], r[2], r[3], r[4], f"{r[5]:.0%}", f"{r[6]} h, {kzt(total)} KZT", MEMBERS[r[9]][0], r[10]])
        direct_txt = f" + {r[7]:.2f} USD × {USD} = {kzt(direct)}" if r[7] else ""
        calc.append([r[0], r[8], f"{r[6]} h × {kzt(RATE)} = {kzt(labour)}{direct_txt}", kzt(total), f"{r[5]:.2f}", kzt(emv)])
    total_emv = sum(r[5] * risk_cost(r)[2] for r in RISKS)
    exp_hours = sum(r[5] * r[6] for r in RISKS)
    reserve_h = round(sum(MEMBERS[m][2] for m in MEMBERS) * sum(s[2] for s in SPRINTS) * RESERVE)
    resp = [[r[0], MEMBERS[r[9]][0], r[10], r[11], r[12]] for r in ranked]
    top = ranked[:3]
    top_txt = "\n".join(
        f"### {r[0]}. {r[1]} (owner {MEMBERS[r[9]][0]})\n"
        f"* **Expected cost.** {r[5]:.0%} × {kzt(risk_cost(r)[2])} KZT = **{kzt(r[5] * risk_cost(r)[2])} KZT**.\n"
        f"* **Trigger.** {r[11]}\n* **Action.** {r[12]}\n"
        f"* **Check.** Reviewed by the owner at every sprint review, status in the YouTrack card of the risk.\n"
        for r in top)
    pin, pout = PRICE["gpt-4o"]
    return f"""# C. Risk register

**Source.** Expands the three risks of Sketch 3 (R-1, R-2, R-3). Numbers generated by [tools/build_tables.py](tools/build_tables.py).
**Scale.** Probability is the team's estimate for the rest of the course. Impact is the lost or extra work in hours, turned into money with one rate, plus any direct cost. The financial estimate is probability × cost impact.

## 1. Rates and prices with sources

| Rate or price | Value | Source |
|---|---|---|
| Labour rate | {kzt(WAGE_ICT)} KZT per month ÷ {HOURS_MONTH:.1f} h per month = **{kzt(RATE)} KZT per hour** | Average monthly nominal wage in "Information and communication", II quarter 2026, Bureau of National Statistics, stat.gov.kz, publication "Number and wages of employees in the Republic of Kazakhstan (II quarter of 2026)", 2 Sep 2026. Hours: 40-hour week of the Labour Code of the Republic of Kazakhstan (art. 68), 40 × 52 ÷ 12. Student time is valued at the market rate of the sector, so the costs are an upper estimate. |
| Exchange rate | 1 USD = {USD} KZT | National Bank of Kazakhstan, official rate for 23 Dec 2026, nationalbank.kz |
| gpt-4o-mini | {PRICE['gpt-4o-mini'][0]:.2f} USD per 1M input tokens, {PRICE['gpt-4o-mini'][1]:.2f} USD per 1M output tokens | OpenAI API pricing, developers.openai.com/api/docs/pricing, standard tier, accessed 22 Dec 2026 |
| gpt-4o | {pin:.2f} USD per 1M input tokens, {pout:.2f} USD per 1M output tokens | Same page |
| Tokens per summary | {TOKENS[0]} input and {TOKENS[1]} output on average, Kazakh set {TOKENS_KK[0]} and {TOKENS_KK[1]} | Measured in the PoC, [F_poc/results/2026-12-22](F_poc/results/2026-12-22/summary.csv) |
| Lessons per year | {LESSONS_YEAR} | Unified schedule of open lessons 2026-2027 of the client (`docs/data`) |

## 2. Register (ranked by expected cost)

{md_table(["ID", "Risk", "Category", "Cause", "Consequence", "Probability", "Impact", "Owner", "Strategy"], rows)}

## 3. Financial estimate: calculation

{md_table(["ID", "What the impact contains", "Cost impact, KZT", "Total, KZT", "Probability", "Probability × cost, KZT"], calc)}

**Total expected cost** of all risks: {kzt(total_emv)} KZT. The expected lost work is {exp_hours:.1f} h (sum of probability × hours), and the reserve in the plan is {reserve_h} h. The gap of {exp_hours - reserve_h:.0f} h is covered by the Should and Could items ({sum(hours(it[5]) for it in ITEMS if it[3] in ('Should', 'Could'))} h), which are dropped first when a risk occurs, and by the responses below, which lower the probability of R-2 and R-1.

**Observation.** The direct cloud cost is small in every case (under 1 USD), so money is not the reason to prefer the local LLM. The reason is privacy (NFR-4). This is used in ADR-2.

## 4. Responses for every risk

{md_table(["ID", "Owner", "Strategy", "Trigger", "Action"], resp)}

## 5. Response plans for the three most serious risks

{top_txt}
**Owners in the design review.** {", ".join(f"{MEMBERS[r[9]][0]} defends {r[0]}" for r in top)}.
"""


def plan_md() -> str:
    product, course = must_total()
    cap_total = total_capacity()
    first = product + course + sum(c[2] for c in CUTS)
    week_rows = [[MEMBERS[m][0], MEMBERS[m][1], MEMBERS[m][2], round(MEMBERS[m][2] * (1 - RESERVE), 1),
                  round(MEMBERS[m][2] * sum(s[2] for s in SPRINTS) * (1 - RESERVE), 1)] for m in MEMBERS]
    week_rows.append(["Team", "", sum(v[2] for v in MEMBERS.values()), round(sum(v[2] for v in MEMBERS.values()) * (1 - RESERVE), 1), cap_total])
    sprint_rows, detail = [], []
    for s in SPRINTS:
        cap, ld = capacity(s), load(s[0])
        its = [it for it in ITEMS if it[4] == s[0] and it[3] == "Must"] + [cw for cw in COURSE if cw[2] == s[0]]
        ids = ", ".join(x[0] for x in its)
        sprint_rows.append([s[0], s[1], s[4], ids, sum(ld.values()), round(sum(cap.values()), 1), s[5]])
        member_txt = ", ".join(f"{MEMBERS[m][0].split()[0]} {ld[m]} of {cap[m]} h" for m in MEMBERS)
        lines = "\n".join(
            f"| {x[0]} | {x[1]} | {x[2].replace(' ', ', ') if x[0].startswith('PB') else 'course'} | {hours(x[5] if x[0].startswith('PB') else x[3])} |"
            for x in its)
        detail.append(f"### {s[0]}, {s[1]} ({s[3]})\n**Goal.** {s[4]}.\n**Milestone.** {s[5]}.\n**Load.** {member_txt}.\n\n"
                      f"| Item | Work | Requirements | Estimate, h |\n|---|---|---|---|\n{lines}\n")
    stretch = [it for it in ITEMS if it[4] == "stretch"]
    cut_rows = [[c[0], c[1], c[2]] for c in CUTS]
    per_member = {m: sum(load(s[0])[m] for s in SPRINTS) for m in MEMBERS}
    pm_rows = [[MEMBERS[m][0], per_member[m], round(MEMBERS[m][2] * sum(s[2] for s in SPRINTS) * (1 - RESERVE), 1)] for m in MEMBERS]
    return f"""# G. Effort estimate and sprint plan

**Source.** Sketch 6 (available hours), the backlog [B_backlog.md](B_backlog.md) and the course calendar. Numbers generated by [tools/build_tables.py](tools/build_tables.py), which stops with an error if a member is planned above capacity.
**Dates.** Derived from the 2026-2027 trimester calendar: Week 1 is 7 to 13 Dec 2026, the midterm week (MTR, Week 5) is 4 to 9 Jan 2027, the end-term week (ETR, Week 10) is 8 to 13 Feb 2027, and the exam session is 15 to 27 Feb 2027. Holidays: 1 and 2 Jan, 7 Jan. The dates are checked against the LMS before submission, and the exact final defense date is added when the course announces it.

## 1. Available hours per member

{md_table(["Member", "Role", "Hours per week", "Plannable per week (85%)", "Plannable, weeks 3 to 10"], week_rows)}

8 weeks × 32 h = {sum(v[2] for v in MEMBERS.values()) * 8} h. The 15% reserve ({sum(v[2] for v in MEMBERS.values()) * 8 * RESERVE:.0f} h) stays for the risks of [C_risk_register.md](C_risk_register.md) and is not planned. Lectures and practice sessions are not counted. Work on the institutional pilot belongs to the diploma project.

## 2. Must items against capacity

| | Hours |
|---|---|
| First estimate of all Must work | {first} |
| Scope reduction (below) | -{sum(c[2] for c in CUTS)} |
| Must product items (MVP) | {product} |
| Course deliverables | {course} |
| **Must work in the plan** | **{product + course}** |
| **Capacity after the reserve** | **{cap_total}** |
| Free | {cap_total - product - course:.1f} |

The first estimate ({first} h) was above the capacity ({cap_total} h), so the scope was reduced before the plan was made:

{md_table(["Reduction", "Item", "Hours saved"], cut_rows)}

The reduced MVP is recorded for Section I.B of the report. Should and Could items ({sum(hours(it[5]) for it in stretch)} h) are not in the capacity. They are taken in the order of the backlog only from the reserve and only after the MTR, if no risk has used it.

## 3. Sprint plan

{md_table(["Sprint", "Dates", "Goal", "Items", "Estimate, h", "Capacity, h", "Milestone"], sprint_rows)}

{chr(10).join(detail)}
## 4. Planned effort per member

{md_table(["Member", "Planned Must hours", "Capacity, h"], pm_rows)}

## 5. Milestones

| Milestone | Date | Evidence |
|---|---|---|
| PA2 design review | Week 4, by 3 Jan 2027 | docs/pa2, report, 9 slides |
| MTR | Week 5, 4 to 9 Jan 2027 | MVP demo, PoC decision (PB-02) |
| PA3 | Week 6, 11 to 17 Jan 2027 | staging deployment, tests of Sprint 2 |
| Usability sessions | Weeks 8 to 9, 25 Jan to 7 Feb 2027 | UT-1 results (NFR-1, RQ1) |
| PA4 | Week 8, 25 to 31 Jan 2027 | evaluation results, RQ2 progress |
| ETR | Week 10, 8 to 13 Feb 2027 | end-term report |
| Final defense | exam session, 15 to 27 Feb 2027 (date to be announced) | final report and demo |

## 6. Tracking
Each sprint starts with planning (CW-7) and ends with a review. Actual hours are logged in the YouTrack cards (Spent time) and compared with these estimates in Section VIII of the later reports.
"""


def trace_md() -> str:
    items_by_req = {}
    for it in ITEMS:
        for r in it[2].split():
            items_by_req.setdefault(r, []).append(it[0])
    rows = [[rid, t[0], t[1], ", ".join(items_by_req.get(rid, [])), t[2], t[3]] for rid, t in REQS.items()]
    comps = {}
    for rid, t in REQS.items():
        for c in re.split(r",\s*(?![^()]*\))", t[2]):
            c = c.strip()
            comps.setdefault(c, []).append(rid)
    comp_rows = [[c, ", ".join(r)] for c, r in sorted(comps.items(), key=lambda x: x[0].lower())]
    return f"""# H. Traceability table

**Source.** [A_SRS.md](A_SRS.md) (requirements and tests), [B_backlog.md](B_backlog.md) (items), [D_architecture.md](D_architecture.md) (components). Generated by [tools/build_tables.py](tools/build_tables.py), which stops if a requirement has no item, component or test.
**Names.** Components use the module names of the code: `routers.x` is `backend/app/routers/x.py`, `services.x` is `backend/app/services/x.py`, pages are files in `frontend/src/pages`.

## 1. Requirement to item, component and test

{md_table(["Requirement", "Title", "Priority", "Backlog items", "Architecture components", "Test IDs"], rows)}

**Empty cells.** None. Every requirement has a backlog item, a component and a test. Tests with the status P (planned) in Section 5 of the SRS run in the sprint of their item.

## 2. Component to requirements (no component without a requirement)

{md_table(["Component", "Requirements"], comp_rows)}

Components of the diagrams that are infrastructure only: `app.db` (session for all routers) and `services.app_settings` serve the requirements of their callers (FR-4, FR-7 to FR-10).

## 3. Won't items
W-1 to W-4 (PB-31 to PB-34) have no component and no test because they are not built. PB-35 is a test that moves to the diploma pilot.
"""


def backlog_csv() -> None:
    out = PA2 / "backlog" / "pa2-backlog.csv"
    out.parent.mkdir(exist_ok=True)
    prio_map = {"Must": "Critical", "Should": "Major", "Could": "Normal", "Won't": "Minor"}
    sprint_dates = {s[0]: s[1] for s in SPRINTS}
    with open(out, "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["Summary", "Description", "Type", "Priority", "Tag", "Estimation", "Assignee", "Sprint", "State"])
        for it in ITEMS:
            owner = max(it[5], key=it[5].get) if it[5] else "D"
            help_txt = ", ".join(f"{MEMBERS[m][0]} {h} h" for m, h in it[5].items())
            desc = (f"Requirements: {it[2].replace(' ', ', ')}. Priority: {it[3]}. Estimate: {hours(it[5])} h ({help_txt or 'not planned'}). "
                    f"Sprint: {it[4]} {sprint_dates.get(it[4], '')}. State on 22 Dec 2026: {it[6]}. Source: docs/pa2/B_backlog.md")
            w.writerow([f"{it[0]} [{it[2].replace(' ', ', ')}] {it[1]}", desc, "Task" if it[3] != "Won't" else "Feature",
                        prio_map[it[3]], it[3], f"{hours(it[5])}h" if it[5] else "", MEMBERS[owner][0], it[4],
                        "Done" if it[6].startswith("Done,") else ("Won't fix" if it[3] == "Won't" else "Open")])
        for cw in COURSE:
            owner = max(cw[3], key=cw[3].get)
            w.writerow([f"{cw[0]} {cw[1]}", f"Course deliverable. Estimate {hours(cw[3])} h. Sprint {cw[2]}.", "Task", "Critical",
                        "Course", f"{hours(cw[3])}h", MEMBERS[owner][0], cw[2], "Open"])


def main() -> None:
    check()
    (PA2 / "B_backlog.md").write_text(backlog_md(), encoding="utf-8")
    (PA2 / "C_risk_register.md").write_text(risk_md(), encoding="utf-8")
    (PA2 / "G_effort_sprint_plan.md").write_text(plan_md(), encoding="utf-8")
    (PA2 / "H_traceability.md").write_text(trace_md(), encoding="utf-8")
    backlog_csv()
    product, course = must_total()
    print(f"rate {RATE} KZT/h, Must {product} + course {course} = {product + course} h, capacity {total_capacity()} h")
    for s in SPRINTS:
        print(s[0], load(s[0]), capacity(s))


if __name__ == "__main__":
    main()
