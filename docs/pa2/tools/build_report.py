"""Fill the course report template (IEEE style) with the PA2 summaries.

    backend/.venv/Scripts/python docs/pa2/tools/build_report.py
    powershell -File docs/pa2/tools/docx_to_pdf.ps1 docs/pa2/report/OpenLesson_PA2_Report.docx

Input: docs/pa2/report/template_ieee_report.docx (the course template, unchanged). Output:
docs/pa2/report/OpenLesson_PA2_Report.docx. Needs python-docx (in backend/.venv). The template formatting is kept:
every new paragraph copies the paragraph properties of the template paragraph it replaces, without the grey italic
of the instructions. Wide tables and figures span both columns through continuous section breaks.
"""
import copy
import re
from pathlib import Path

import docx
from docx.oxml.ns import qn
from docx.shared import Cm
from lxml import etree

PA2 = Path(__file__).resolve().parents[1]
TEMPLATE = PA2 / "report" / "template_ieee_report.docx"
OUT = PA2 / "report" / "OpenLesson_PA2_Report.docx"
DIAG = PA2 / "diagrams"

doc = docx.Document(str(TEMPLATE))
body = doc.element.body
EL = list(body.iterchildren())
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"

# template elements used as patterns
P_TITLE, P_AUTHORS, P_META, P_ABSTRACT, P_TERMS = EL[0], EL[1], EL[4], EL[6], EL[7]
P_BODY, P_H2, P_RQ = EL[9], EL[10], EL[15]
P_CAP_NUM, P_CAP_TITLE, TBL_PATTERN = EL[19], EL[20], EL[21]
P_FIG_CAPTION, P_REF = EL[29], EL[55]
SECT_ONE_COL = EL[5].find(f"{W}pPr/{W}sectPr")
SECT_TWO_COL = body.find(f"{W}sectPr")


def clean_rpr(rpr, keep_italic=False):
    """Remove the grey colour, and unless keep_italic the italic, of the instructions from a run property element."""
    if rpr is None:
        return
    for tag in ("color",) if keep_italic else ("i", "iCs", "color"):
        for el in rpr.findall(f"{W}{tag}"):
            rpr.remove(el)


def make_par(pattern, text, size=None, keep_italic=False):
    """New paragraph with the paragraph properties of pattern. Markup in text: **bold**, *italic*."""
    p = etree.SubElement(etree.Element("dummy"), f"{W}p")
    ppr = pattern.find(f"{W}pPr")
    if ppr is not None:
        p.append(copy.deepcopy(ppr))
    base_rpr = pattern.find(f".//{W}r/{W}rPr")
    for part in re.split(r"(\*\*[^*]+\*\*|\*[^*]+\*)", text):
        if not part:
            continue
        r = etree.SubElement(p, f"{W}r")
        rpr = copy.deepcopy(base_rpr) if base_rpr is not None else etree.Element(f"{W}rPr")
        clean_rpr(rpr, keep_italic)
        if size:
            for tag in ("sz", "szCs"):
                for el in rpr.findall(f"{W}{tag}"):
                    rpr.remove(el)
                etree.SubElement(rpr, f"{W}{tag}").set(f"{W}val", str(size))
        if part.startswith("**"):
            etree.SubElement(rpr, f"{W}b")
            part = part[2:-2]
        elif part.startswith("*"):
            etree.SubElement(rpr, f"{W}i")
            part = part[1:-1]
        _order_rpr(rpr)
        r.append(rpr)
        t = etree.SubElement(r, f"{W}t")
        t.text = soft(part)
        t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    return p


def soft(s):
    """Zero-width break points after / _ . inside long tokens (paths, URLs, code names), so justified lines do not stretch."""
    return re.sub(r"\S{19,}", lambda m: re.sub(r"([/_.])(?=\w)", "\\1\u200b", m.group(0)), s)


RPR_ORDER = ["rStyle", "rFonts", "b", "bCs", "i", "iCs", "caps", "smallCaps", "strike", "color", "sz", "szCs", "u", "vertAlign"]


def _order_rpr(rpr):
    kids = list(rpr)
    kids.sort(key=lambda e: RPR_ORDER.index(e.tag.replace(W, "")) if e.tag.replace(W, "") in RPR_ORDER else 99)
    for k in kids:
        rpr.remove(k)
        rpr.append(k)


def body_par(text):
    return make_par(P_BODY, text)


def h2(text):
    return make_par(P_H2, text, keep_italic=True)


def caption(num, title):
    return [make_par(P_CAP_NUM, f"TABLE {num}", keep_italic=True), make_par(P_CAP_TITLE, title, keep_italic=True)]


