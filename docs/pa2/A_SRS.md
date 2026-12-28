# A. Software Requirements Specification (SRS)

**Project.** OpenLesson, a platform for planning, monitoring and analysing faculty open lessons at Astana IT University (AITU)
**Team.** Dana Shokobalinova, Nurdaulet Saparbekov, Amina Sergazina (SE-2402). **Supervisor.** Yersultan Tulebayev
**Version.** 1.1, 28 December 2026: updated to the code of 26 and 27 December (Section 7.1). Version 1.0 of 22 December was submitted in the LMS. **Source.** Sketch 1 and Sketch 2 of the Project Sketch (18 December 2026)
**Structure.** Follows the SRS outline of ISO/IEC/IEEE 29148 (see [I_standards_ai_statement.md](I_standards_ai_statement.md))

## 1. Introduction

### 1.1 Purpose
This SRS turns the rough requirements R1 to R16 of Sketch 2 into testable requirements. Every requirement has an identifier, a type, a MoSCoW priority, an acceptance criterion that a test can pass or fail, and a test identifier. The test identifiers are listed in Section 5. Backlog items and architecture components that implement each requirement are listed in [H_traceability.md](H_traceability.md).

### 1.2 Scope
OpenLesson covers the full cycle of an open lesson. The cycle runs from the schedule import, through the materials, deadlines, invitation poster, attendance and peer reviews, to the AI summary and the analytics. The client is the Academic-Methodological Department of AITU. The scope is the same as in the project charter:
* **In scope.** Eight modules (staff and structure, schedule, materials and deadlines, invitations, attendance, feedback, AI assistant, analytics). Five roles. Kazakh, Russian and English.
* **Out of scope.** Native mobile apps, video recording of lessons, autonomous AI decisions, and synchronisation with the AITU Digital University system. AI output is a recommendation only.

### 1.3 Definitions
| Term | Meaning |
|---|---|
| Open lesson | A lesson that colleagues observe and review. Each teacher gives at least one per academic year. |
| Observed teacher | The teacher who gives the open lesson. |
| Observer | A colleague who attends the lesson and writes a review. |
| Materials | The lesson plan (.doc, .docx or .pdf) and the presentation (.ppt or .pptx). |
| Materials deadline | 7 days before the lesson at 18:00 by default (`deadline_days`, `deadline_time` in `app_settings`). |
| Missed-deadline policy | `auto` (annul), `admin_confirm` (administrator decides) or `grace` (48 h of extra time), in the setting `annul_policy`. |
| Review | Scores from 1 to 5 on the active criteria (8 by default) plus three text fields: strengths, improvements and comment. |
| AI summary | The result of `summarize_feedback` in `backend/app/services/ai.py`. It has the fields summary, sentiment, strengths, improvements and recommendations (schema `FeedbackSummary`). |
| Invented point | A statement in an AI summary that no review and no score supports. |
| SUS | System Usability Scale, a 10-item questionnaire with a score from 0 to 100. |
| MVP | All requirements with the priority Must. |

### 1.4 References
Project charter and PA1 report. Project Sketch, 18 December 2026 (`capstone/week2/`). Technical specification of the client (`ТЕХНИЧЕСКОЕ ЗАДАНИЕ Open lesson .docx`). ISO/IEC/IEEE 29148:2018, public overview. Design system `DESIGN.md`.

## 2. Overall description

### 2.1 Product perspective
OpenLesson is a web application. A React single-page application talks to a FastAPI REST API. The API stores data in a relational database through SQLAlchemy and keeps files in a file store. Three outside systems are used: Microsoft Entra ID (sign-in), a mail service (Microsoft 365 through SMTP or Graph) and an LLM provider (OpenAI API or a local Ollama server). The containers are shown in [D_architecture.md](D_architecture.md).

