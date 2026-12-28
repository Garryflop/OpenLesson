# D. Architecture diagrams

**Project.** OpenLesson, a platform that plans, monitors and analyses faculty open lessons at Astana IT University.
**Team.** Dana Shokobalinova, Nurdaulet Saparbekov, Amina Sergazina (SE-2402). **Supervisor.** Yersultan Tulebayev.
**Version.** 1.0, PA2, December 2026.

This file lists the five architecture diagrams of PA2. It also gives the naming rule, the calls that D3 leaves out, and the consistency checks. The mapping of these views to ISO/IEC/IEEE 42010 is in [I_standards_ai_statement.md](I_standards_ai_statement.md).

## 1. Diagrams

| ID | File | Title | Notation | Question the view answers | Source |
|---|---|---|---|---|---|
| D1 | [diagrams/D1_context.svg](diagrams/D1_context.svg) | System context diagram of OpenLesson | C4 model, level 1 | Who uses OpenLesson, and which outside systems does it depend on? | [tools/draw_context_svg.py](tools/draw_context_svg.py) |
| D2 | [diagrams/D2_container.svg](diagrams/D2_container.svg) | Container diagram of OpenLesson | C4 model, level 2 | Which parts run, what technology each part uses, and how the parts talk. Where is the riskiest part? | hand-written SVG |
| D3 | [diagrams/D3_component.svg](diagrams/D3_component.svg) | Component diagram of the API server | C4 model, level 3 | Which modules of `backend/app` implement which work, and which module calls which? | [tools/draw_component_svg.py](tools/draw_component_svg.py) |
| D4 | [diagrams/D4_sequence.svg](diagrams/D4_sequence.svg) | Sequence diagram of the core scenario | UML 2 sequence diagram | How one open lesson moves from the schedule to the AI summary, and what happens when the LLM fails. | [tools/draw_sequence_svg.py](tools/draw_sequence_svg.py) |
| D4, phase 5 | [diagrams/D4_sequence_phase5.svg](diagrams/D4_sequence_phase5.svg) | Extract of D4: reviews and the AI summary (steps 22 to 32) | UML 2 sequence diagram | The riskiest step at a size that is readable in the report (Fig. 2) and on the slides. | [tools/draw_sequence_svg.py](tools/draw_sequence_svg.py) |
| D5 | [diagrams/D5_data_model.svg](diagrams/D5_data_model.svg) | Data model of OpenLesson | Entity-relationship diagram, crow's foot | Which entities are stored, with which keys, and how they relate. | [tools/draw_data_model_svg.py](tools/draw_data_model_svg.py) |

Every diagram has a title, a notation line under the title, a legend, and a label on every relationship. Each SVG also has a PNG copy, 2400 px wide, for the report and the slides.

To rebuild the diagrams from the repository root:

```
python docs/pa2/tools/draw_context_svg.py
python docs/pa2/tools/draw_component_svg.py
python docs/pa2/tools/draw_sequence_svg.py
python docs/pa2/tools/draw_data_model_svg.py
python docs/pa2/tools/render_diagrams.py
```

The last command makes the PNG files with a headless Microsoft Edge or Chrome. The scripts use only the Python standard library.

### 1.1 What each diagram shows

**D1. Context.** Five persons, one per value of the `Role` enum (teacher, methodist, admin, dean, leadership), use OpenLesson over HTTPS. OpenLesson depends on three external systems: Microsoft Entra ID for sign-in (OIDC), a mail service (Microsoft 365 through SMTP or Graph API), and an LLM provider (OpenAI API or a local Ollama server).

**D2. Containers.** The web app (React 19, TypeScript, Vite) calls the API server over REST with JSON. The API server (Python, FastAPI, Uvicorn) is one process. It holds the routers, the domain services, the AI service, the scheduler and the email outbox. It stores data in a relational database (SQLite by default, any SQLAlchemy URL through `DATABASE_URL`) and files in `backend/storage`. The AI service is marked amber as the riskiest part, which the proof of concept (F) tested.

**D3. Components.** The API server has 10 routers, 15 services, and the shared modules `deps` (session user and role checks), `app.db` and `app.models`. Routers sit on the same row as the service they call. The automation group runs without a user request: `services.scheduler` starts `services.automation.run_cycle` every 5 minutes and `services.notify.process_outbox` every minute.

**D4. Sequence.** 40 numbered steps in six phases. Each phase names the requirement IDs it covers (FR-3, FR-4, FR-6 to FR-8, FR-10 to FR-14, FR-18, FR-22, NFR-8). The `alt` fragment in phase 5 shows the fallback: if the LLM gives no valid answer within `ai_timeout` (120 s), `services.ai` stores the rule-based `_local_feedback` result instead.

**D5. Data model.** 17 entities, each one a SQLAlchemy class of `backend/app/models.py`, with its table name in the header. `OpenLesson` is the central entity. `AIAnalysis` stores the outputs of the riskiest part. The dashed line shows that `Feedback.scores` holds criterion IDs as JSON keys, with no foreign key to `FeedbackCriterion`.

## 2. Naming rule

Every name in D2 to D5 is the name used in the code. A reader can open the file named in the right column.