def table(widths, header, rows, size=15):
    """Table with the borders and cell margins of the template table."""
    tbl = etree.Element(f"{W}tbl")
    tblpr = copy.deepcopy(TBL_PATTERN.find(f"{W}tblPr"))
    tblpr.find(f"{W}tblW").set(f"{W}w", str(sum(widths)))
    tbl.append(tblpr)
    grid = etree.SubElement(tbl, f"{W}tblGrid")
    for w in widths:
        etree.SubElement(grid, f"{W}gridCol").set(f"{W}w", str(w))
    pattern_tr = TBL_PATTERN.find(f"{W}tr")
    pattern_tcpr = pattern_tr.find(f"{W}tc/{W}tcPr")
    for ri, cells in enumerate([header] + rows):
        tr = etree.SubElement(tbl, f"{W}tr")
        trpr = etree.SubElement(tr, f"{W}trPr")
        etree.SubElement(trpr, f"{W}cantSplit")
        if ri == 0:
            etree.SubElement(trpr, f"{W}tblHeader")
        for w, text in zip(widths, cells):
            tc = etree.SubElement(tr, f"{W}tc")
            tcpr = copy.deepcopy(pattern_tcpr)
            tcpr.find(f"{W}tcW").set(f"{W}w", str(w))
            va = tcpr.find(f"{W}vAlign")
            if va is not None and ri > 0:
                va.set(f"{W}val", "top")
            tc.append(tcpr)
            for line in str(text).split("\n"):
                p = etree.SubElement(tc, f"{W}p")
                ppr = etree.SubElement(p, f"{W}pPr")
                if ri == 0:
                    etree.SubElement(ppr, f"{W}keepNext")
                etree.SubElement(ppr, f"{W}jc").set(f"{W}val", "center" if ri == 0 else "left")
                for part in re.split(r"(\*\*[^*]+\*\*)", line):
                    if not part:
                        continue
                    r = etree.SubElement(p, f"{W}r")
                    rpr = etree.SubElement(r, f"{W}rPr")
                    if ri == 0 or part.startswith("**"):
                        etree.SubElement(rpr, f"{W}b")
                        part = part.strip("*")
                    etree.SubElement(rpr, f"{W}sz").set(f"{W}val", str(size))
                    etree.SubElement(rpr, f"{W}szCs").set(f"{W}val", str(size))
                    t = etree.SubElement(r, f"{W}t")
                    t.text = soft(part)
                    t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    return tbl


def spacer():
    p = etree.Element(f"{W}p")
    ppr = etree.SubElement(p, f"{W}pPr")
    etree.SubElement(ppr, f"{W}spacing").set(f"{W}after", "60")
    return p


def section_break(sect):
    """Empty paragraph that ends a section with the properties of sect, starting the next one on the same page."""
    p = etree.Element(f"{W}p")
    ppr = etree.SubElement(p, f"{W}pPr")
    s = copy.deepcopy(sect)
    if s.find(f"{W}type") is None:
        t = etree.Element(f"{W}type")
        t.set(f"{W}val", "continuous")
        s.insert(1, t)
    else:
        s.find(f"{W}type").set(f"{W}val", "continuous")
    ppr.append(s)
    return p


def wide(*elements):
    """Elements that span both columns."""
    return [section_break(SECT_TWO_COL), *elements, section_break(SECT_ONE_COL)]


def figure(png, width_cm, text):
    holder = doc.add_paragraph()
    holder.alignment = 1
    holder.paragraph_format.keep_with_next = True
    holder.add_run().add_picture(str(png), width=Cm(width_cm))
    pic = holder._p
    body.remove(pic)
    return [pic, make_par(P_FIG_CAPTION, text, keep_italic=True)]


def replace(anchor, new_elements):
    for el in new_elements:
        anchor.addprevious(el)
    body.remove(anchor)


def set_text(par, text, size=None):
    runs = par.findall(f"{W}r")
    for r in runs[1:]:
        par.remove(r)
    clean_rpr(runs[0].find(f"{W}rPr"))
    runs[0].find(f"{W}t").text = text


# ---- title block --------------------------------------------------------------------------
set_text(P_TITLE, "OpenLesson: Planning, Monitoring and Analysing Faculty Open Lessons")
set_text(P_AUTHORS, "Dana Shokobalinova, Nurdaulet Saparbekov, and Amina Sergazina")
set_text(P_META, "Group SE-2402, supervisor Yersultan Tulebayev, repository https://github.com/garryflop/openlesson")
P_META.find(f".//{W}rPr").append(etree.Element(f"{W}i"))
_order_rpr(P_META.find(f".//{W}rPr"))