### 2.2 User classes
| Role in code (`Role` in `backend/app/models.py`) | User | Main goals (Sketch 1) |
|---|---|---|
| `teacher` | AITU faculty member, as observed teacher and as observer | upload materials, find lessons, check in, review, read reviews and reply |
| `methodist` | Staff of the Academic-Methodological Department | import and approve the schedule, set deadlines and reminders, confirm attendance, track missing reviews, read the AI summary of the reviews |
| `admin` | System administrator | staff and structure, all settings including the missed-deadline policy, lessons added by hand and academic years, missed-deadline decisions, criteria, automation run, email outbox |
| `dean` | Dean or deputy dean of one school | lessons, analytics and reports of the own school, campus map |
| `leadership` | University leadership | analytics and reports of all schools, full schedule including drafts |

### 2.3 Constraints
* C-1. Staff sign in only with their university Microsoft account (no local passwords).
* C-2. Personal data of staff and review texts are processed under the Law of the Republic of Kazakhstan "On Personal Data and Their Protection" (No. 94-V, 21 May 2013).
* C-3. The team has 32 hours per week until the end of the course (Sketch 6). The MVP must fit this capacity (see [G_effort_sprint_plan.md](G_effort_sprint_plan.md)).
* C-4. Python 3.12 or later and FastAPI on the server, React with TypeScript in the browser. These are the PA1 baseline stack.

### 2.4 Assumptions and dependencies
* AS-1. The AITU IT department registers the application in Microsoft Entra ID before the pilot (risk R-3).
* AS-2. 5 to 8 teachers and methodologists take part in the usability sessions (risk R-1).
* AS-3. A server with at least 8 GB of GPU memory, or an OpenAI API key, is available for the AI summaries (risks R-2 and R-5).

## 3. Functional requirements

Priority uses MoSCoW: **M** Must (MVP), **S** Should, **C** Could. Won't items are listed in Section 3.10.

### 3.1 Sign-in and staff
| ID | Requirement | Type | Priority | Acceptance criterion | Test ID | Source |
|---|---|---|---|---|---|---|
| FR-1 | Staff sign in with their Microsoft university account through OpenID Connect and sign out. | Functional, access | M | With OIDC configured, `GET /api/auth/login` redirects to the Entra ID authorize endpoint. A callback with a valid ID token from an allowed domain creates a session, and `GET /api/auth/me` returns the user's full name and email. A token from a domain outside `allowed_email_domains` redirects to `/login?error=...` and creates no session. After `POST /api/auth/logout`, `GET /api/auth/me` returns HTTP 401. | TC-01, TC-02, TC-32 | R11, Entra ID goals 1 and 2 |
| FR-2 | The administrator imports the staff directory from a JSON or CSV file and maintains schools and departments. | Functional, staff | M | Importing the same staff first as JSON and then as CSV gives the same number of users (no duplicates). A malformed file returns HTTP 400 and changes no record. `POST /api/schools` and `POST /api/departments` return 201 for an administrator and 403 for a teacher. | TC-03, TC-04, TC-05, TC-33 | Admin goal 1 |

### 3.2 Schedule
| ID | Requirement | Type | Priority | Acceptance criterion | Test ID | Source |
|---|---|---|---|---|---|---|
| FR-3 | The methodologist downloads the Excel schedule template and imports the filled template for a trimester. | Functional, schedule | M | `GET /api/schedule/template` returns an .xlsx file. Importing a filled template creates one draft lesson per valid row. A row with an unknown teacher or a bad date is reported with its row number and creates no lesson. | TC-06, TC-07 | R1, Methodologist goal 1 |
| FR-4 | The methodologist approves the trimester schedule. Approval publishes the lessons and sets their materials deadlines. | Functional, schedule | M | After `POST /api/trimesters/{id}/approve`, every draft lesson of the trimester has the status `scheduled` and a deadline at `deadline_days` before the lesson at `deadline_time`. Before approval a teacher does not see the drafts, and leadership and managers do. | TC-06, TC-23 | R1, Methodologist goal 2, Leadership goal 4 |
| FR-5 | Every staff member browses the schedule of approved lessons with filters, and sees only the public status of a colleague's lesson. | Functional, schedule | M | `GET /api/lessons` filtered by status, school or date returns only matching lessons. For a colleague's lesson with a missed deadline the response shows the public status and no violation. For an annulled lesson the colleague sees "annulled" without the reason. | TC-08, TC-09, TC-10 | Teacher goal 2 |

