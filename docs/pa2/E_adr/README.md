# E. Architecture decision records

| ADR | Decision | Requirements in the context | Rejected options | Main cost or limitation | Defended by |
|---|---|---|---|---|---|
| [ADR-1](ADR-1-modular-monolith-in-process-jobs.md) | One FastAPI process with in-process scheduled jobs (APScheduler) and a database email outbox | FR-7, FR-8, FR-10, FR-15, FR-18, FR-22, NFR-7 | Celery with Redis and beat, operating system cron | One Uvicorn worker only, a slow AI call delays the cycle | Nurdaulet Saparbekov |
| [ADR-2](ADR-2-ai-provider-abstraction.md) | One OpenAI-compatible AI client with a JSON schema, a rule-based fallback and a provider per language, local by default, Kazakh not sent to qwen2.5:7b | FR-22, FR-23, FR-24, NFR-4, NFR-8 | Cloud only, local only, no LLM | Summaries in Kazakh are rule-based until a model passes, the provider per language is not built yet | Dana Shokobalinova |
| [ADR-3](ADR-3-react-spa-with-typed-i18n.md) | A React single-page app over the REST API, with typed dictionaries in Kazakh, Russian and English | NFR-1, NFR-5, NFR-6, FR-17, FR-21 | Server-rendered Jinja2 pages with htmx | Larger first load (459 KB main chunk before gzip), two sets of texts | Amina Sergazina |

Each record has a context that cites requirement IDs, at least two options, a decision, a justification tied to the requirements, and its costs and limitations. Format: context, options, decision, justification, consequences, links.