abstract = (
    "Open lessons at Astana IT University are coordinated with email, online forms, spreadsheets and paper. "
    "Reminders arrive late, materials are not checked before the deadline, attendance and reports are compiled by "
    "hand, and teachers receive feedback about one week after the lesson. OpenLesson is a web platform that plans, "
    "monitors and analyses these lessons for the Academic-Methodological Department. This report gives the design of "
    "the minimum viable product (MVP). The requirements specification has 24 functional and 8 non-functional "
    "requirements, each with a pass or fail acceptance criterion and a test identifier. The backlog has 35 ordered "
    "items, and the 20 Must items (113 hours) form the MVP. The system is one FastAPI process with a React web "
    "application, scheduled jobs inside the process, an email outbox in the database, and an artificial intelligence "
    "(AI) service that summarises peer reviews with a large language model. A proof of concept tested this riskiest "
    "part on the real code with a local model of 7 billion parameters. All 18 outputs had the required structure, but "
    "a pre-check found invented points in the Kazakh summaries, so Kazakh reviews will not be summarised by this "
    "model. Nine risks are costed at 4,910 tenge per hour, and the sprint plan fits 212 hours of Must work into 217.6 "
    "hours of capacity after a scope cut of 15 hours."
)
replace(P_ABSTRACT, [make_par(P_ABSTRACT, "Abstract. " + abstract, keep_italic=True)])
replace(P_TERMS, [make_par(P_TERMS, "Index Terms. Large language models, peer observation of teaching, requirements "
                           "engineering, software architecture, web applications.", keep_italic=True)])

# ---- I. Introduction --------------------------------------------------------------------
replace(EL[9], [body_par(
    "An open lesson is a form of peer observation of teaching. One teacher gives a lesson, colleagues observe it and "
    "give written feedback for the professional development of the teacher. At Astana IT University (AITU) the "
    "Academic-Methodological Department organises open lessons in all seven schools. The problem, the related work "
    "and the baselines were reported in PA1. This report covers PA2: the requirements, the architecture, the proof of "
    "concept and the plan. Every section names the file of the full component in the folder docs/pa2 of the team "
    "repository.")])
replace(EL[11], [body_par(
    "The process is coordinated with tools that are not connected. Reminders arrive late, nobody checks the lesson "
    "materials before the deadline, attendance and reports are compiled by hand, and the observed teacher receives "
    "the feedback about one week after the lesson. The users are teachers, methodologists, deans and university "
    "leadership. The client is the Academic-Methodological Department.")])
replace(EL[13], [
    body_par("The objectives are to automate the cycle of an open lesson from the schedule to the feedback, to give "
             "the teacher the reviews in time and the department a structured summary of them, and to give managers analytics by school. "
             "The success criteria are measurable: a task success rate of at least 90% and a mean SUS score of at "
             "least 70 for the five key tasks (NFR-1), 0 invented points in AI summaries (NFR-8), and every screen "
             "and message in Kazakh, Russian and English (NFR-5)."),
    body_par("**Updated MVP scope.** The MVP is the 20 Must items of the backlog (113 h). The first estimate of all "
             "Must work, 227 h with the course deliverables, was above the capacity of 217.6 h, so the scope was cut "
             "by 15 h before the plan was made: usability sessions with 6 instead of 8 participants (4 h), poster "
             "emails through the real Microsoft 365 tenant moved to the diploma pilot (3 h), the load test of NFR-6 "
             "moved from Must to Should (6 h), and the settings test of FR-9 moved from Must to Should (2 h). The "
             "plan now holds 212 h (docs/pa2/G_effort_sprint_plan.md)."),
])
replace(EL[15], [make_par(P_RQ, "RQ1. How usable is OpenLesson for university teachers and methodologists, as measured "
                          "by task completion rates, task completion times, and System Usability Scale (SUS) scores?")])
replace(EL[16], [make_par(P_RQ, "RQ2. How accurately and usefully can a large language model summarise multilingual "
                          "peer-observation feedback in OpenLesson compared with the original reviews, as evaluated by "
                          "human raters?")])

# ---- II. Related Work: reported in PA1 ---------------------------------------------------
replace(EL[18], [body_par("The related work and the selection of the baselines were submitted in PA1 and are not "
                          "repeated in this report.")])
for el in (EL[19], EL[20], EL[21], EL[22]):
    body.remove(el)

