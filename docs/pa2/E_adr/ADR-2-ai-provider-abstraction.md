# ADR-2. One OpenAI-compatible AI client with a schema, a rule-based fallback and a provider per language

| Field | Value |
|---|---|
| Status | Accepted on 22 December 2026. The provider for Kazakh is decided in PB-02 (Sprint 1, by 10 January 2027). |
| Owner (defends it at the design review) | Dana Shokobalinova |
| Reviewed by | Nurdaulet Saparbekov, Amina Sergazina |
| Components | `services.ai` (`_ask_llm`, `summarize_feedback`, `_local_feedback`), model `AIAnalysis` (D2 to D5, the riskiest part) |

## Context

* **FR-22.** When the review window closes, or on request, the AI service summarises all reviews of a lesson for the staff, in the methodologist's language or on request in the language of the person who asks, in the fields of `FeedbackSummary` (summary, sentiment, strengths, improvements, recommendations). If the LLM fails, a rule-based summary is stored. FR-23 and FR-24 use the same client for plan analysis and invitation texts.
* **NFR-4.** Review texts can be summarised without leaving the university network. Reviews are personal data about the teacher (Law of the Republic of Kazakhstan No. 94-V on Personal Data and Their Protection).
* **NFR-8.** Summaries stay faithful to the reviews: 0 invented points in the Sketch 4 experiment and in the RQ2 evaluation.
* **PoC result (F, 22 December 2026).** With the local `qwen2.5:7b` all 18 outputs matched the JSON schema, and no output fell back. The pre-check found invented points in Kazakh with both prompts (1 with the production prompt, 3 with variant B). Russian had none, and English had distortions but no invented points. The gpt-4o-mini half could not run yet, because there is no API key.
* **Code update (26 December 2026).** After the usability test with the client the summary became a tool of the staff and the teacher no longer gets it (commit 4f0e7e3). The prompt, the schema and the fallback did not change, so the PoC result stays valid. One case is new: Kazakh reviews can now be summarised in Russian for a Russian-speaking methodologist. The PoC tested every set in its own language, so this case is added to PB-02.
* **Risks.** R-2 (Kazakh summaries are not reliable), R-5 (the local LLM is slow without a GPU), R-8 (personal data leaks).

## Options

| | Option A. Cloud only | Option B. Local only | Option C. One client, provider chosen by settings and by language | Option D. No LLM |
|---|---|---|---|---|
| What it is | gpt-4o-mini through the OpenAI API for every language | qwen2.5:7b on an Ollama server inside the university for every language | `_ask_llm` speaks the OpenAI chat completions API to whichever base URL is set (`AI_PROVIDER`, `AI_BASE_URL`, `AI_MODEL`). The answer must match the `FeedbackSummary` JSON schema, otherwise `_local_feedback` is stored. After the PoC: a provider per language. | Only the rule-based summary: averages and the review texts grouped by field |
| NFR-4 privacy | Fails: every review leaves the university | Passes | Passes for the languages served locally. The cloud is used only with the client's consent. | Passes |
| NFR-8 faithfulness | Unknown until the gpt-4o-mini run | Fails for Kazakh by the pre-check | The language that fails gets the fallback, so no invented point reaches the staff | Passes, nothing is generated |
| FR-22 | Passes | Passes, but Kazakh output is not faithful | Passes | Only the fallback part. RQ2 cannot be studied. |
| Cost | About 0.0004 USD per summary, under 0.02 USD a year for 34 lessons | A server with a GPU | Same as A or B per language | None |

## Decision

Option C, in three parts.

1. **Keep the abstraction.** One client, `_ask_llm`, for both providers. The answer is validated against the JSON schema (`json_schema` response format, with a fallback to `json_object` when a server returns HTTP 400). Any error, timeout or invalid answer stores the rule-based summary with provider `local` and the error text.
2. **Default for real reviews: the local provider** (`AI_PROVIDER=local`), because of NFR-4.
3. **Kazakh is not sent to qwen2.5:7b** (the Sketch 4 fail action). Until a model passes the same test, a summary in Kazakh is the rule-based summary. gpt-4o-mini becomes the provider for Kazakh only if it passes the test and the client agrees in writing that Kazakh review texts may be sent to OpenAI.

## Justification

* **NFR-4** rules out Option A as the default.
* **NFR-8 and the PoC** rule out Option B for Kazakh: invented points appeared with both prompts, so a second prompt did not repair the first.
* **FR-22 and RQ2** rule out Option D: without an LLM there is nothing to evaluate for RQ2.
* **Option C keeps one code path.** Ollama and OpenAI both offer the chat completions API, so a change of provider is a change of settings, not of code. The PoC ran the real `summarize_feedback` with the real schema. The schema held in 18 of 18 outputs, and the fallback path is covered by TC-27.
* **Money is not the reason.** gpt-4o-mini costs about 0.0004 USD per summary ([C_risk_register.md](../C_risk_register.md), Section 3). The reason to prefer the local model is privacy.

## Consequences, costs and limitations

* **Not built yet.** The code has one global provider setting. The provider per language is PB-02 (Sprint 1, 6 h).
* **Unequal service.** Until a model passes for Kazakh, staff who read summaries in Kazakh get a weaker rule-based summary than those who read them in Russian. The lesson page already shows which provider wrote each analysis (`frontend/src/components/sections.tsx`), so the summary is not presented as an AI result.
* **Hardware.** The local model needs a server with a GPU. The PoC took 17 to 34 s per summary on a laptop RTX 4050. On a CPU it may pass `ai_timeout` (120 s) and fall back every time (R-5).
* **The schema checks the form, not the truth.** Faithfulness needs human raters (RQ2, TC-46). It cannot be checked in the automated tests.
* **Consent.** Using the cloud for Kazakh is the client's decision, and it needs a privacy notice. Dana takes it to the Academic-Methodological Department in PB-02.

## Links

Requirements FR-22, FR-23, FR-24, NFR-4, NFR-8. Tests TC-25 to TC-31, TC-46 to TC-48. Risks R-2, R-5, R-8. PoC [F_poc_report.md](../F_poc_report.md). Backlog PB-02. Diagrams D2, D3, D4 (phase 5), D5 (`AIAnalysis`).