### 3.3 Materials and deadlines
| ID | Requirement | Type | Priority | Acceptance criterion | Test ID | Source |
|---|---|---|---|---|---|---|
| FR-6 | The observed teacher uploads the lesson plan and the presentation, each up to 50 MB, and the lesson shows the progress "1 of 2" or "2 of 2". | Functional, materials | M | A .docx plan and a .pptx presentation are accepted. After both uploads the lesson status is `materials_ready`. A 51 MB file returns HTTP 413, a file with another extension returns HTTP 400, and an upload by another teacher or by a methodologist returns HTTP 403. The administrator may upload for the teacher. | TC-11, TC-34, TC-40, TC-50 | R3, Teacher goal 1 |
| FR-7 | The system reminds the teacher by email and in-app notification before the materials deadline. | Functional, automation | M | With default settings, the automation cycle creates one `pre_reminder` 10 days before the lesson and one `reminder` 7 days before it. A second run of the cycle on the same day creates no duplicate. | TC-11 | R2, Mail service goal 1 |
| FR-8 | When the deadline passes without both files, the system applies the configured missed-deadline policy, and the administrator can decide on the lesson. | Functional, automation | M | Policy `auto`: the lesson becomes `annulled` and the teacher and the administrator are notified. Policy `admin_confirm`: the lesson becomes `violation`, and the administrator can extend the deadline, confirm, annul or restore it. Policy `grace`: the lesson stays open for `grace_hours` (48) and is annulled after that if files are still missing. | TC-12, TC-13, TC-14 | R4, Admin goal 3, Mail service goal 3 |
| FR-9 | The methodologist sets the deadline rules (days before the lesson, time of day), the reminder days, the review period and the poster theme. The administrator sets these and all other settings, such as the missed-deadline policy and the check-in window. | Functional, settings | S | `PUT /api/settings` by a methodologist with only these keys stores them. A request of a methodologist with any other key returns HTTP 403 and stores nothing. Reminder days that are not ascending and an unknown poster theme return HTTP 400. A lesson approved after the change gets the deadline computed from the new values. A teacher gets HTTP 403 on `GET /api/settings`. | TC-23, TC-35, TC-40, TC-49 | Admin goal 2 |

### 3.4 Invitations
| ID | Requirement | Type | Priority | Acceptance criterion | Test ID | Source |
|---|---|---|---|---|---|---|
| FR-10 | The system creates an invitation poster with a QR code for every confirmed lesson and emails it to the faculty mailing list once. | Functional, invitations | M | `poster_days` (3) days before a lesson with materials, the cycle stores a PNG and a PDF poster and queues one email with the poster to every faculty member. A second run sends nothing new. An annulled lesson gets no poster. | TC-11, TC-12 | R5, Mail service goal 2 |

### 3.5 Attendance
| ID | Requirement | Type | Priority | Acceptance criterion | Test ID | Source |
|---|---|---|---|---|---|---|
| FR-11 | When QR check-in is enabled, an observer checks in by scanning the lesson QR code. | Functional, attendance | S | With `qr_checkin_enabled` true, `POST /api/checkin/{token}` between 30 minutes before the start and 120 minutes after the end creates an attendance record with source `qr` that waits for confirmation. Outside this window, or with the setting off, the request is refused. | TC-16 | R6, Teacher goal 3 |
| FR-12 | The methodologist enters, confirms or rejects the attendance of observers. Only confirmed observers get a review form. | Functional, attendance | M | A manager adds observers with `POST /api/lessons/{id}/attendance` and confirms the list. A teacher who is not a manager gets HTTP 403. An observer without confirmed attendance gets HTTP 403 on the review form. | TC-15, TC-17 | R6, Methodologist goal 4 |

