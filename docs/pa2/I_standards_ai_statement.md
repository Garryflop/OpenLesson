# I. Standards mapping, national requirements check and AI Use Statement

**Project.** OpenLesson. **Team.** Dana Shokobalinova, Nurdaulet Saparbekov, Amina Sergazina (SE-2402). **Supervisor.** Yersultan Tulebayev.
**Version.** 1.0, PA2, December 2026.

The two standards are used through their public overviews, the ISO catalogue pages [1], [2] and the public preview of ISO/IEC/IEEE 42010:2022 [3]. The team did not buy the full texts. Clause numbers are therefore not cited. The mapping uses the concepts that the overviews name.

## 1. ISO/IEC/IEEE 29148:2018, requirements engineering

ISO/IEC/IEEE 29148:2018 (second edition, November 2018, confirmed in 2024) specifies the requirements engineering processes, the information items they produce (stakeholder, system and software requirements specifications), their content, and their format [1]. The overview names the characteristics of a well-formed requirement and of a set of requirements, the attributes a requirement should carry, and the content of a software requirements specification (SRS).

### 1.1 Content of the SRS

| Content named in the standard | Where it is in [A_SRS.md](A_SRS.md) |
|---|---|
| Purpose, scope, definitions, references | Section 1.1 to 1.4 |
| Product perspective | Section 2.1, with the context diagram D1 |
| User characteristics | Section 2.2, one user class per value of the `Role` enum |
| Constraints, assumptions and dependencies | Sections 2.3 and 2.4 |
| Specified requirements: functions | Section 3, FR-1 to FR-24, in 9 functional areas, plus the Won't list W-1 to W-4 |
| Specified requirements: usability, performance, security, reliability, other quality attributes | Section 4, NFR-1 to NFR-8 |
| Logical database requirements | Data model D5 in [D_architecture.md](D_architecture.md) |
| Verification | Section 5, test catalogue TC-01 to TC-50 |
| Supporting information, traceability | Section 6 (coverage of the Sketch 1 goals), Section 7 (changes from Sketch 2), [H_traceability.md](H_traceability.md) |

### 1.2 Attributes of each requirement

| Attribute named in the standard | How the SRS records it |
|---|---|
| Identification | Unique ID: FR-n, NFR-n, W-n |
| Type | Column "Type", for example "Functional, automation" or "Quality, privacy" |
| Priority | MoSCoW in the column "Priority" (M, S, C) and in the backlog [B_backlog.md](B_backlog.md) |
| Source and rationale | Column "Source": the Sketch 2 requirement (R1 to R16), the Sketch 1 goal, the success criterion (SC) or the RQ |
| Verification method | Column "Test ID", described in the test catalogue (unit test, API test, study, experiment, manual check) |
| Owner | The assignee of the backlog item that implements it (B, H) |
| Risk | The risk register links risks to requirements, for example R-2 to NFR-8 [C_risk_register.md](C_risk_register.md) |

### 1.3 Characteristics of individual requirements, checked on five selected requirements

The five requirements cover the riskiest part (FR-22, NFR-8), the privacy constraint (NFR-4), the automation (NFR-7) and the core user task (FR-13).

| Characteristic | FR-13 Submit a review | FR-22 AI summary | NFR-4 Privacy | NFR-7 Repeat-safe jobs | NFR-8 Faithful AI |
|---|---|---|---|---|---|
| Necessary (traces to a need) | Yes, R7, Teacher goal 4 | Yes, R9, SC3, LLM goal 1 | Yes, R14 | Yes, R2, R5 | Yes, R9, SC3, RQ2 |
| Appropriate (states what, not how) | Yes | Mostly. It names `FeedbackSummary` and the provider values, because the acceptance test needs them. | Yes. It names the setting `AI_PROVIDER=local` as the condition. | Yes | Yes |
| Unambiguous | Yes, the 400 cases are listed | Yes, trigger, fields, timeout (120 s) and fallback are named | Yes | Yes | Yes, "invented point" is defined by the rating rule of the PoC |
| Complete | Yes | Yes, success path and failure path | Yes | Yes, includes email retries | Yes |
| Singular | Yes | No. It holds the summary and the fallback. Kept together because the fallback is the failure case of the same function. | Yes | Two conditions (no duplicates, retries), both about repeat safety | Yes |
| Feasible | Yes, already implemented | Yes for Russian and English. The PoC shows a risk for Kazakh (R-2). | Yes, the PoC ran fully local | Yes, implemented | Not proven for Kazakh, see ADR-2 |
| Verifiable | TC-11, TC-17, TC-18 | TC-11, TC-25 to TC-27, TC-30, TC-47, TC-48 | TC-28 | TC-11, TC-38 | TC-47, TC-46 |
| Correct | Checked against `routers/feedback.py` on 22 Dec 2026 | Corrected on 22 Dec 2026 (the trigger is the review window, not the submit) and on 28 Dec 2026 (the summary is for the staff, after the code update) | Yes | Yes | Yes |
| Conforming (same template) | Yes | Yes | Yes | Yes | Yes |