# ---- III. Requirements -------------------------------------------------------------------
REQ_ROWS = [
    ["FR-1", "Sign in with the Microsoft university account (OIDC) and sign out", "A valid ID token from an allowed domain creates a session. Another domain creates no session. After logout /api/auth/me returns 401.", "M", "TC-01, TC-02, TC-32"],
    ["FR-3", "Import the Excel schedule of a trimester", "One draft lesson per valid row. A row with an unknown teacher or a bad date is reported by row number and creates no lesson.", "M", "TC-06, TC-07"],
    ["FR-4", "Approve the trimester schedule", "Every draft lesson becomes scheduled with its materials deadline. Teachers do not see drafts.", "M", "TC-06, TC-23"],
    ["FR-6", "Upload the plan and the presentation (up to 50 MB each)", "After both uploads the status is materials_ready. 51 MB returns 413, another file type 400, another teacher or a methodologist 403.", "M", "TC-11, TC-34, TC-40"],
    ["FR-7", "Reminders before the materials deadline", "One pre_reminder 10 days and one reminder 7 days before the lesson. A second run on the same day creates no duplicate.", "M", "TC-11"],
    ["FR-8", "Missed-deadline policy", "auto annuls the lesson, admin_confirm marks a violation for the administrator, grace waits 48 h, as configured.", "M", "TC-12 to TC-14"],
    ["FR-10", "Invitation poster with a QR code", "3 days before, a PNG and a PDF poster and one email with the poster to each faculty member. A second run sends nothing new.", "M", "TC-11, TC-12"],
    ["FR-12", "Confirm the attendance of observers", "Only confirmed observers get a review form. A teacher who is not a manager gets 403.", "M", "TC-15, TC-17"],
    ["FR-13", "Submit a review (8 criteria, comments)", "A review with all scores is saved. A missing score or empty texts return 400.", "M", "TC-11, TC-17, TC-18"],
    ["FR-14", "Read the reviews and reply", "Only the teacher's own reviews are listed. The same average on the card, the list and the PDF. A reply by another observer returns 403.", "M", "TC-11, TC-19, TC-20"],
    ["FR-22", "AI summary of the reviews for the staff, with a fallback", "When the review window closes, an analysis of kind feedback exists. A schema-valid answer is stored with its provider. An error or a timeout of 120 s stores the rule-based summary. The teacher does not get the summary.", "M", "TC-11, TC-25 to TC-27, TC-30, TC-47, TC-48"],
    ["NFR-1", "Usability of the five key tasks", "With 5 to 8 staff, task success at least 90% and mean SUS at least 70.", "M", "TC-45"],
    ["NFR-2", "Access only to the data of the role", "A role matrix test calls every protected endpoint with the five roles and an anonymous client: 0 mismatches. A dean sees only the own school.", "M", "TC-15, TC-23, TC-39, TC-40, TC-48, TC-50"],
    ["NFR-4", "Reviews stay in the university network", "With AI_PROVIDER=local, requests go only to the local base URL, and the prompt has no reviewer names.", "M", "TC-28"],
    ["NFR-5", "Kazakh, Russian and English everywhere", "The i18n check finds 0 missing keys. The backend tests for English and Kazakh messages pass.", "M", "TC-21, TC-22, TC-42"],
    ["NFR-7", "Scheduled jobs are safe to repeat", "Two runs for the same moment create no duplicate notification, email or poster. A failed email is retried up to 5 times.", "M", "TC-11, TC-38"],
    ["NFR-8", "AI summaries are faithful", "All outputs match the schema and two raters find 0 invented points (PoC and RQ2).", "M", "TC-46, TC-47"],
]
SEC3 = [
    body_par("The full specification is in docs/pa2/A_SRS.md and follows the guidance of ISO/IEC/IEEE 29148 [1]. It "
             "has 24 functional requirements (15 Must, 7 Should, 2 Could), 8 non-functional requirements (7 Must, 1 "
             "Should) and 4 Won't items. Each requirement has an identifier, a type, a MoSCoW priority, a pass or fail "
             "acceptance criterion, a test identifier and its source in the Project Sketch. All 32 goals of Sketch 1 "
             "are covered. Before release every statement was checked against the code, and four were corrected. "
             "After the usability test with the client the code changed on 26 and 27 December, and the SRS was updated "
             "to it (version 1.1): the AI summary is for the staff, and the methodologist sets the deadlines. "
             "Table I lists the main requirements. The test catalogue (TC-01 to TC-50) names the existing tests (51 "
             "backend tests and 6 tests of the proof of concept pass) and the planned tests and studies."),
    *wide(*caption("I", "Main Requirements With Acceptance Criteria"),
          table([620, 2450, 5136, 450, 1450], ["ID", "Requirement", "Acceptance criterion (pass or fail)", "Pr.", "Test ID"], REQ_ROWS),
          spacer()),
    body_par("**Backlog and MVP.** The backlog (docs/pa2/B_backlog.md) has 35 items, PB-01 to PB-35, ordered by value "
             "and risk. Each item names its requirement IDs, its MoSCoW priority and its estimate in hours per member. "
             "The CSV and the script for the import into YouTrack are in docs/pa2/backlog. Table II gives the totals. The MVP is "
             "the 20 Must items. The 11 course deliverables (99 h) are planned in the same sprints."),
    *caption("II", "Backlog by Priority"),
    table([1700, 1500, 1673], ["Priority", "Items", "Estimate, h"],
          [["Must (MVP)", "20", "113"], ["Should", "8", "20"], ["Could", "2", "5"], ["Won't", "5", "0"],
           ["Course deliverables", "11", "99"]]),
    spacer(),
    body_par("**Traceability.** docs/pa2/H_traceability.md has one row per requirement with its backlog item, "
             "component and test, and a reverse table in which every component of the architecture serves at least "
             "one requirement. Table III is an extract."),
    *caption("III", "Extract of the Traceability Table"),
    table([640, 1000, 2033, 1200], ["Req.", "Backlog item", "Component", "Test ID"], [
        ["FR-7", "PB-07", "services.scheduler, services.automation, services.notify", "TC-11"],
        ["FR-13", "PB-20", "routers.feedback, FeedbackFormPage", "TC-11, TC-17, TC-18"],
        ["FR-22", "PB-01, PB-02, PB-19", "services.ai, routers.feedback, LLM provider", "TC-11, TC-25 to TC-27, TC-30, TC-47, TC-48"],
        ["NFR-4", "PB-01, PB-15", "services.ai, LLM provider (Ollama)", "TC-28"],
        ["NFR-7", "PB-04, PB-11", "services.automation, services.notify, app.models", "TC-11, TC-38"],
        ["NFR-8", "PB-01, PB-02, PB-17, PB-19", "services.ai", "TC-46, TC-47"],
    ]),
    spacer(),
]
replace(EL[24], SEC3)