### 3.6 Feedback
| ID | Requirement | Type | Priority | Acceptance criterion | Test ID | Source |
|---|---|---|---|---|---|---|
| FR-13 | A confirmed observer submits a review with a score from 1 to 5 on every active criterion and written comments within `feedback_days` (3) after the lesson. | Functional, feedback | M | A review with all scores submits, and the average uses only the submitted scores. Submitting with a criterion not rated, or with all text fields empty, returns HTTP 400. After submission the observed teacher cannot change it (HTTP 403). | TC-11, TC-17, TC-18 | R7, Teacher goal 4 |
| FR-14 | The observed teacher reads all submitted reviews of the lesson and replies to each reviewer. | Functional, feedback | M | `GET /api/feedback/received` lists only the teacher's submitted reviews. The lesson average is the same on the lesson card, in the review list and in the PDF. A reply by the teacher returns 201, and a reply by another observer returns 403. The teacher sees the reviews without the AI summary (FR-22). | TC-11, TC-19, TC-20, TC-48 | R8, Teacher goal 5, Mail service goal 3 |
| FR-15 | The methodologist sees which reviews are still missing, and the system reminds observers. | Functional, feedback | S | `GET /api/feedback-control` lists every lesson with pending reviews and the names of the observers who have not submitted. The cycle sends a `feedback_reminder` to each observer who has not submitted, 1 and 2 days after the review form opens (`feedback_reminder_days`), once each. | TC-11, TC-37 | Methodologist goal 5 |
| FR-16 | The administrator adds, renames (Kazakh, Russian, English), reorders and deactivates review criteria. | Functional, feedback | S | `POST` and `PUT /api/feedback/criteria` work for an administrator and return 403 for a teacher. A deactivated criterion is absent from new forms, and the scores of reviews already submitted do not change. | TC-36 | Admin goal 4 |

### 3.7 Notifications and email
| ID | Requirement | Type | Priority | Acceptance criterion | Test ID | Source |
|---|---|---|---|---|---|---|
| FR-17 | Each user receives in-app notifications and emails in the language chosen in the profile (Kazakh, Russian or English). | Functional, notifications | M | After `PUT /api/auth/me/language` with `en` or `kk`, the API messages and the next notifications and emails of that user are in that language. | TC-21, TC-22 | Mail service goals 1 to 3, R15 |
| FR-18 | All emails go through a database outbox. Failed emails are retried, and the administrator sees the status and resends an email. | Functional, notifications | S | A failed send keeps the email in the outbox with an increased attempt count, up to `email_max_attempts` (5). `GET /api/emails` shows the status. `POST /api/emails/{id}/retry` by an administrator queues it again. | TC-11, TC-38 | Admin goal 5 |

### 3.8 Analytics and map
| ID | Requirement | Type | Priority | Acceptance criterion | Test ID | Source |
|---|---|---|---|---|---|---|
| FR-19 | Leadership and managers see analytics of all schools with a comparison by participation and average score. A dean sees the analytics of the own school only. | Functional, analytics | M | `GET /api/analytics` for leadership returns all schools. For a dean it returns only the dean's school, even when another `school_id` is passed. A teacher gets HTTP 403. | TC-07, TC-23, TC-39 | R10, Dean goals 1 and 2, Leadership goals 1 and 2 |
| FR-20 | Users with analytics access export a report as .xlsx or .pdf with the same scope as the screen. | Functional, analytics | S | `GET /api/reports/export?format=xlsx` and `format=pdf` return a file with the right content type. A dean's export contains only the own school. | TC-07, TC-39 | R10, Dean goal 3, Leadership goal 3 |
| FR-21 | The lesson page shows the lesson room on the campus map. | Functional, map | C | For 10 room codes from the schedule, the map highlights the right building and floor (scripted manual check). | TC-44 | Dean goal 4 |

