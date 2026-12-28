"""Fill the course slide template for the PA2 design review (9 slides, 7 minutes).

    backend/.venv/Scripts/python docs/pa2/tools/build_slides.py

Input: docs/pa2/report/template_pa2_slides.pptx (the course template, unchanged). Output:
docs/pa2/report/OpenLesson_PA2_Slides.pptx. Needs python-pptx (in backend/.venv). The template formatting is kept:
texts replace the runs of the template, table rows are copies of the template rows, and slide 9 is a copy of slide 3.
The speaker notes give the speaker, the time and a dry script for each slide.
"""
import copy
import re
from pathlib import Path

from lxml import etree
from pptx import Presentation
from pptx.util import Inches, Pt

PA2 = Path(__file__).resolve().parents[1]
TEMPLATE = PA2 / "report" / "template_pa2_slides.pptx"
OUT = PA2 / "report" / "OpenLesson_PA2_Slides.pptx"
DIAG = PA2 / "diagrams"
A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"

prs = Presentation(str(TEMPLATE))
S = list(prs.slides)


# ---- helpers ---------------------------------------------------------------------------------
def shape(slide, name=None, ph=None):
    for sh in slide.shapes:
        if ph is not None and sh.is_placeholder and sh.placeholder_format.idx == ph:
            return sh
        if name is not None and sh.name == name:
            return sh
    raise KeyError(name or ph)


def table_of(slide):
    return next(sh for sh in slide.shapes if sh.has_table)


def _run_rpr(p):
    r = p.find(f"{A}r")
    if r is not None and r.find(f"{A}rPr") is not None:
        return copy.deepcopy(r.find(f"{A}rPr"))
    end = p.find(f"{A}endParaRPr")
    rpr = etree.Element(f"{A}rPr")
    if end is not None:
        for k, v in end.attrib.items():
            rpr.set(k, v)
        for child in end:
            rpr.append(copy.deepcopy(child))
    return rpr


def write_par(p, parts, size=None, bold=None):
    """Replace the runs of paragraph p. parts: a string or a list of (text, bold) pairs."""
    if isinstance(parts, str):
        parts = [(parts, bold)]
    base = _run_rpr(p)
    for r in p.findall(f"{A}r") + p.findall(f"{A}br") + p.findall(f"{A}fld"):
        p.remove(r)
    end = p.find(f"{A}endParaRPr")
    for text, b in parts:
        r = etree.Element(f"{A}r")
        rpr = copy.deepcopy(base)
        rpr.set("lang", "en-US")
        if size:
            rpr.set("sz", str(int(size * 100)))
        if b is not None:
            rpr.set("b", "1" if b else "0")
        r.append(rpr)
        t = etree.SubElement(r, f"{A}t")
        t.text = re.sub(r"(\d) (?=(h|s|KZT|USD|KB|MB)\b)", "\\1\u00a0", text)  # keep a number with its unit
        if end is not None:
            end.addprevious(r)
        else:
            p.append(r)
    if end is not None and size:
        end.set("sz", str(int(size * 100)))


def fill_paragraphs(sh, items, size=None):
    """One paragraph per item, each a copy of the first paragraph of the shape. Item: str or (label, text)."""
    body = sh.text_frame._txBody
    ps = body.findall(f"{A}p")
    first = ps[0]
    for p in ps[1:]:
        body.remove(p)
    pars = [first] + [copy.deepcopy(first) for _ in items[1:]]
    for p in pars[1:]:
        body.append(p)
    for p, item in zip(pars, items):
        if isinstance(item, tuple):
            write_par(p, [(item[0] + " ", True), (item[1], False)], size)
        else:
            write_par(p, item, size)


