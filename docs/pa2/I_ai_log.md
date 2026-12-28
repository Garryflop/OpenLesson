# AI log: key prompts of the Capstone work

The AI Use Statement ([I_standards_ai_statement.md](I_standards_ai_statement.md), Section 4) refers to this log. Prompts were written in Russian. They are given here in English, shortened, with the original wording in brackets where it matters. Tool for all entries: Claude (Anthropic), model Claude Opus 5.5, in Claude Code in Visual Studio Code, working in the project folder.

| # | Date | Prompt (key content) | What the tool produced | What the team checked or changed |
|---|---|---|---|---|
| 1 | 13 Dec 2026 | Make a poster for the Capstone course (problem, related work, baseline) and a dry speech for three speakers in English. Later: follow the lecturer's template, use IEEE citations, use the OpenLesson design, no em dash, no middle dot, no semicolon. | PA1 poster and speech drafts | Team to fill |
| 2 | 18 Dec 2026 | Make the Week 2 Project Sketch as one PDF. | `capstone/week2/OpenLesson_Project_Sketch_DRAFT.pdf` (Sketches 1 to 6) | Team to fill |
| 3 | 22 Dec 2026 | "Here is the assignment, let's do the tasks" (вот ассайнмент задачи делаем), with the PA2 Assignment Specification attached. | Plan for components A to I in `docs/pa2` | The team keeps the RQ wording verbatim and decides the scope |
| 3a | 22 Dec 2026 | (Part of 3) Write the SRS from Sketches 1 and 2 and check every statement against `backend/app`. | `A_SRS.md`, 24 FR, 8 NFR, test catalogue | Four statements corrected after the code check (FR-1, FR-13, FR-15, FR-22) |
| 3b | 22 Dec 2026 | (Part of 3) Backlog, risk register with sourced rates, effort and sprint plan, traceability from one script. | `tools/build_tables.py` and the generated B, C, G, H files, `backlog/pa2-backlog.csv` | Rates checked on stat.gov.kz, nationalbank.kz and the OpenAI pricing page. Hours per member are assumptions for the team to confirm. |
| 3c | 22 Dec 2026 | (Part of 3) Run the Sketch 4 experiment with the real `services.ai` code path, local qwen2.5:7b, and report it honestly. | `F_poc/` code, 6 tests, results of two runs, `F_poc_report.md` | The pre-check of Claude is not the result. Dana and Amina rate the 232 statements independently. |
| 3d | 22 Dec 2026 | (Part of 3) Draw the context, container, component, sequence and data model diagrams with the names of the code, then check them visually. | `diagrams/D1` to `D5`, generators in `tools/`, `D_architecture.md` | Routes, timings and foreign keys checked against the code |
| 3e | 22 Dec 2026 | (Part of 3) Three ADRs, one per member, with options, justification by requirement IDs and costs. | `E_adr/ADR-1` to `ADR-3` | Each owner reviews and defends their ADR |
| 3f | 22 Dec 2026 | (Part of 3) Standards mapping, the national requirements check for the supervisor, the AI Use Statement. | `I_standards_ai_statement.md`, this log | Laws to be confirmed in the official texts with the supervisor |
| 3g | 22 to 25 Dec 2026 | (Part of 3) Fill the course report template and the slide template from the package, write the speech for the review. | `tools/build_report.py`, `tools/build_slides.py`, the report, the slides and the speech | Facts of the report checked against A to H, untrue claims removed before the submission on 25 Dec 2026 |
| 4 | 28 Dec 2026 | Update the package to the new code of `main` (commits of 26 and 27 Dec after the usability test) and add it to the repository. | Changes in A, C, E, F, H, I, D1, D4, the report and the slides. PoC fix: the language of the set is passed to `summarize_feedback` | PoC test TC-28 failed on the new code and passes after the fix. 51 backend tests and 6 PoC tests pass. One commit on the branch `pa2`, made with the developer's permission and pushed by the developer |

Rules the team followed:

* No real personal data in prompts. The real staff export in `backend/data/private/` was never given to a cloud model or committed. The PoC uses synthetic reviews.
* Claude Code ran commands on the developer's computer with the developer's permission. It did not push to the repository or create YouTrack issues by itself.