# ---- IV. Architecture and Design ---------------------------------------------------------
ADR_ROWS = [
    ["ADR-1 Jobs and email (FR-7, FR-8, FR-10, FR-15, FR-18, FR-22, NFR-7)", "A. one FastAPI process with APScheduler and an outbox table\nB. Celery, Redis and beat\nC. operating system cron",
     "A. Repeat safety comes from markers in the database, not from the runner. The outbox gives retries and an admin view. B adds three parts to run for 34 lessons a year.",
     "One Uvicorn worker only. A slow AI call (up to 120 s) delays the 5-minute cycle."],
    ["ADR-2 AI provider (FR-22, NFR-4, NFR-8)", "A. cloud only\nB. local only\nC. one OpenAI-compatible client, schema, rule-based fallback, provider per language\nD. no LLM",
     "C, local by default. NFR-4 rules out A, the PoC rules out B for Kazakh, D cannot answer RQ2. Kazakh is not sent to qwen2.5:7b, gpt-4o-mini only with the client's consent.",
     "Summaries in Kazakh stay rule-based until a model passes. The provider per language is built in PB-02."],
    ["ADR-3 Web client (NFR-1, NFR-5, NFR-6, FR-11, FR-17, FR-19, FR-21)", "A. React single-page app over the REST API, typed dictionaries\nB. server pages with Jinja2 and htmx",
     "A. The campus map needs client code anyway. A missing translation key does not compile. No reload on filters and forms.",
     "Main chunk 459 KB and lazy chunks 622 KB (map) and 384 KB (charts) before gzip. Two sets of texts."],
]
POC_ROWS = [["Kazakh", "35 / 1 / 8", "44 / 3 / 5"], ["Russian", "43 / 0 / 0", "50 / 0 / 2"], ["English", "38 / 0 / 3", "38 / 0 / 5"]]
SEC4 = [
    body_par("The architecture is described in docs/pa2/D_architecture.md with five views in the C4 model [2] and "
             "UML, chosen to address the concerns of the stakeholders as in ISO/IEC/IEEE 42010 [3]: context (D1), "
             "containers (D2), components of the API server (D3), the sequence of the core scenario (D4) and the data "
             "model (D5). The names in the diagrams are the names of the code. Fig. 1 shows the containers. The web "
             "application (React, TypeScript) calls the API server over REST. The API server (FastAPI [4]) is one "
             "process with the routers, the domain services, the AI service, the scheduler (APScheduler [5]) and the "
             "email outbox. Data is in a relational database through SQLAlchemy, and files are in the server's storage "
             "folder. Microsoft Entra ID signs staff in, a mail service delivers emails, and an LLM provider, the "
             "OpenAI API or a local Ollama server [6], writes the summaries. The AI service is the riskiest part."),
    *wide(*figure(DIAG / "D2_container.png", 16.5,
                  "Fig. 1.  Container diagram of OpenLesson (C4 model, level 2). Source: docs/pa2/diagrams/D2_container.svg."),
          spacer()),
    body_par("Fig. 2 shows the core scenario at the riskiest point. When the review window of a lesson closes, the "
             "automation cycle calls lesson_logic.close_feedback, which asks services.ai for a summary in the fields of "
             "the FeedbackSummary schema. A valid answer within 120 s is stored with its provider. Otherwise the "
             "rule-based summary is stored with the error text. The summary is written for the methodologist, and the "
             "teacher is notified about the reviews either way. The full diagram (D4) has 40 steps in six phases, from "
             "the schedule import to the teacher's reply."),
    body_par("**Design decisions.** The three decision records in docs/pa2/E_adr follow the format of Nygard [7]. Each "
             "cites requirement IDs, compares at least two options and states its cost (Table IV)."),
    *wide(*caption("IV", "Architecture Decision Records"),
          table([1900, 2600, 3406, 2200], ["Decision", "Options", "Choice and reason", "Cost or limitation"], ADR_ROWS),
          spacer()),
    *wide(*figure(DIAG / "D4_sequence_phase5.png", 15.5,
                  "Fig. 2.  Sequence of the review and AI summary phase (UML, steps 22 to 32 of D4). Source: "
                  "docs/pa2/diagrams/D4_sequence.svg."),
          spacer()),
    body_par("**Proof of concept.** The question was whether the AI summary of the real code (services.ai) stays "
             "faithful to multilingual reviews. Pass condition (Sketch 4): all outputs match the JSON schema and no "
             "summary contains an invented point. Three synthetic sets of three reviews (Kazakh, Russian, English) went "
             "three times through the local qwen2.5:7b [8] with the production prompt (run 1), and again with a "
             "stricter prompt (run 2). All 18 outputs matched the schema, in the right language and without reviewer "
             "names, with a median time of 25.5 s (run 1). Table V gives the pre-check of every statement. The formal "
             "verdict waits for the independent ratings of two team members and for the gpt-4o-mini half, which needs "
             "an API key. By the pre-check the test fails for Kazakh with both prompts. The design keeps the provider "
             "abstraction and the fallback, stops sending Kazakh reviews to this model, and removes the numbers from "
             "the prompt (ADR-2). Six automated tests of the PoC pass on the current code. Details: "
             "docs/pa2/F_poc_report.md."),
    *caption("V", "Pre-check of the PoC Summaries (Statements / Invented / Distorted)"),
    table([1300, 1786, 1787], ["Set", "Run 1, production prompt", "Run 2, strict prompt"], POC_ROWS),
    spacer(),
]
replace(EL[26], SEC4)
for el in (EL[27], EL[28], EL[29]):
    body.remove(el)