| Name in the diagrams | Code |
|---|---|
| Web app | `frontend/` (React 19, TypeScript, Vite). API calls in `frontend/src/api/client.ts`, campus map in `frontend/src/map/CampusMap.tsx`, translations in `frontend/src/i18n/kk`, `ru`, `en` |
| API server | `backend/app`, started by `backend/app/main.py` |
| `routers.x` | `backend/app/routers/x.py`: admin, analytics, attendance, auth, feedback, lessons, materials, notifications, users, years |
| `services.x` | `backend/app/services/x.py`: ai, analytics, app_settings, automation, documents, email_backends, excel_io, fonts, lesson_logic, notify, poster, reports, scheduler, staff_directory, storage |
| `deps` | `backend/app/deps.py` |
| `app.db`, `app.models` | `backend/app/db.py`, `backend/app/models.py` |
| Database | `database_url` in `backend/app/config.py`, SQLite file `backend/openlesson.db` by default |
| File storage | `storage_dir` in `backend/app/config.py`, folder `backend/storage` |
| Entities in D5 | classes in `backend/app/models.py`, table names from `__tablename__` |
| Messages in D4 | HTTP paths from the router decorators (for example `POST /api/feedback/{id}/submit` in `routers/feedback.py`) and service function names (`summarize_feedback`, `close_feedback`, `run_cycle`, `process_outbox`) |
| Persons in D1 | values of the `Role` enum in `backend/app/models.py` |

## 3. Calls that D3 does not draw

D3 draws the calls that explain the main work. To keep the diagram readable, the calls below are left out. They come from the `from app.services import ...` lines of each module.

| Caller | Callee | Purpose |
|---|---|---|
| `routers.admin` | `services.ai` | shows the current AI provider and model |
| `routers.admin` | `services.automation` | runs one automation cycle on request |
| `routers.admin` | `services.notify` | retries a failed email and processes the outbox |
| `routers.admin` | `services.storage` | saves and removes the poster logo |
| `routers.analytics` | `services.reports` | exports analytics as .xlsx or .pdf |
| `routers.attendance` | `services.app_settings` | reads `qr_checkin_enabled` and the check-in time window |
| `routers.feedback` | `services.lesson_logic` | writes a lesson event for the submitted review |
| `routers.feedback` | `services.notify` | notifies the teacher about a new review or reply |
| `routers.lessons` | `services.poster` | builds the poster on request |
| `routers.lessons` | `services.ai` | drafts the invitation text (FR-24) |
| `routers.lessons` | `services.automation` | publishes the poster to the faculty list |
| `routers.lessons` | `services.app_settings` | reads the deadline rules and flags |
| `routers.materials` | `services.lesson_logic` | checks that an upload is allowed, updates the materials status, writes a lesson event |
| `routers.materials` | `services.notify` | warns the managers when all files arrive after the deadline |
| `routers.users` | `services.excel_io` | staff template and staff import from Excel |
| `routers.years` | `services.lesson_logic` | approves the trimester and sets the deadlines |
| `services.automation` | `services.ai` | `generate_invitation` before the poster is built |
| `services.lesson_logic` | `services.ai` | `close_feedback` calls `summarize_feedback` (drawn in D3 as one arrow from the domain services to `services.ai`) |
| `services.lesson_logic` | `services.notify`, `services.app_settings` | status notices, deadline days and time, review window days |
| `services.excel_io` | `services.lesson_logic` | computes the deadlines of imported lessons |
| `services.analytics` | `services.lesson_logic` | status labels |
| `services.ai` | `services.app_settings`, `services.analytics` | poster language for the invitation text, department name for the prompt |
| `services.poster` | `services.storage`, `services.fonts`, `services.app_settings` | saves the poster files, fonts, logo |
| `services.reports` | `services.fonts` | fonts for the PDF |
| `services.scheduler` | `services.app_settings` | loads the demo clock offset before each job |
| `services.notify` | `services.app_settings` | university name and colour for the email template |

## 4. Consistency checks

| Check | Result |
|---|---|
| D1 and D2 show the same external systems | Yes. Entra ID, Mail service and LLM provider appear in both, with the same protocols. |
| D2 and D3 | Yes. The five component boxes of the API server in D2 are the groups of D3. `services.ai` is amber in both. |
| D3 and D4 | Yes. The D4 lifelines are D2 containers or D3 components. Every HTTP path in D4 belongs to a router shown in D3. |
| D4 and D5 | Yes. The data written in D4 (`LessonMaterial`, `Attendance`, `Feedback`, `AIAnalysis`, `FeedbackReply`) are entities of D5. |
| Diagrams and the code | Yes. Routes, enum values, timings (10 and 7 days, 3 days, 5 minutes, 1 minute, 120 s) and foreign keys were checked against `backend/app` on 22 December 2026. |
| Diagrams and the PoC (F) | Yes. The PoC calls `services.ai.summarize_feedback` through the same code path as D4 steps 26 to 31, with the real `FeedbackSummary` schema and the real fallback. Its result (Kazakh summaries are not yet faithful) is the reason for the per-language routing in ADR-2. |
| Diagrams and Sketch 5 of the Project Sketch | D2 refines Sketch 5. "REST API" became the 10 `routers`. "Document service" became `services.poster`, `services.reports`, `services.documents` and `services.excel_io`. "Scheduler" became `services.scheduler` and `services.automation`. "Email outbox" became `services.notify` and `services.email_backends`. "AI service" became `services.ai`. No part was added or removed. |
| Requirements | Every container and component maps to at least one requirement in [H_traceability.md](H_traceability.md). |