def fill_table(gf, header, rows, widths, size=None, header_size=None):
    tbl = gf.table
    trs = tbl._tbl.findall(f"{A}tr")
    data_tr = trs[-1]
    for tr in trs[1:]:
        tbl._tbl.remove(tr)
    for _ in rows:
        tbl._tbl.append(copy.deepcopy(data_tr))
    for i, w in enumerate(widths):
        tbl.columns[i].width = Inches(w)
    for ri, values in enumerate([header] + rows):
        if values is None:
            continue
        for ci, value in enumerate(values):
            tf = tbl.cell(ri, ci).text_frame
            body = tf._txBody
            ps = body.findall(f"{A}p")
            for p in ps[1:]:
                body.remove(p)
            lines = str(value).split("\n")
            pars = [ps[0]] + [copy.deepcopy(ps[0]) for _ in lines[1:]]
            for p in pars[1:]:
                body.append(p)
            for p, line in zip(pars, lines):
                bold = True if ri == 0 or (ci == 0 and line == lines[0]) else False
                write_par(p, line, header_size if ri == 0 else size, bold)
    for ri in range(1, len(rows) + 1):
        tbl.rows[ri].height = Inches(0.36)
    gf.width = Inches(sum(widths))
    gf.height = Inches(0.4) * (len(rows) + 1)


def remove_column(gf, idx):
    tbl = gf.table._tbl
    grid = tbl.find(f"{A}tblGrid")
    grid.remove(grid.findall(f"{A}gridCol")[idx])
    for tr in tbl.findall(f"{A}tr"):
        tr.remove(tr.findall(f"{A}tc")[idx])


def notes(slide, speaker, seconds, text):
    ns = slide.notes_slide
    if ns.notes_text_frame is None:  # a new slide: the notes master of the template has no body placeholder
        src = S[2].notes_slide.notes_placeholder._element
        ns.shapes._spTree.append(copy.deepcopy(src))
    ns.notes_text_frame.text = f"Speaker: {speaker}. Time: about {seconds} seconds.\n\n{text}"


def place(sh, x, y, w, h):
    sh.left, sh.top, sh.width, sh.height = Inches(x), Inches(y), Inches(w), Inches(h)


def copy_slide(src):
    """Copy a slide without pictures or charts (only text, tables and the slide number) to the end of the deck."""
    new = prs.slides.add_slide(src.slide_layout)
    tree = new.shapes._spTree
    for sh in list(new.shapes):
        tree.remove(sh._element)
    for el in src.shapes._spTree:
        if el.tag.endswith("}nvGrpSpPr") or el.tag.endswith("}grpSpPr"):
            continue
        tree.append(copy.deepcopy(el))
    return new


NOTES_Y = 5.35
DANA, NURDAULET, AMINA = "Dana Shokobalinova", "Nurdaulet Saparbekov", "Amina Sergazina"

# slide 9 is a copy of slide 3 (table and notes box), made before any slide is filled
S9 = copy_slide(S[2])

# ---- 1. Title ----------------------------------------------------------------------------------
s = S[0]
write_par(shape(s, ph=101).text_frame.paragraphs[0]._p, "OpenLesson: Planning, Monitoring and Analysing Faculty Open Lessons", size=36)
write_par(shape(s, name="Text 2").text_frame.paragraphs[0]._p, "CP 2026, academic year 2026-2027, SE-2402")
t3 = shape(s, name="Text 3").text_frame.paragraphs
write_par(t3[0]._p, f"{DANA}, {NURDAULET}, {AMINA}")
write_par(t3[1]._p, "Supervisor Yersultan Tulebayev, repository https://github.com/garryflop/openlesson")
notes(s, DANA, 20,
      "Good morning. We are Dana Shokobalinova, Nurdaulet Saparbekov and Amina Sergazina from group SE-2402. Our "
      "supervisor is Yersultan Tulebayev. We present the design of OpenLesson, a platform for open lessons at Astana IT "
      "University. All files of this review are in the folder docs/pa2 of our repository.")