# ---- V to VII: later assessments ---------------------------------------------------------
replace(EL[31], [body_par("Completed at the MTR and in PA3. The current state of the code: 51 backend tests pass "
                          "(28 December 2026).")])
replace(EL[33], [body_par("Completed in PA4. The test catalogue and the security requirements (NFR-2, NFR-3) are "
                          "in docs/pa2/A_SRS.md.")])
replace(EL[35], [body_par("Completed in PA4, against the success criteria of Section I.B. The usability study "
                          "(RQ1) runs in Sprint 3, and the RQ2 evaluation uses the provider chosen in PB-02.")])
for el in (EL[36], EL[37], EL[38], EL[39]):
    body.remove(el)

# ---- VIII. Project Management ----------------------------------------------------------
RISK_ROWS = [
    ["R-2", "AI summaries in Kazakh are not reliable", "70%", "24 h × 4,910 = 117,840 + 0.94 USD × 464.08 = 438\n= 118,278", "82,794",
     "Trigger: an invented point in the team rating. Kazakh not sent to qwen2.5:7b, test gpt-4o-mini (PB-02), else the rule-based summary", "Nurdaulet Saparbekov"],
    ["R-1", "Staff are not available for the usability sessions", "40%", "30 h × 4,910 = 147,300", "58,920",
     "Trigger: fewer than 4 participants on 18 Jan 2027. Recruit through the department and the deans, remote sessions", "Amina Sergazina"],
    ["R-4", "The client adds new reports or forms", "50%", "20 h × 4,910 = 98,200", "49,100",
     "Trigger: a request over 4 h in a sprint. It goes to Should or Could, the Must list is frozen after the MTR", "Dana Shokobalinova"],
]
SPRINT_ROWS = [
    ["S0", "21 Dec 2026 to 3 Jan 2027", "PA2 package and the PoC of the AI service", "PB-01, PB-03, CW-1, CW-7.0", "53", "54.4"],
    ["S1", "4 to 10 Jan 2027", "MVP demo with the PoC decision, first security tests (MTR)", "PB-02, PB-04 to PB-07, CW-2, CW-7.1", "25", "27.2"],
    ["S2", "11 to 24 Jan 2027", "Staging, remaining MVP tests, preparation of RQ1 and RQ2 (PA3)", "PB-08 to PB-16, CW-3, CW-7.2", "54", "54.4"],
    ["S3", "25 Jan to 7 Feb 2027", "Usability study (RQ1), RQ2 evaluation, fixes (PA4)", "PB-17 to PB-20, CW-4, CW-7.3", "54", "54.4"],
    ["S4", "8 to 14 Feb 2027", "End-term report, preparation of the final defense", "CW-5, CW-6, CW-7.4", "26", "27.2"],
]
SEC8 = [
    body_par("**Effort.** Dana Shokobalinova plans 10 h a week, Nurdaulet Saparbekov 12 h and Amina Sergazina 10 h, "
             "32 h in total. Over weeks 3 to 10 this gives 256 h, and after a 15% reserve for the risks 217.6 h. The "
             "Must work is 212 h (113 h of MVP items and 99 h of course deliverables), so 5.6 h stay free after the "
             "scope cut of Section I.B. The plan is in docs/pa2/G_effort_sprint_plan.md."),
    body_par("**Risks.** The register (docs/pa2/C_risk_register.md) has nine risks with cause, consequence, "
             "probability, owner and response. The cost of a risk is its rework in hours at 4,910 KZT per hour, the "
             "average wage in information and communication in the second quarter of 2026 (851,076 KZT a month [9]) "
             "divided by 173.3 working hours, plus cloud costs at 464.08 KZT per USD [10] and the OpenAI prices [11]. "
             "Table VI shows the three most serious risks. Each has its own owner."),
    *wide(*caption("VI", "The Three Most Serious Risks With the Cost Calculation (KZT)"),
          table([500, 1750, 700, 2300, 900, 2950, 1006],
                ["ID", "Risk", "Prob.", "Impact (calculation)", "Expected cost", "Trigger and response", "Owner"], RISK_ROWS),
          spacer(),
          *caption("VII", "Sprint Plan With the Planned Effort (Hours)"),
          table([500, 1700, 3456, 2650, 900, 900], ["Sprint", "Dates", "Goal", "Items", "Estimate", "Capacity"], SPRINT_ROWS),
          spacer()),
    body_par("**Milestones.** PA2 design review by 3 January 2027, MTR in week 5 (4 to 9 January 2027), PA3 in "
             "week 6, PA4 in week 8, ETR in week 10 (8 to 13 February 2027), and the final defense in the exam "
             "session (15 to 27 February 2027). No sprint is planned above its capacity."),
]
replace(EL[41], SEC8)