### 3.9 AI assistant
| ID | Requirement | Type | Priority | Acceptance criterion | Test ID | Source |
|---|---|---|---|---|---|---|
| FR-22 | When the review window closes, or on request of a methodologist or an administrator (`POST /api/lessons/{id}/ai/feedback`), the AI service summarises all submitted reviews of the lesson in the fields of `FeedbackSummary`, marked as a recommendation. The summary is a tool of the staff (methodologist, administrator, dean of the school, leadership), written in the methodologist's language, or on request in the language of the person who asks. The observed teacher reads the reviews and does not get the summary. If the LLM fails, the rule-based summary is stored. | Functional, AI | M | When the automation cycle closes the review window of a lesson with at least one submitted review, an analysis of kind `feedback` exists and the teacher gets a `feedback_results` notification. A schema-valid LLM answer is stored with provider `local_llm` or `openai`. An answer that breaks the schema, an HTTP error or a timeout of `ai_timeout` (120 s) stores the rule-based summary with provider `local` and the error text. `GET /api/lessons/{id}/feedback` returns the summary to the staff and `ai_summary: null` to the teacher, and the request endpoint returns HTTP 403 to the teacher. | TC-11, TC-25, TC-26, TC-27, TC-30, TC-47, TC-48 | R9, LLM goal 1, SC3, usability test of 11 December 2026 (finding 3) |
| FR-23 | After the lesson plan is uploaded, the AI service analyses it and gives a readiness score from 0 to 100 with five sections. | Functional, AI | S | After a plan upload an analysis of kind `plan` exists with a score from 0 to 100 and exactly 5 sections. | TC-11 | LLM goal 2 |
| FR-24 | The AI service drafts the invitation text for the poster. | Functional, AI | C | The answer has `invitation_text` and `short_description`. A local server without JSON schema support is called again in JSON mode. | TC-24 | LLM goal 3 |

### 3.10 Won't (this course)
| ID | Requirement | Reason |
|---|---|---|
| W-1 | Native mobile apps | Out of the charter scope. The web app is responsive. |
| W-2 | Video recording of lessons | Out of scope, and it needs consent of students. |
| W-3 | Synchronisation with AITU Digital University | No API access during the course. Staff come from the file import (FR-2). |
| W-4 | AI decisions without a person (for example automatic annulment from AI output) | Out of scope. AI output is a recommendation only. |

## 4. Non-functional requirements

| ID | Requirement | Type | Priority | Acceptance criterion (measurable) | Test ID | Source |
|---|---|---|---|---|---|---|
| NFR-1 | Teachers and methodologists can complete the five key tasks without help. | Quality, usability | M | In moderated sessions with 5 to 8 staff, the task success rate over the five key tasks is at least 90% and the mean SUS score is at least 70. | TC-45 | R12, SC1, SC2, RQ1 |
| NFR-2 | Each role can open only the data allowed for that role. | Quality, security | M | A role matrix test calls every protected endpoint with each of the five roles and an anonymous client. All responses match the expected matrix (0 mismatches). A dean gets only the own school. | TC-15, TC-23, TC-39, TC-40, TC-48, TC-50 | R13 |
| NFR-3 | OpenLesson stores no staff passwords, and the demo sign-in cannot run in production. | Quality, security | M | The database schema has no password column. With `ENVIRONMENT=production` the application refuses to start while `DEV_LOGIN_ENABLED` is true or the default secret key is set. | TC-41 | R11, Entra ID goal 3 |
| NFR-4 | Review texts can be summarised without leaving the university network. | Quality, privacy | M | With `AI_PROVIDER=local`, the AI service sends requests only to the configured local base URL, and the prompt contains the review texts but no reviewer names. | TC-28 | R14 |
| NFR-5 | Every screen and every system message is available in Kazakh, Russian and English. | Quality, language | M | The i18n check finds 0 keys that exist in one of `frontend/src/i18n/kk`, `ru`, `en` and are missing in another. The backend tests for English and Kazakh messages pass. | TC-21, TC-22, TC-42 | R15, SC4 |
| NFR-6 | The schedule and the lesson page open quickly under the expected load. | Quality, performance | S | In a 5-minute load test with 50 concurrent virtual users on the university network, `GET /api/lessons` and `GET /api/lessons/{id}` have a 95th percentile response time of at most 2 s and an error rate below 1%. | TC-43 | R16 |
| NFR-7 | Scheduled jobs are safe to repeat. | Quality, reliability | M | Running the automation cycle twice for the same moment creates no duplicate notification, email or poster. An email that fails is retried up to 5 times before it is marked failed. | TC-11, TC-38 | R2, R5 |
| NFR-8 | AI summaries stay faithful to the reviews. | Quality, AI faithfulness | M | In the Sketch 4 experiment all outputs match the JSON schema and the two team raters find 0 invented points. In the RQ2 evaluation (10 sets of 3 reviews, 2 raters) there are 0 invented points and the mean usefulness is at least 4 of 5. | TC-47, TC-46 | R9, SC3, RQ2 |