# ---- 2. Problem and MVP scope ------------------------------------------------------------------
s = S[1]
fill_paragraphs(shape(s, ph=102), [
    ("Problem.", "Open lessons at AITU run on email, forms, spreadsheets and paper, so reminders come late and "
                 "teachers get the feedback about one week after the lesson. Users: teachers, methodologists, deans "
                 "and leadership."),
    ("RQ1.", "How usable is OpenLesson for university teachers and methodologists, as measured by task completion "
             "rates, task completion times, and System Usability Scale (SUS) scores?"),
    ("RQ2.", "How accurately and usefully can a large language model summarise multilingual peer-observation "
             "feedback in OpenLesson compared with the original reviews, as evaluated by human raters?"),
    ("Inside the MVP (20 Must items, 113 h).", "Microsoft sign-in, schedule import and approval, materials with "
                                              "reminders and the deadline policy, posters, attendance, reviews, the "
                                              "AI summary with a fallback, three languages."),
    ("Outside the MVP.", "Mobile apps, video recording, Digital University sync, AI decisions without a person. "
                         "Moved later: the Microsoft 365 poster test and the load test."),
    ("Success criterion (NFR-1).", "Task success of at least 90% and a mean SUS score of at least 70 for the five "
                                   "key tasks."),
], size=17)
notes(s, AMINA, 40,
      "Open lessons at AITU are coordinated with email, forms, spreadsheets and paper. Reminders come late, and "
      "teachers get the feedback about one week after the lesson. Our users are teachers, methodologists, deans and "
      "leadership. The research questions are the same as in PA1: RQ1 on usability, RQ2 on AI summaries of "
      "multilingual reviews. The MVP is the 20 Must items of the backlog, 113 hours, from the schedule to the AI "
      "summary. Mobile apps, video and the Digital University sync are outside. The main success criterion is NFR-1: "
      "task success of at least 90 percent and a mean SUS score of at least 70.")

# ---- 3. Key requirements -----------------------------------------------------------------------
s = S[2]
fill_table(table_of(s), ["ID", "Requirement", "Type", "Acceptance criterion (pass or fail)", "Test ID"], [
    ["FR-7", "Reminders before the materials deadline", "Functional, automation",
     "One pre_reminder 10 days and one reminder 7 days before the lesson. A second run on the same day creates no duplicate.", "TC-11"],
    ["FR-13", "Observer submits a review (8 criteria, comments)", "Functional, feedback",
     "A review with all scores is saved. A missing score or empty texts return HTTP 400.", "TC-11, TC-17, TC-18"],
    ["FR-22", "AI summary of the reviews for the staff", "Functional, AI",
     "When the review window closes, a schema-valid summary is stored with its provider. An error or a 120 s timeout stores the rule-based summary. The teacher does not get it.", "TC-11, TC-25 to TC-27, TC-30, TC-47, TC-48"],
    ["NFR-1", "Five key tasks without help", "Quality, usability",
     "With 5 to 8 staff: task success at least 90% and mean SUS at least 70.", "TC-45"],
    ["NFR-8", "AI summaries are faithful", "Quality, AI faithfulness",
     "All outputs match the JSON schema and two raters find 0 invented points.", "TC-46, TC-47"],
], widths=[0.85, 2.55, 1.6, 5.08, 1.85], size=13, header_size=13)
fill_paragraphs(shape(s, name="Comparison notes"), [
    ("32 requirements in the SRS:", "24 functional and 8 non-functional, each with a pass or fail criterion and a "
                                    "test ID. All 32 goals of Sketch 1 are covered."),
    ("20 of the 35 backlog items are Must (113 h).", "They form the MVP."),
], size=17)
place(shape(s, name="Comparison notes"), 0.70, NOTES_Y, 11.93, 1.15)
notes(s, DANA, 60,
      "The SRS has 32 requirements, 24 functional and 8 non-functional. We followed ISO/IEC/IEEE 29148. Every "
      "requirement has an ID, a type, a MoSCoW priority, a criterion that a test can pass or fail, and a test ID. "
      "Together they cover all 32 goals of Sketch 1. Here are five key requirements. FR-7: reminders 10 and 7 days "
      "before the lesson, and a second run creates no duplicate. FR-13: the review form rejects a missing score. "
      "FR-22: the AI summary for the staff, with a rule-based fallback after an error or a timeout of 120 seconds. NFR-1 is the "
      "usability target. NFR-8 says that an AI summary has zero invented points. The backlog has 35 items. 20 are "
      "Must and form the MVP.")