# ---- IX. Limitations and Ethical Issues -------------------------------------------------
SEC9 = [
    body_par("**Limitations.** The PoC result is preliminary: one local model, three synthetic sets and a pre-check "
             "that the team ratings must confirm. The hours per member are planned, not measured. No usability data "
             "exists yet, so NFR-1 and RQ1 are open."),
    body_par("**National requirements.** The check is in docs/pa2/I_standards_ai_statement.md, Section 3. It is a "
             "draft that the team reviews with the supervisor, and the supervisor's decisions are recorded in the same "
             "table. Personal data of staff and reviews stays on an AITU "
             "server in Kazakhstan, as the Law on Personal Data and Their Protection requires [12]. Reviews go to a "
             "cloud LLM only with the written consent of the client. The AI summary is a recommendation and no "
             "decision about a teacher is made from it alone. AI texts are labelled with their provider, and a clear "
             "\"generated by AI\" label is added in PB-02 for the Law on Artificial Intelligence [13]. The interface "
             "is in Kazakh, the state language, and in Russian and English [14]. Whether the Digital Code [15] "
             "requires a registration of the system is decided with the supervisor and the IT department."),
    body_par("**Data and licences.** The PoC and the tests use synthetic reviews. The real staff export is never "
             "committed. The libraries use MIT, BSD or MIT-CMU licences, and Qwen2.5-7B uses Apache 2.0. Permission "
             "for the campus map data and the university logo is requested in writing."),
]
replace(EL[43], SEC9)

# ---- X. Conclusion ------------------------------------------------------------------------
replace(EL[45], [body_par(
    "RQ1 and RQ2 are not answered yet. The usability study runs in Sprint 3. The RQ2 evaluation follows the provider "
    "decision of PB-02. PA2 delivered testable requirements, a prioritised backlog with an MVP that fits the capacity, "
    "five architecture views, three decision records, a costed risk register and a proof of concept of the riskiest "
    "part. The next steps are the team ratings, the gpt-4o-mini run, the decision for Kazakh, and the MVP demo at the "
    "MTR.")])

# ---- AI Use Statement ------------------------------------------------------------------------
replace(EL[47], [body_par(
    "Claude (Anthropic, model Claude Opus 5.5, in Claude Code) was used to draft the text, the code and the "
    "diagrams of PA2 and to check them against the repository: the SRS, the generated backlog, risk, plan and "
    "traceability tables, the diagram generators, the decision records, the PoC code, tests and report, and the "
    "standards mapping, and updated them to the code of 27 December. It also made the pre-check of the PoC "
    "summaries, which the team ratings must confirm. "
    "qwen2.5:7b and gpt-4o-mini are not authoring tools. They are the models under test. Every fact about the "
    "system was checked against the code, and every rate against its source. The key prompts are in "
    "docs/pa2/I_ai_log.md.")])

# ---- Individual Contribution Statement ---------------------------------------------------
contrib = EL[51]
rows = contrib.findall(f"{W}tr")
CONTRIB = [
    ["Dana Shokobalinova", "Project management, SRS and backlog, risk register, standards mapping and the national check, ADR-2, rater in the PoC",
     "A_SRS.md, B_backlog.md, C_risk_register.md, I_standards_ai_statement.md, E_adr/ADR-2"],
    ["Nurdaulet Saparbekov", "Architecture, PoC code and runs, ADR-1, component, sequence and data model diagrams",
     "F_poc/, F_poc_report.md, E_adr/ADR-1, D_architecture.md, tools/"],
    ["Amina Sergazina", "Interface and translations, ADR-3, context and container diagrams, sprint plan, slides, rater in the PoC",
     "E_adr/ADR-3, G_effort_sprint_plan.md, H_traceability.md, slides"],
]
for tr, values in zip(rows[1:4], CONTRIB):
    for tc, value in zip(tr.findall(f"{W}tc"), values):
        ps = tc.findall(f"{W}p")
        for extra in ps[1:]:
            tc.remove(extra)
        p = ps[0]
        for r in p.findall(f"{W}r"):
            p.remove(r)
        r = etree.SubElement(p, f"{W}r")
        rpr = etree.SubElement(r, f"{W}rPr")
        etree.SubElement(rpr, f"{W}sz").set(f"{W}val", "15")
        etree.SubElement(rpr, f"{W}szCs").set(f"{W}val", "15")
        t = etree.SubElement(r, f"{W}t")
        t.text = value