## 5. Verification: test catalogue

Status: **E** exists and passes (51 of 51 backend tests and 6 of 6 PoC tests passed on 28 December 2026, on the code of commit f741c76), **P** planned, with the sprint in [G_effort_sprint_plan.md](G_effort_sprint_plan.md).

| Test ID | Test (file::function or protocol) | Kind | Status |
|---|---|---|---|
| TC-01 | `backend/tests/test_auth.py::test_logout_ends_the_session` | API | E |
| TC-02 | `backend/tests/test_import_reports.py::test_dev_login_and_me` | API | E |
| TC-03 | `backend/tests/test_directory.py::test_import_json_then_csv_is_idempotent` | API | E |
| TC-04 | `backend/tests/test_directory.py::test_bad_directory_file` | API | E |
| TC-05 | `backend/tests/test_directory.py::test_dev_login_by_id_for_directory_user_without_email` | API | E |
| TC-06 | `backend/tests/test_import_reports.py::test_schedule_import_and_approval` | API | E |
| TC-07 | `backend/tests/test_import_reports.py::test_template_and_reports` | API | E |
| TC-08 | `backend/tests/test_colleague_view.py::test_colleague_sees_only_the_public_status` | API | E |
| TC-09 | `backend/tests/test_colleague_view.py::test_status_filter_does_not_reveal_a_missed_deadline` | API | E |
| TC-10 | `backend/tests/test_colleague_view.py::test_colleague_learns_that_a_lesson_is_annulled_but_not_why` | API | E |
| TC-11 | `backend/tests/test_lifecycle.py::test_full_cycle` | API and scheduler | E |
| TC-12 | `backend/tests/test_lifecycle.py::test_auto_annulment_notifies_responsible` | Scheduler | E |
| TC-13 | `backend/tests/test_lifecycle.py::test_admin_confirm_policy_and_restore` | API and scheduler | E |
| TC-14 | `backend/tests/test_lifecycle.py::test_grace_policy` | Scheduler | E |
| TC-15 | `backend/tests/test_lifecycle.py::test_attendance_rules` | API | E |
| TC-16 | `backend/tests/test_lifecycle.py::test_qr_checkin_is_optional` | API | E |
| TC-17 | `backend/tests/test_lifecycle.py::test_feedback_only_for_registered_visitors` | API | E |
| TC-18 | `backend/tests/test_feedback_scores.py::test_scoring_rules` | Unit | E |
| TC-19 | `backend/tests/test_feedback_scores.py::test_every_screen_shows_the_same_average` | API | E |
| TC-20 | `backend/tests/test_feedback_scores.py::test_received_feedback_lists_only_my_submitted_reviews` | API | E |
| TC-21 | `backend/tests/test_lifecycle.py::test_english_messages_and_notifications` | API | E |
| TC-22 | `backend/tests/test_lifecycle.py::test_kazakh_messages_and_notifications` | API | E |
| TC-23 | `backend/tests/test_lifecycle.py::test_permissions_and_drafts` | API | E |
| TC-24 | `backend/tests/test_ai_llm.py::test_local_llm_falls_back_to_json_mode` | Unit, mocked LLM | E |
| TC-25 | `backend/tests/test_ai_llm.py::test_openai_needs_a_key_and_rejects_bad_answers` | Unit, mocked LLM | E |
| TC-26 | `docs/pa2/F_poc/tests/test_poc.py::test_valid_answer_is_stored_as_an_llm_summary` | PoC, mocked LLM | E |
| TC-27 | `docs/pa2/F_poc/tests/test_poc.py::test_invalid_answer_falls_back_and_fails_the_experiment` | PoC, mocked LLM | E |
| TC-28 | `docs/pa2/F_poc/tests/test_poc.py::test_prompt_goes_to_the_local_server_with_reviews_but_without_reviewer_names` | PoC, mocked LLM | E |
| TC-29 | `docs/pa2/F_poc/tests/test_poc.py::test_verdict_follows_the_sketch_4_rule` | PoC, unit | E |
| TC-30 | `docs/pa2/F_poc/tests/test_poc.py::test_language_detector_tells_kazakh_russian_and_english_apart` | PoC, unit | E |
| TC-31 | `docs/pa2/F_poc/tests/test_poc.py::test_rating_sheet_lists_every_statement_of_every_valid_output` | PoC, unit | E |
| TC-32 | `backend/tests/test_auth.py::test_oidc_callback_creates_session_only_for_allowed_domain` (mocked identity provider) | API | P, Sprint 1 |
| TC-33 | `backend/tests/test_directory.py::test_structure_is_admin_only` | API | P, Sprint 1 |
| TC-34 | `backend/tests/test_materials.py::test_upload_limits_and_progress` | API | P, Sprint 1 |
| TC-35 | `backend/tests/test_settings.py::test_settings_change_moves_the_deadline` | API | P, Sprint 2 |
| TC-36 | `backend/tests/test_feedback_scores.py::test_criteria_edit_keeps_submitted_scores` | API | P, Sprint 2 |
| TC-37 | `backend/tests/test_feedback_scores.py::test_feedback_control_lists_missing_reviews` | API | P, Sprint 2 |
| TC-38 | `backend/tests/test_outbox.py::test_outbox_retries_then_manual_resend` | Unit and API | P, Sprint 1 |
| TC-39 | `backend/tests/test_import_reports.py::test_dean_sees_only_own_school` | API | P, Sprint 2 |
| TC-40 | `backend/tests/test_role_rights.py::test_only_the_listed_roles_may` (role matrix) | API | E for 18 actions, the five roles and a second teacher. The other protected endpoints and the anonymous client: P, Sprint 2 |
| TC-41 | `backend/tests/test_auth.py::test_production_refuses_dev_login` | Unit | P, Sprint 1 |
| TC-42 | `frontend/scripts/check-i18n.mjs` (key parity of kk, ru, en, exit code 0) | Static check in CI | P, Sprint 2 |
| TC-43 | Load test LT-1, `tests/load/locustfile.py`, 50 users for 5 minutes | Performance | P, Sprint 2 |
| TC-44 | Manual test MT-1, campus map script with 10 room codes | Manual | P, Sprint 3 |
| TC-45 | Usability study UT-1 (RQ1 protocol: five tasks, 5 to 8 participants, SUS) | Study | P, Sprint 3 |
| TC-46 | RQ2 evaluation EV-1 (10 synthetic sets of 3 reviews, 2 raters) | Study | P, Sprint 3 |
| TC-47 | PoC experiment, `docs/pa2/F_poc/run_experiment.py` plus `evaluate.py` (Sketch 4 rule) | Experiment | E (first run), see [F_poc_report.md](F_poc_report.md) |
| TC-48 | `backend/tests/test_role_rights.py::test_the_ai_summary_is_for_the_staff_only` | API | E |
| TC-49 | `backend/tests/test_role_rights.py::test_a_foreign_key_changes_nothing` and `::test_wrong_values_are_rejected` | API | E |
| TC-50 | `backend/tests/test_role_rights.py::test_two_roles_add_up` | API | E |