# ---- 4. Architecture -----------------------------------------------------------------------------
s = S[3]
body = shape(s, ph=102)
place(body, 9.05, 1.55, 3.6, 5.2)
fill_paragraphs(body, [
    ("Riskiest part:", "services.ai, marked amber, tested by the proof of concept."),
    ("Communication:", "the web app calls the API server over REST and JSON. One FastAPI process holds the routers, "
                       "services, scheduler and email outbox."),
    ("Data:", "the database through SQLAlchemy (SQLite by default), files in backend/storage."),
    ("Names", "are the folders and modules of the code."),
], size=14)
pic = s.shapes.add_picture(str(DIAG / "D2_container.png"), Inches(0.55), Inches(1.3), height=Inches(5.5))
pic.name = "D2 container diagram"
pic._element.nvPicPr.cNvPr.set("descr", "Container diagram of OpenLesson (C4 model, level 2): staff, web app, API "
                                         "server with routers, services, services.ai (riskiest part), scheduler and "
                                         "email outbox, database, file storage, Microsoft Entra ID, LLM provider and "
                                         "mail service.")
notes(s, AMINA, 60,
      "This is the container diagram in the C4 notation. Staff use the web app, written in React and TypeScript. It "
      "calls the API server over REST and JSON. The API server is one FastAPI process. It holds the routers, the "
      "domain services, the AI service, the scheduler and the email outbox. Data is stored in a relational database "
      "through SQLAlchemy, SQLite by default, and files in backend/storage. Microsoft Entra ID signs users in. A mail "
      "service delivers the emails. An LLM provider writes the summaries: the OpenAI API or a local Ollama server. "
      "The riskiest part is services.ai, marked in amber. We tested it in the proof of concept. The names on the "
      "diagram are the names in the code.")

# ---- 5. Design decisions -------------------------------------------------------------------------
s = S[4]
fill_table(table_of(s), ["Decision", "Options", "Choice and reason", "Cost or limitation"], [
    ["ADR-1 Scheduled jobs and email\nOwner: Nurdaulet",
     "A. APScheduler in the FastAPI process, outbox table\nB. Celery, Redis and beat\nC. OS cron",
     "A. Markers in the database make the jobs safe to repeat. The outbox gives retries. B adds three parts to run for 34 lessons a year.",
     "One Uvicorn worker only. A slow AI call (up to 120 s) delays the 5-minute cycle."],
    ["ADR-2 AI provider\nOwner: Dana",
     "A. Cloud only\nB. Local only\nC. One client, schema, fallback, provider per language\nD. No LLM",
     "C, local by default. NFR-4 rules out A, the PoC rules out B for Kazakh, D cannot answer RQ2.",
     "Summaries in Kazakh stay rule-based until a model passes. Cloud needs the client's consent."],
    ["ADR-3 Web client\nOwner: Amina",
     "A. React single-page app, typed translations\nB. Server pages with Jinja2 and htmx",
     "A. The campus map needs client code anyway. A missing translation key breaks the build.",
     "Main bundle 459 KB before gzip, map 622 KB. Two sets of texts."],
], widths=[2.35, 3.35, 3.4, 2.83], size=13, header_size=13)
note = shape(s, name="Charter note")
fill_paragraphs(note, [
    ("ADR-1 supports", "FR-7, FR-8, FR-10, FR-15, FR-18, FR-22, NFR-7."),
    ("ADR-2 supports", "FR-22, NFR-4, NFR-8."),
    ("ADR-3 supports", "NFR-1, NFR-5, NFR-6, FR-11, FR-17, FR-19, FR-21."),
], size=15)
place(note, 0.70, NOTES_Y, 11.93, 1.15)
notes(s, "each member, one decision", 70,
      "Nurdaulet, ADR-1. We run the scheduled jobs inside the FastAPI process with APScheduler and keep an email "
      "outbox in the database. The alternative was Celery with Redis and beat. For 34 lessons a year it adds three "
      "parts to run. Markers in the database make every job safe to repeat. The cost: only one Uvicorn worker, and a "
      "slow AI call can delay the five-minute cycle.\n\n"
      "Dana, ADR-2. One OpenAI-compatible client with a JSON schema and a rule-based fallback, and a provider for "
      "each language. Local by default because of NFR-4. Cloud only sends personal data out, and local only failed "
      "for Kazakh in the proof of concept. The cost: summaries in Kazakh stay rule-based until a model "
      "passes.\n\n"
      "Amina, ADR-3. A React single-page app with typed translations instead of server pages with htmx. The campus "
      "map needs client code anyway, and a missing translation key breaks the build. The cost: a main bundle of "
      "459 KB before gzip, and two sets of texts.")

