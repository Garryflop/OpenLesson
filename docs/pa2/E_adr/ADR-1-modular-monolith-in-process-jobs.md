# ADR-1. One FastAPI process with in-process scheduled jobs and a database email outbox

| Field | Value |
|---|---|
| Status | Accepted |
| Date | 22 December 2026 |
| Owner (defends it at the design review) | Nurdaulet Saparbekov |
| Reviewed by | Dana Shokobalinova, Amina Sergazina |
| Components | `services.scheduler`, `services.automation`, `services.notify`, `services.email_backends`, model `EmailMessage` (D2, D3) |

## Context

A large part of OpenLesson runs without a user request, at a time set by the lesson date:

* FR-7. Reminders to the teacher 10 and 7 days before the lesson.
* FR-8. The missed-deadline policy when the materials deadline passes.
* FR-10. The invitation poster 3 days before the lesson, emailed to the faculty list once.
* FR-15. Review reminders 1 and 2 days after the review form opens.
* FR-22. The AI summary when the review window closes.
* FR-18. Every email goes through an outbox. A failed email is retried and the administrator sees its status.
* NFR-7. Scheduled jobs are safe to repeat. A second run for the same moment creates no duplicate notification, email or poster.

The constraints are the team and the load:

* C-3. The team has 32 hours per week. One member writes the backend.
* The unified schedule of 2026-2027 has 34 open lessons, which gives a few dozen emails a day at most.
* The university gives one server for the pilot.

## Options

| | Option A. One process, APScheduler and an outbox table | Option B. Celery workers with Redis and Celery beat | Option C. Operating system cron calling an endpoint or a script |
|---|---|---|---|
| How it works | `services.scheduler` starts a `BackgroundScheduler` inside the FastAPI process. It runs `automation.run_cycle` every 5 minutes and `notify.process_outbox` every minute, with `max_instances=1` and `coalesce=True`. Emails are rows of `EmailMessage` with `status`, `attempts`, `next_attempt_at` and `last_error`. | The API puts tasks on a Redis queue. Separate worker processes run them. Celery beat starts the periodic tasks. | A cron job (or the Windows Task Scheduler) calls `POST /api/automation/run` or a CLI script every 5 minutes. |
| Parts to deploy | 1 process and the database | API, Redis, at least 1 worker, beat | API and the cron entry on the host |
| Repeat safety (NFR-7) | From markers in the database (`pre_reminder_sent_at`, `reminder_sent_at`, `poster_sent_at`, `feedback_closed_at`) and the outbox status | Same markers needed, plus task deduplication | Same markers needed |
| Retries and visibility (FR-18) | Outbox table, `GET /api/emails`, `POST /api/emails/{id}/retry` | Celery retries, but the status lives in Redis, so an admin page needs extra work | Outbox table still needed |
| Tests | `run_cycle(db, now)` takes the time as an argument, so a test replays any moment in one process (TC-11 to TC-14) | Needs a broker or an eager mode in tests | Same as A, plus a host setting that the tests do not cover |
| Fit for 34 lessons a year | Enough | Far more than needed | Enough |

## Decision

Option A. OpenLesson runs as one FastAPI process. The scheduled jobs run inside it, and all emails go through the `EmailMessage` outbox table.

## Justification

* **NFR-7.** Repeat safety does not depend on the job runner. It comes from the markers in the database, which every option needs anyway. With them, the simplest runner is enough. `max_instances=1` and `coalesce=True` stop two cycles from overlapping inside the process. TC-11 runs the cycle twice for the same moment and checks that nothing is duplicated.
* **FR-18.** The outbox is a table, so the administrator page reads the status with a normal query. No broker state has to be exposed.
* **FR-7, FR-8, FR-10, FR-15, FR-22.** The jobs are plain functions. `run_cycle(db, now)` accepts any time, so the tests can check the 10-day, 7-day, 3-day and review-window rules without waiting. The same function runs on request through `POST /api/automation/run`.
* **C-3.** Option B adds Redis, workers and beat to deploy, monitor and back up. With 32 hours per week and one backend developer, this time is better spent on the Must items. The load (34 lessons a year) does not need a queue.
* **Reversible.** `run_cycle` and `process_outbox` take a database session and nothing else. If the load grows, a cron entry (Option C) or a Celery task (Option B) can call the same functions. No business code has to change.

## Consequences, costs and limitations

* **One worker only.** The API must run with one Uvicorn worker, or only one process may have `SCHEDULER_ENABLED=true`. With `--workers 4`, each worker starts its own scheduler. The markers stop most duplicates, but two processes can still send the same email if they run in the same second. The deployment guide must state this rule.
* **A slow AI call delays the cycle.** `lesson_logic.close_feedback` calls `ai.summarize_feedback` inside `run_cycle`. With the local LLM one call takes 17 to 34 s on the PoC laptop and up to `ai_timeout` (120 s). If several lessons close at once, the cycle runs longer than 5 minutes, and `coalesce=True` skips the missed runs. With 34 lessons a year this is rare. It is tracked as R-5.
* **No horizontal scaling.** A second server cannot share the jobs without the change described under "Reversible".
* **Restarts are safe but late.** A job does not survive a restart, but all state is in the database. The next cycle after a restart catches up on all overdue work.

## Links

Requirements FR-7, FR-8, FR-10, FR-15, FR-18, FR-22, NFR-7. Tests TC-11 to TC-14, TC-38. Risk R-5. Diagrams D2, D3, D4 (phases 2, 3, 5).