## 6. Coverage of the Sketch 1 goals

| User or system | Goal (Sketch 1) | Requirements |
|---|---|---|
| Teacher | upload plan and presentation before the deadline | FR-6, FR-7 |
| Teacher | find colleagues' open lessons in the schedule | FR-5 |
| Teacher | check in to a colleague's lesson with a QR code | FR-11 |
| Teacher | submit a structured review | FR-13 |
| Teacher | read the reviews of the own lesson and reply | FR-14, FR-22 |
| Methodologist | import the trimester schedule from Excel | FR-3 |
| Methodologist | approve the schedule | FR-4 |
| Methodologist | monitor material deadlines and lesson statuses | FR-5, FR-7, FR-8 |
| Methodologist | confirm or reject attendance | FR-12 |
| Methodologist | track which reviews are missing | FR-15 |
| Administrator | import staff, maintain schools and departments | FR-2 |
| Administrator | set deadline rules and the missed-deadline policy | FR-9 |
| Administrator | decide on a lesson with a missed deadline | FR-8 |
| Administrator | edit the feedback criteria | FR-16 |
| Administrator | check the email outbox and resend | FR-18 |
| Dean | lessons and statuses of the own school | FR-5, FR-19, NFR-2 |
| Dean | analytics of the own school | FR-19 |
| Dean | export a report for the own school | FR-20 |
| Dean | find a lesson room on the campus map | FR-21 |
| Leadership | analytics of all seven schools | FR-19 |
| Leadership | compare schools | FR-19 |
| Leadership | export university reports | FR-20 |
| Leadership | full schedule including drafts | FR-4 |
| Microsoft Entra ID | authenticate staff through OpenID Connect | FR-1 |
| Microsoft Entra ID | return the name and the email | FR-1 |
| Microsoft Entra ID | keep staff passwords outside OpenLesson | NFR-3 |
| Mail service | reminders about material deadlines | FR-7, FR-17 |
| Mail service | invitations with the poster | FR-10 |
| Mail service | notices about missed deadlines and new reviews | FR-8, FR-14, FR-17 |
| LLM provider | summarise all reviews of a lesson as JSON | FR-22, NFR-8 |
| LLM provider | analyse an uploaded lesson plan | FR-23 |
| LLM provider | draft the text of an invitation | FR-24 |