# ---- 6. Proof of concept -------------------------------------------------------------------------
s = S[5]
body = shape(s, ph=102)
place(body, 0.70, 1.55, 7.2, 5.2)
fill_paragraphs(body, [
    ("Question.", "Does services.ai give faithful summaries of Kazakh, Russian and English reviews with the local "
                  "model qwen2.5:7b?"),
    ("Pass condition.", "All outputs match the JSON schema and 0 invented points (Sketch 4)."),
    ("Result.", "18 of 18 outputs schema-valid, median 25.5 s. Invented points only in Kazakh (1 and 3): fail for "
                "Kazakh by the pre-check. Verdict after the team ratings."),
    ("Tests.", "6 PoC tests and 51 backend tests pass (28 Dec)."),
    ("Design change.", "Kazakh is not sent to qwen2.5:7b. gpt-4o-mini is tested in PB-02, else the rule-based "
                       "summary (ADR-2)."),
    ("Demo.", "pytest docs/pa2/F_poc/tests and evaluate.py on the stored results, no model needed."),
], size=15)
poc_tbl = copy.deepcopy(table_of(S[4])._element)
s.shapes._spTree.append(poc_tbl)
poc = [sh for sh in s.shapes if sh.has_table][0]
remove_column(poc, 3)
fill_table(poc, ["Set", "Run 1, production prompt", "Run 2, strict prompt"], [
    ["Kazakh", "35 / 1 / 8", "44 / 3 / 5"],
    ["Russian", "43 / 0 / 0", "50 / 0 / 2"],
    ["English", "38 / 0 / 3", "38 / 0 / 5"],
], widths=[1.2, 1.65, 1.65], size=14, header_size=13)
poc.left, poc.top = Inches(8.13), Inches(2.0)
cap = copy.deepcopy(shape(S[4], name="Charter note")._element)
s.shapes._spTree.append(cap)
cap_sh = [sh for sh in s.shapes if sh.name == "Charter note"][0]
fill_paragraphs(cap_sh, [("Pre-check:", "statements / invented / distorted")], size=13)
place(cap_sh, 8.13, 1.6, 4.5, 0.35)
verdict = copy.deepcopy(cap_sh._element)
s.shapes._spTree.append(verdict)
verdict_sh = [sh for sh in s.shapes if sh.name == "Charter note"][-1]
fill_paragraphs(verdict_sh, [
    ("Pending:", "Dana and Amina rate all 232 statements independently. The gpt-4o-mini half needs an API key."),
], size=14)
place(verdict_sh, 8.13, 4.2, 4.5, 1.0)
notes(s, NURDAULET, 60,
      "The question was whether services.ai gives faithful summaries of reviews in Kazakh, Russian and English with "
      "the local model qwen2.5:7b. The pass condition from Sketch 4: all outputs match the JSON schema and no "
      "summary has an invented point. We ran three sets of three synthetic reviews three times, with the production "
      "prompt and with a stricter prompt. All 18 outputs matched the schema. Our "
      "pre-check of every statement found invented points only in Kazakh, one in run 1 and three in run 2. So the "
      "test fails for Kazakh. The final verdict needs the independent ratings of two team members. The design "
      "change: Kazakh reviews are not sent to this model. We test gpt-4o-mini next, otherwise summaries in Kazakh "
      "stay rule-based. Six PoC tests and 51 backend tests pass.")

