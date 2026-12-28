# PA2. Requirements, architecture and plan of OpenLesson

**Course.** Capstone Project, PA2 design review. **Team.** Dana Shokobalinova (PM, research, QA), Nurdaulet Saparbekov (backend, architecture), Amina Sergazina (frontend, UI/UX), group SE-2402. **Supervisor.** Yersultan Tulebayev. **Client.** Academic-Methodological Department of Astana IT University.

## 1. Components

| Component | File | Content |
|---|---|---|
| A. Requirements (SRS) | [A_SRS.md](A_SRS.md) | 24 FR and 8 NFR with type, MoSCoW priority, pass or fail acceptance criterion, test ID and source. Test catalogue TC-01 to TC-50. Coverage of all 32 Sketch 1 goals. |
| B. Backlog | [B_backlog.md](B_backlog.md), [backlog/pa2-backlog.csv](backlog/pa2-backlog.csv), [backlog/youtrack_import.py](backlog/youtrack_import.py) | 35 ordered items PB-01 to PB-35 with requirement IDs, MoSCoW and hours, plus the course work items. The Must items form the MVP. |
| C. Risk register | [C_risk_register.md](C_risk_register.md) | 9 risks with cause, consequence, probability, cost in KZT with the calculation and the source of every rate, owner and response. Response plans for the top 3. |
| D. Architecture diagrams | [D_architecture.md](D_architecture.md), [diagrams/](diagrams/) | D1 context and D2 container (C4), D3 component (C4), D4 sequence (UML), D5 data model (ER). Names as in the code. |
| E. Decision records | [E_adr/](E_adr/README.md) | ADR-1 in-process jobs and outbox, ADR-2 AI provider and fallback, ADR-3 React SPA with typed i18n |
| F. Proof of concept | [F_poc/](F_poc/README.md), [F_poc_report.md](F_poc_report.md) | Sketch 4 experiment on the real `services.ai` code, 6 automated tests, two runs, report with the revised plan |
| G. Effort and sprint plan | [G_effort_sprint_plan.md](G_effort_sprint_plan.md) | Hours per member, Must total against capacity, scope cut, sprints S0 to S4, milestones to the final defense |
| H. Traceability | [H_traceability.md](H_traceability.md) | Requirement to backlog item, component and test, and component to requirements |
| I. Standards and AI use | [I_standards_ai_statement.md](I_standards_ai_statement.md), [I_ai_log.md](I_ai_log.md) | ISO/IEC/IEEE 29148 and 42010 mapping, national requirements check for the supervisor, AI Use Statement, draft declaration |
| Report and slides | [report/OpenLesson_PA2_Report.pdf](report/OpenLesson_PA2_Report.pdf), [report/OpenLesson_PA2_Slides.pptx](report/OpenLesson_PA2_Slides.pptx) | Course report template (IEEE style), 6 pages: title block, I.B scope cut, III requirements, IV architecture and PoC, VIII plan and risks, IX national check, AI Use Statement. 9 slides from the course template for the 7-minute review, speaker and script in the notes of each slide. The course templates are kept in `report/` as the input. |
| Generators | [tools/](tools/) | `build_tables.py` makes B, C, G, H and the CSV from one data source. `draw_*.py` and `render_diagrams.py` make the diagrams. `build_report.py` and `build_slides.py` fill the course templates, `docx_to_pdf.ps1` exports the report with Word. |

## 2. How to check the package

From the repository root:

```
python docs/pa2/tools/build_tables.py                        # rebuilds B, C, G, H and checks capacity, coverage and risk owners
python docs/pa2/tools/render_diagrams.py                     # rebuilds D1 to D5 (SVG and PNG)
backend/.venv/Scripts/python -m pytest backend/tests -q      # 51 passed on 28 Dec 2026
backend/.venv/Scripts/python -m pytest docs/pa2/F_poc/tests -q   # 6 passed on 28 Dec 2026
backend/.venv/Scripts/python docs/pa2/F_poc/evaluate.py docs/pa2/F_poc/results/2026-12-22
backend/.venv/Scripts/python docs/pa2/tools/build_report.py  # report/OpenLesson_PA2_Report.docx
powershell -File docs/pa2/tools/docx_to_pdf.ps1 docs/pa2/report/OpenLesson_PA2_Report.docx
backend/.venv/Scripts/python docs/pa2/tools/build_slides.py  # report/OpenLesson_PA2_Slides.pptx
```

The report and the slides take their figures from the same files as the components. After a change in A to H, rebuild both and export the PDF again.

`build_tables.py` stops with an error if a member is over capacity in a sprint, if a requirement has no backlog item, or if two of the top risks have the same owner.

## 3. Repository

The package was prepared outside the team repository and submitted in the LMS on 25 December 2026, without the daily commits of assignment Section 5. It was added to the repository after the submission, on 28 December 2026, in one commit. Before the commit the package was updated to the code of `main` of 27 December (commit f741c76): the AI summary is for the staff only, the methodologist sets the deadlines, and the role rights are tested (SRS Section 7.1). The LMS has the SRS version 1.0, the repository has the version 1.1. The contribution of each member is in the Individual Contribution Statement of the report.

Never commit `backend/data/private/`, `.env` files or a YouTrack or OpenAI token.

## 4. Open items

| # | Item | Who | Blocks |
|---|---|---|---|
| 1 | Rate the 232 statements of both PoC runs independently in `ratings.csv`, then run `evaluate.py` | Dana, Amina | Final PoC verdict (F), R-2 trigger (C), ADR-2 |
| 2 | Set `OPENAI_API_KEY` and run the gpt-4o-mini half (9 outputs, about 0.01 USD) | Nurdaulet | 18 of 18 outputs in run 1 |
| 3 | Run the Kazakh set with a summary in Russian, the case added by the code update (F, Section 6) | Nurdaulet | ADR-2 decision for Kazakh |
| 4 | Send the questions of the national requirements check to the supervisor (correspondence is enough, the lecturer confirmed), then fill the column "Supervisor decision" | Dana | I, Section IX of the report |
| 5 | Specify the checked reviews, the conclusion, the mark "Read" and the poster themes (DIP-55 to DIP-57) as requirements with acceptance criteria and backlog items | Dana, Nurdaulet | A, B, G, H |
| 6 | Import the backlog into YouTrack (`backlog/youtrack_import.py`, first without `--apply`). Optional, the lecturer does not require access | Dana | B on the task board |
| 7 | Check the design review date | Dana | Rehearsal |
| 8 | Rehearse the review: each member presents one ADR (slide 5) and one risk (slide 7), 7 minutes in total, scripts in the slide notes. Show the updated report at the class | all | Component J |