Two deviations are recorded honestly: FR-22 and NFR-7 are not singular. They were kept as one requirement each because their parts are tested together.

### 1.4 Characteristics of the set of requirements

| Characteristic | Evidence |
|---|---|
| Complete | All 32 goals of Sketch 1 are covered (A_SRS.md, Section 6). |
| Consistent | One glossary (Section 1.3). The names of settings, statuses and roles are the code names. The traceability table has no conflicting row. |
| Feasible | The Must items (113 h) plus the course work (99 h) fit the capacity of 217.6 h after a scope cut of 15 h ([G_effort_sprint_plan.md](G_effort_sprint_plan.md)). |
| Comprehensible | Each requirement is one or two plain sentences, written for the client. |
| Able to be validated | The client (Academic-Methodological Department) reviews the MVP at the MTR. NFR-1 is validated with real staff (TC-45). |

## 2. ISO/IEC/IEEE 42010:2022, architecture description

ISO/IEC/IEEE 42010:2022 (second edition, November 2022) specifies how an architecture description (AD) is structured and expressed. It covers architecture description frameworks, languages, viewpoints and model kinds. It does not prescribe a method, notation or tool [2], [3]. The core concepts of the AD are the entity of interest, its stakeholders and their concerns, viewpoints that frame the concerns, views that apply the viewpoints, correspondences between elements, and the architecture decisions with their rationale.

### 2.1 Entity of interest, stakeholders and concerns

The entity of interest is the OpenLesson system (D1).

| Stakeholder | Main concerns | Views that address them |
|---|---|---|
| Teachers (observed teachers and observers) | Ease of use on a PC and a phone, privacy of reviews, a fair and faithful AI summary about their lesson | D1, D4, ADR-2, ADR-3 |
| Methodologists (Academic-Methodological Department, the client) | Control of deadlines and attendance, a faithful AI summary of the reviews, less manual work, rules of the open-lesson regulation | D1, D4 |
| Administrator | Settings, email delivery, recovery after errors | D2, D3, ADR-1 |
| Deans and university leadership | Analytics limited to the right scope | D1, D3 |
| AITU IT department | Hosting, sign-in through Entra ID, personal data stays in Kazakhstan | D1, D2, ADR-2, Section 3 |
| Supervisor and course team | Traceability, justified decisions, feasibility | All views, H, E |
| Development team | Effort, testability, the riskiest part | D2, D3, F, ADR-1 |

### 2.2 Viewpoints and views