# ---- 7. Top three risks --------------------------------------------------------------------------
s = S[6]
fill_table(table_of(s), ["ID", "Risk", "Probability", "Impact", "Probability × cost", "Response", "Owner"], [
    ["R-2", "AI summaries in Kazakh are not reliable", "70%", "24 h × 4,910 + 0.94 USD × 464.08 = 118,278 KZT",
     "0.70 × 118,278 = 82,794 KZT", "Mitigate: no Kazakh to qwen2.5:7b, test gpt-4o-mini (PB-02), else the rule-based summary", "Nurdaulet Saparbekov"],
    ["R-1", "Staff are not available for the usability sessions", "40%", "30 h × 4,910 = 147,300 KZT",
     "0.40 × 147,300 = 58,920 KZT", "Mitigate: under 4 participants on 18 Jan, recruit through the department and deans, remote sessions", "Amina Sergazina"],
    ["R-4", "The client adds new reports or forms", "50%", "20 h × 4,910 = 98,200 KZT",
     "0.50 × 98,200 = 49,100 KZT", "Avoid: requests over 4 h go to Should or Could, Must frozen after the MTR", "Dana Shokobalinova"],
], widths=[0.6, 2.0, 1.15, 2.1, 1.75, 2.85, 1.48], size=13, header_size=13)
fill_paragraphs(shape(s, name="Comparison notes"), [
    ("9 risks in the register,", "each with a cause, an owner and a response."),
    ("Rates:", "4,910 KZT per hour = 851,076 KZT, average monthly wage in information and communication, Q2 2026 "
               "(stat.gov.kz), ÷ 173.3 h. 1 USD = 464.08 KZT (National Bank, 23 Dec 2026). OpenAI API prices."),
], size=15)
place(shape(s, name="Comparison notes"), 0.70, NOTES_Y, 11.93, 1.15)
notes(s, "each member, one risk", 50,
      "Nurdaulet, R-2. AI summaries in Kazakh are not reliable. Probability 70 percent, because the pre-check "
      "already found invented points. Impact: 24 hours of rework plus API calls, 118,278 tenge. Expected cost "
      "82,794 tenge. Response: no Kazakh reviews to qwen, a test of gpt-4o-mini, else the rule-based summary.\n\n"
      "Amina, R-1. Staff are not available for the usability sessions. 40 percent, 30 hours, expected cost 58,920 "
      "tenge. If fewer than four people confirm by 18 January, we recruit through the department and the deans and "
      "run short remote sessions.\n\n"
      "Dana, R-4. The client adds new reports or forms. 50 percent, 20 hours, expected cost 49,100 tenge. A request "
      "over four hours goes to Should or Could, and the Must list is frozen after the MTR. The hourly rate comes from "
      "the Bureau of National Statistics, the dollar rate from the National Bank.")