for tr in rows[4:]:
    contrib.remove(tr)
body.remove(EL[49])
body.remove(EL[50])


def keep_next(par):
    ppr = par.find(f"{W}pPr")
    if ppr is None:
        ppr = etree.SubElement(par, f"{W}pPr")
        par.remove(ppr)
        par.insert(0, ppr)
    if ppr.find(f"{W}keepNext") is None:
        el = etree.Element(f"{W}keepNext")
        ppr.insert(1 if ppr.find(f"{W}pStyle") is not None else 0, el)


# heading and table stay on one page
keep_next(EL[48])
for tr in contrib.findall(f"{W}tr")[:-1]:
    for par in tr.iter(f"{W}p"):
        keep_next(par)

# ---- References -------------------------------------------------------------------------------
REFS = [
    "*Systems and Software Engineering, Life Cycle Processes, Requirements Engineering*, ISO/IEC/IEEE 29148:2018, Nov. 2018.",
    "S. Brown. \"The C4 model for visualising software architecture.\" Accessed Dec. 22, 2026. [Online]. Available: https://c4model.com",
    "*Software, Systems and Enterprise, Architecture Description*, ISO/IEC/IEEE 42010:2022, Nov. 2022.",
    "FastAPI. \"FastAPI documentation.\" Accessed Dec. 22, 2026. [Online]. Available: https://fastapi.tiangolo.com",
    "APScheduler. \"User guide.\" Accessed Dec. 22, 2026. [Online]. Available: https://apscheduler.readthedocs.io",
    "Ollama. \"Ollama.\" Accessed Dec. 22, 2026. [Online]. Available: https://ollama.com",
    "M. Nygard. \"Documenting architecture decisions.\" Accessed Dec. 22, 2026. [Online]. Available: https://www.cognitect.com/blog/2011/11/15/documenting-architecture-decisions",
    "Qwen Team, \"Qwen2.5 technical report,\" arXiv:2412.15115, Dec. 2024.",
    "Bureau of National Statistics of the Agency for Strategic Planning and Reforms of the Republic of Kazakhstan. \"Number and wages of employees in the Republic of Kazakhstan (II quarter of 2026),\" Sep. 2, 2026. [Online]. Available: https://stat.gov.kz",
    "National Bank of Kazakhstan. \"Official exchange rates,\" rate for Dec. 23, 2026. Accessed Dec. 22, 2026. [Online]. Available: https://nationalbank.kz",
    "OpenAI. \"API pricing.\" Accessed Dec. 22, 2026. [Online]. Available: https://developers.openai.com/api/docs/pricing",
    "Republic of Kazakhstan, \"On Personal Data and Their Protection,\" Law No. 94-V, May 21, 2013. [Online]. Available: https://adilet.zan.kz/eng/docs/Z1300000094",
    "Republic of Kazakhstan, \"On Artificial Intelligence,\" Law No. 230-VIII, Nov. 17, 2025.",
    "Republic of Kazakhstan, \"On Languages in the Republic of Kazakhstan,\" Law No. 151-I, Jul. 11, 1997. [Online]. Available: https://adilet.zan.kz/eng/docs/Z970000151_",
    "Republic of Kazakhstan, \"Digital Code of the Republic of Kazakhstan,\" No. 255-VIII, Jan. 9, 2026. [Online]. Available: https://adilet.zan.kz/eng/docs/K2600000255",
]
ref_pars = []
for i, text in enumerate(REFS, 1):
    p = make_par(P_REF, f"[{i}]\t{text}", keep_italic=False)
    ref_pars.append(p)
replace(EL[54], ref_pars)
for el in (EL[55], EL[56], EL[57], EL[58]):
    body.remove(el)

# tabs inside make_par runs: turn "\t" into a real tab element
for t in list(body.iter(f"{W}t")):
    if t.text and "\t" in t.text:
        before, after = t.text.split("\t", 1)
        r = t.getparent()
        t.text = before
        tab = etree.Element(f"{W}tab")
        t.addnext(tab)
        t2 = etree.Element(f"{W}t")
        t2.text = after
        t2.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
        tab.addnext(t2)

doc.save(str(OUT))
print(OUT)