| Viewpoint (model kind) | Concerns it frames | View in PA2 |
|---|---|---|
| Context (C4 level 1) | Scope, users, external dependencies, which data leaves the system | D1 |
| Container (C4 level 2) | Run-time parts, technology, communication protocols, location of the riskiest part | D2 |
| Component (C4 level 3) | Responsibilities of modules, dependencies, testability | D3 |
| Behaviour (UML 2 sequence diagram) | Order of steps in time, automated jobs, handling of an LLM failure | D4 |
| Information (entity-relationship, crow's foot) | Stored data, keys, personal data, the AI outputs | D5 |

Each view has a title, the notation, a legend and labelled relationships ([D_architecture.md](D_architecture.md), Section 1).

### 2.3 Correspondences and rationale

| AD element named in the standard | Where it is |
|---|---|
| Correspondences between views | [D_architecture.md](D_architecture.md), Section 4 (D1 to D5 against each other, the code, the PoC and Sketch 5) |
| Correspondences between requirements and the architecture | [H_traceability.md](H_traceability.md): requirement, backlog item, component, test |
| Architecture decisions and rationale | [E_adr/](E_adr/README.md): ADR-1 to ADR-3, each with options, justification tied to requirement IDs, and costs |
| Architecture description framework | The C4 model for D1 to D3, with UML and ER for D4 and D5 |

## 3. Check of the national requirements

**Status: draft prepared by the team on 22 December 2026. To be checked with the supervisor, Yersultan Tulebayev, by 3 January 2027 (Day 7).** The check can be done by correspondence (confirmed by the course lecturer on 25 December 2026). The column "Supervisor decision" is filled in from the answer of the supervisor. Laws are cited by number and date. The team read secondary summaries for the 2025 and 2026 changes [8], [9], [10], so the exact articles must be confirmed in the official texts on adilet.zan.kz.

| # | Requirement | Source | Why it applies | How OpenLesson meets it | Open action | Supervisor decision |
|---|---|---|---|---|---|---|
| N-1 | Personal data of citizens is stored in databases on the territory of Kazakhstan (Article 12) | Law No. 94-V of 21 May 2013 "On Personal Data and Their Protection" [4], still in force after the Digital Code [8] | Staff names, emails and reviews are personal data | The database and the files are on an AITU server (D2). No cloud database. | AITU IT confirms the hosting place | |
| N-2 | Consent and purpose of processing, transfer of personal data abroad | Law No. 94-V [4] | Review texts sent to the OpenAI API would leave Kazakhstan | Local LLM by default (NFR-4, ADR-2). The cloud is used for Kazakh only with written consent of the client. The PoC and tests use synthetic data. | Privacy notice on the sign-in page, consent text for the pilot and the RQ1 and RQ2 studies | |
| N-3 | No decision based only on automated processing that affects the rights of the subject | Amendments to Law No. 94-V in force in 2026 [9], [10] | An AI summary of reviews about a teacher | The summary is a recommendation (FR-22). The teacher and the methodologist read the reviews themselves. The summary is not used for staff evaluation. | Write this rule into the user guide and the summary page | |
| N-4 | Content made by an AI system is labelled for the user, in a visible and a machine-readable form | Law No. 230-VIII of 17 November 2025 "On Artificial Intelligence", in force from 18 January 2026 [5] | AI summaries, plan analyses and invitation texts | `AIAnalysis.provider` and `model` are stored and returned by the API (machine-readable). The lesson page shows the provider of each analysis. | Add a clear "generated by AI" label to every AI text (part of PB-02) | |
| N-5 | Kazakh is the state language, Russian is officially used alongside it | Law No. 151-I of 11 July 1997 "On Languages in the Republic of Kazakhstan", Articles 4 and 5 [6] | A university system used by all staff | Interface, emails and API messages in Kazakh, Russian and English (NFR-5, FR-17). Kazakh is the first language in the switch. | Native-speaker review of the Kazakh texts (R-7) | |
| N-6 | Rules for information systems of organisations | Digital Code No. 255-VIII of 9 January 2026, in force from 12 July 2026 [7], and Law No. 418-V of 24 November 2015 "On Informatization" | OpenLesson would run as an information system of AITU | Not assessed by the team | Supervisor and AITU IT decide if registration or certification applies to a university pilot | |
| N-7 | National standard for project documentation | GOST 34 series or the ST RK standards, as required by the university | The diploma project may require a national format | PA2 uses the IEEE template of the course | Supervisor states which format the diploma requires | |
| N-8 | Licences and permissions | Licences of the dependencies and assets | Open-source libraries, the `qwen2.5:7b` model, the campus map based on aitumap, the university logo | The backend libraries are under MIT, BSD or MIT-CMU (Pillow) licences, checked from the package metadata on 22 Dec 2026. The frontend libraries (React, TanStack Query, Recharts, Tailwind CSS, Vite) are under MIT. Qwen2.5-7B is published under Apache 2.0. | Written permission for the aitumap map data and the AITU logo | |

Record of the check (by correspondence or at a meeting):

| Field | Value |
|---|---|
| Date and form (message or meeting) | |
| Participants | Yersultan Tulebayev (supervisor), Dana Shokobalinova, Nurdaulet Saparbekov, Amina Sergazina |
| Result | |
| Changes to the requirements or the backlog | |
| Supervisor signature, or the message of the supervisor attached | |

## 4. AI Use Statement

This statement goes into the "AI Use Statement" section of the report. The key prompts are kept in [I_ai_log.md](I_ai_log.md).

| AI tool | Purpose | Parts of the work |
|---|---|---|
| Claude (Anthropic), model Claude Opus 5.5, in Claude Code in Visual Studio Code | Drafting text, code and diagrams, and checking the drafts against the code of the repository | Drafts of the SRS (A), the backlog and the generated tables (B, C, G, H, through `tools/build_tables.py`), the diagrams and their generators (D), the ADR drafts (E), the PoC code, tests and report (F), and this component (I). The pre-check column `precheck_claude` in the PoC rating sheets. |
| qwen2.5:7b (Alibaba Cloud, through Ollama) and gpt-4o-mini (OpenAI) | Not authoring tools. They are the models under test in the product feature FR-22 and in the PoC. | PoC outputs in `F_poc/results/` |

How the team controlled the AI output:

* Every fact about the system (routes, settings, timings, entities) was checked against the code in `backend/app` and `frontend/src`. Four SRS statements were corrected this way before release: the sign-out result of FR-1, the HTTP status of FR-13, the reminder timing of FR-15 and the trigger of FR-22.
* The pre-check by Claude in the PoC is not the result. The result needs the independent ratings of two team members (Dana and Amina), as the pass condition of Sketch 4 says.
* Rates and prices in the risk register were checked on the cited web pages, not taken from the model.
* Each member can explain the part they defend at the design review (ADR and risk), as Section 7.4 of the assignment requires.

The team adds here any other AI tool used before submission (for example a tool used to edit the slides or the speech), with its purpose.

## 5. Declaration (draft)

The assignment (Section 6.5) asks for the signed declaration of Section 10, but Section 10 is not in the PDF of the assignment that the team received. Until the course gives its own text, the team uses this draft.

> We declare that this PA2 package is our own work. All sources and all AI tools that we used are named in the report and in this file. Results that are not yet final, such as the PoC verdict before the team ratings, are marked as such. Each of us can explain the part of the package that we defend.

| Name | Group | Signature | Date |
|---|---|---|---|
| Dana Shokobalinova | SE-2402 | | |
| Nurdaulet Saparbekov | SE-2402 | | |
| Amina Sergazina | SE-2402 | | |

## References

[1] International Organization for Standardization. "ISO/IEC/IEEE 29148:2018 Systems and software engineering, Life cycle processes, Requirements engineering." Accessed Dec. 22, 2026. [Online]. Available: https://www.iso.org/standard/72089.html

[2] International Organization for Standardization. "ISO/IEC/IEEE 42010:2022 Software, systems and enterprise, Architecture description." Accessed Dec. 22, 2026. [Online]. Available: https://www.iso.org/standard/74393.html

[3] iTeh Standards. "ISO/IEC/IEEE 42010:2022, sample pages." Accessed Dec. 22, 2026. [Online]. Available: https://cdn.standards.iteh.ai/samples/74393/fc7b7f103d8446a4b87a3261e31370d3/ISO-IEC-IEEE-42010-2022.pdf

[4] Republic of Kazakhstan. "On Personal Data and Their Protection," Law No. 94-V, May 21, 2013. [Online]. Available: https://adilet.zan.kz/eng/docs/Z1300000094

[5] Tengrinews. "Tokayev signs law on artificial intelligence." Accessed Dec. 22, 2026. [Online]. Available: https://en.tengrinews.kz/news_overview/Tokayev-signs-law-on-artificial-intelligence-270147

[6] Republic of Kazakhstan. "On Languages in the Republic of Kazakhstan," Law No. 151-I, July 11, 1997. [Online]. Available: https://adilet.zan.kz/eng/docs/Z970000151_

[7] Republic of Kazakhstan. "Digital Code of the Republic of Kazakhstan," No. 255-VIII, Jan. 9, 2026. [Online]. Available: https://adilet.zan.kz/eng/docs/K2600000255

[8] UPPERSETUP. "Personal data and localisation in Kazakhstan in 2026." Accessed Dec. 22, 2026. [Online]. Available: https://uppersetup.com/en/blog/personal-data-and-localisation-in-kazakhstan-in-2026-law-no

[9] Morgan Lewis. "Republic of Kazakhstan data protection law amendments in 2026," Jul. 2026. [Online]. Available: https://www.morganlewis.com/pubs/2026/07/republic-of-kazakhstan-data-protection-law-amendments-in-2026

[10] Rödl and Partner. "Kazakhstan: personal data regulation," Aug. 27, 2026. [Online]. Available: https://www.roedl.com/en/insights/kazakhstan-personal-data-regulation/