All 32 goals of Sketch 1 are covered.

## 7. Changes from Sketch 2

| Sketch 2 | SRS | Change |
|---|---|---|
| R1 | FR-3, FR-4 | Split into import and approval, because they are tested separately. |
| R2 | FR-7 | Reminder days fixed at 10 and 7 days (defaults in `app_settings`). |
| R3 | FR-6 | Allowed file types added. |
| R4 | FR-8, FR-9 | The administrator's decision and the settings are separate requirements. |
| R5 | FR-10 | "Can email" made concrete: once, to the faculty mailing list, 3 days before. |
| R6 | FR-11, FR-12 | QR check-in is optional (Should), the manual sheet is Must. |
| R7, R8 | FR-13, FR-14 | Unchanged in meaning. |
| R9 | FR-22, NFR-8 | Fallback behaviour and faithfulness split into a function and a quality requirement. |
| R10 | FR-19, FR-20 | Analytics and export split. |
| R11 | FR-1, NFR-3 | Password rule moved to a security requirement. |
| R12 to R16 | NFR-1, NFR-2, NFR-4, NFR-5, NFR-6 | Each given a measurable condition. |
| new | FR-2, FR-5, FR-15 to FR-18, FR-21, FR-23, FR-24, NFR-3, NFR-7, NFR-8 | Added to cover every Sketch 1 goal. |

**Totals.** 24 functional requirements (15 Must, 7 Should, 2 Could), 8 non-functional requirements (7 Must, 1 Should), 4 Won't items.

### 7.1 Changes after the usability test of 11 December 2026

The client tested the system on 11 December 2026 (`docs/usability-findings.md`). The changes of issues DIP-53 and DIP-54 were merged on 26 and 27 December and are in this version:

| Requirement | Change in the code | New tests |
|---|---|---|
| FR-22 | The AI summary is for the staff, in the methodologist's language. The teacher no longer gets it, and only a methodologist or an administrator can request it. | TC-48 |
| FR-9 | The methodologist changes the deadlines, the reminders and the poster theme. The other settings stay with the administrator. | TC-49 |
| FR-6, NFR-2 | Materials are uploaded by the teacher of the lesson or by the administrator. Lessons by hand, academic years, the automation run and the email outbox are for the administrator only. Every role sees only its own sections. | TC-40 (18 actions), TC-50 |

Not in the code yet, so not in this SRS: the check of the reviews by the methodologist before they reach the teacher, the conclusion on the lesson with a draft from the AI summary, the mark "Read", the export of the conclusion (DIP-55, DIP-56) and the seasonal poster themes (DIP-57). They become requirements with acceptance criteria and backlog items when the team specifies them, and their hours are checked against the capacity of [G_effort_sprint_plan.md](G_effort_sprint_plan.md) then.