# ---- 8. Plan and effort estimate ---------------------------------------------------------------
s = S[7]
fill_table(table_of(s), ["Sprint", "Goal", "Backlog items", "Estimate", "Capacity"], [
    ["S0\n21 Dec to 3 Jan", "PA2 package and the PoC of the AI service", "PB-01, PB-03, CW-1, CW-7.0", "53 h", "54.4 h"],
    ["S1\n4 to 10 Jan", "MVP demo with the PoC decision, first security tests", "PB-02, PB-04 to PB-07, CW-2, CW-7.1", "25 h", "27.2 h"],
    ["S2\n11 to 24 Jan", "Staging, remaining MVP tests, preparation of RQ1 and RQ2", "PB-08 to PB-16, CW-3, CW-7.2", "54 h", "54.4 h"],
    ["S3\n25 Jan to 7 Feb", "Usability study (RQ1), RQ2 evaluation, fixes", "PB-17 to PB-20, CW-4, CW-7.3", "54 h", "54.4 h"],
    ["S4\n8 to 14 Feb", "End-term report, preparation of the final defense", "CW-5, CW-6, CW-7.4", "26 h", "27.2 h"],
], widths=[2.0, 4.4, 3.33, 1.1, 1.1], size=13, header_size=13)
fill_paragraphs(shape(s, name="Comparison notes"), [
    ("Must total 212 h (113 h MVP + 99 h course work) against 217.6 h of capacity:", "32 h a week for 8 weeks "
     "minus a 15% reserve. A scope cut of 15 h came first."),
    ("Milestones:", "PA2 design review by 3 Jan 2027, MTR in Week 5 (4 to 9 Jan 2027) with the MVP demo and the "
                    "PoC decision."),
], size=15)
place(shape(s, name="Comparison notes"), 0.70, NOTES_Y, 11.93, 1.15)
notes(s, NURDAULET, 40,
      "The team has 32 hours a week: Dana 10, Nurdaulet 12 and Amina 10. Over weeks 3 to 10 this is 256 hours, and "
      "after a 15 percent reserve 217.6 hours. The first estimate of the Must work was 227 hours, so we cut 15 hours: "
      "fewer usability participants, and three tests moved later. Now the Must work is 212 hours, 113 for the MVP "
      "and 99 for the course deliverables. No sprint is above its capacity. The next milestones are this design "
      "review by 3 January and the MTR in week 5, with the MVP demo and the PoC decision.")

# ---- 9. Traceability and next steps (copy of slide 3) -------------------------------------------
s = S9
write_par(shape(s, ph=101).text_frame.paragraphs[0]._p, "Traceability and next steps")
trace = table_of(s)
remove_column(trace, 2)
fill_table(trace, ["Requirement", "Backlog item", "Component", "Test ID"], [
    ["FR-7", "PB-07", "services.scheduler, services.automation, services.notify", "TC-11"],
    ["FR-13", "PB-20", "routers.feedback, FeedbackFormPage", "TC-11, TC-17, TC-18"],
    ["FR-22", "PB-01, PB-02, PB-19", "services.ai, routers.feedback, LLM provider", "TC-11, TC-25 to TC-27, TC-30, TC-47, TC-48"],
    ["NFR-1", "PB-16, PB-18", "Web app (all pages)", "TC-45"],
    ["NFR-8", "PB-01, PB-02, PB-17, PB-19", "services.ai", "TC-46, TC-47"],
], widths=[1.45, 2.4, 4.45, 3.63], size=13, header_size=13)
fill_paragraphs(shape(s, name="Comparison notes"), [
    ("Every requirement", "has a backlog item, a component and a test, and every component serves a requirement "
                          "(docs/pa2/H_traceability.md)."),
    ("Next, before the MTR:", "team ratings of the 232 PoC statements, the gpt-4o-mini run and the decision for "
                              "Kazakh (PB-02), the MVP demo."),
], size=15)
place(shape(s, name="Comparison notes"), 0.70, NOTES_Y, 11.93, 1.15)
notes(s, DANA, 20,
      "The traceability table links every requirement to a backlog item, a component and a test, and every "
      "component to a requirement. Before the MTR we finish the ratings, run gpt-4o-mini and decide for Kazakh. "
      "Thank you. We are ready for your questions.")

prs.save(str(OUT))
print(OUT)
