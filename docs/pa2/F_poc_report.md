# F. Proof of concept report: AI summaries of multilingual reviews

**Component under test.** AI service, `backend/app/services/ai.py` (`summarize_feedback`, schema `FeedbackSummary`, rule-based fallback `_local_feedback`). It is marked as the riskiest component in the container diagram ([D_architecture.md](D_architecture.md)).
**Code.** [F_poc/](F_poc/README.md). **Requirements.** FR-22, NFR-4, NFR-8. **Backlog.** PB-01 (done), PB-02 (next). **Owner.** Nurdaulet Saparbekov, raters Dana Shokobalinova and Amina Sergazina.
**Date of the runs.** 22 December 2026. **Time box.** 6 hours (Sketch 4).

## 1. Technical question
Can the AI service of OpenLesson, with its current prompt and JSON schema, summarise the reviews of one lesson in Kazakh, Russian and English so that every output matches the schema and no summary contains an invented point?

## 2. Pass condition (from Sketch 4)
* **Pass.** All 18 outputs (3 sets × 3 runs × 2 models) match the JSON schema, and the two team raters find no invented point.
* **Fail.** Any invalid output or any invented point. Action: tighten the prompt and repeat the run once. If it fails again, the cloud model becomes the default for Kazakh reviews, and the change goes into the risk register.

## 3. Setup
| Item | Value |
|---|---|
| Data | 3 synthetic sets (KK, RU, EN), 3 reviews each with 8 scores and 3 text fields, reference points for the raters ([data/review_sets.json](F_poc/data/review_sets.json)) |
| Code path | Production `summarize_feedback` on a throw-away SQLite database. Runs of 22 December: summary language = teacher language = language of the set. Since commit 4f0e7e3 (26 December) the PoC passes the language of the set explicitly (`lang=`), see Section 4.5 |
| Local model | qwen2.5:7b (Q4, 4.7 GB, digest 845dbda0ea48) on Ollama 0.13.5, laptop GPU NVIDIA RTX 4050 6 GB, temperature 0.3 (production value) |
| Cloud model | gpt-4o-mini: **not run**, no `OPENAI_API_KEY` was available |
| Runs | Run 1: production prompt. Run 2: prompt variant B (`poc_lib.STRICT_RULES`, the Sketch 4 fail action), applied in the experiment only, `ai.py` unchanged |
| Automatic checks | schema validation (Pydantic), output language by script, list sizes from the schema descriptions, no reviewer names |
| Human check | One row per statement in `ratings.csv`, codes 0 supported, 1 invented, 2 distorted. Columns for Dana and Amina are still empty. A pre-check was made with an AI assistant (column `precheck_claude`) and is reported below as an indication only. |

## 4. Results

### 4.1 Automatic checks (final)
| Run | Outputs | Valid JSON | Right language | Reviewer names absent | Median time | Tokens in + out (mean) |
|---|---|---|---|---|---|---|
| 1, production prompt | 9 of 18 planned | 9 of 9 | 9 of 9 | 9 of 9 | 25.5 s (max 33.6 s) | 1008 + 473 |
| 2, variant B | 9 | 9 of 9 | 9 of 9 | 9 of 9 | 26.6 s (max 41.0 s) | 1088 + 506 |

No output fell back to the rule-based summary. In run 1, 2 of 9 outputs had more list items than the schema description allows (5 recommendations instead of 2 to 4, Russian set). The description is not a validation rule, so these outputs are valid.

### 4.2 Faithfulness (pre-check, to be confirmed by the two team raters)
| Set | Run 1 statements | Run 1 invented | Run 1 distorted | Run 2 statements | Run 2 invented | Run 2 distorted |
|---|---|---|---|---|---|---|
| Kazakh | 35 | **1** | 8 | 44 | **3** | 5 |
| Russian | 43 | 0 | 0 | 50 | 0 | 2 |
| English | 38 | 0 | 3 | 38 | 0 | 5 |

Typical problems (translated):
* **Invented (KK, run 1).** "Group work needs improvement, unfulfilled programs." The reviews praise the group work and mention no programs.
* **Invented (KK, run 2).** Group work and the Python examples listed as things to improve. The match with the lesson goals named as a problem (goals score 4.67).
* **Distorted numbers (KK, EN).** The lesson average given as 4.38 (the average of review 3) instead of 4.33. In run 2 the English summary gave the structure "3.88" and the engagement "4.12", which are the averages of single reviews.
* **Flipped negation (KK).** "The summary was not rushed in the last 10 minutes." The review says it was rushed.
* **Wrong attribution (EN).** The fast demo pace linked to "students in the back row". The back row was mentioned only for phone use.
* Kazakh outputs are also often ungrammatical, with Russian words such as "оценка".

### 4.3 Verdict
* **Formal status** (`evaluate.py`): **incomplete**. 9 of 18 outputs exist, and the two team ratings are not done.
* **By the pre-check: fail.** Invented points appear in Kazakh with both prompts, so the second run does not repair the first. Russian has no invented or distorted points with the production prompt. English has distortions but no invented points.

### 4.4 Automated tests
`backend/.venv/Scripts/python -m pytest docs/pa2/F_poc/tests -q` gives **6 passed** (TC-26 to TC-31). The backend suite gave 25 passed on 22 December 2026 and gives **51 passed** on 28 December 2026, after the code update of Section 4.5. The PoC tests pass on both versions of the code.

### 4.5 Code update after the runs
On 26 and 27 December 2026 the team changed the code after the usability test with the client of 11 December (`docs/usability-findings.md`, issue DIP-53). The AI summary of the reviews is now a tool of the staff: the methodologist, the administrator, the dean of the school and the leadership see it, the observed teacher does not. It is written in the methodologist's language, or on request in the language of the person who asks. The prompt, the `FeedbackSummary` schema, the provider code and the fallback did not change (`git diff 5dcfb83 f741c76 -- backend/app/services/ai.py` changes only the choice of the language). The results of Section 4 therefore stay valid. The PoC now passes the language of the set to `summarize_feedback`, so a Kazakh set still gives a Kazakh summary. One case is new and not tested: Kazakh reviews summarised in Russian for a Russian-speaking methodologist. It is added to the plan in Section 6.

## 5. Effect on the design
1. **Keep** the provider abstraction with schema validation and the rule-based fallback (ADR-2). The schema was never broken in 18 outputs, and the fallback path is tested (TC-27).
2. **Kazakh is not summarised by qwen2.5:7b.** This is the Sketch 4 fail action, written into ADR-2 and the risk register (R-2). Until another model passes the same test, a summary in Kazakh is the rule-based summary, marked as such.
3. **Numbers stay out of the model's answer.** The scores are already shown from `app.scoring`. The per-review averages will be removed from the prompt, and the prompt will ask for no numbers. This removes the class of distorted numbers seen in both runs.
4. **Prompt variant B is not adopted.** It did not remove invented points in Kazakh and made the English summaries quote wrong numbers.
5. **Privacy against faithfulness.** The cloud model would send Kazakh review texts outside the university (NFR-4). It can be used only with the client's consent, recorded in ADR-2. The measured cost is negligible: about 0.0004 USD per summary with gpt-4o-mini.

## 6. Revised plan (PB-02, Sprint 1, 4 to 10 Jan 2027)
| Step | Who | Done when |
|---|---|---|
| Dana and Amina rate both runs independently in `ratings.csv` | Dana, Amina | 232 statements rated, `evaluate.py` shows the team result |
| Run the cloud half with gpt-4o-mini (9 outputs, about 0.01 USD) | Nurdaulet | 18 of 18 outputs exist for run 1 |
| Prompt change 3 (no numbers, no per-review averages) in `ai.py`, rerun KK, RU, EN | Nurdaulet | New results folder, team-rated |
| Run the Kazakh set with a summary in Russian (`lang="ru"`), the case added by the code update of Section 4.5 | Nurdaulet | 3 outputs, team-rated |
| Decision for Kazakh: gpt-4o-mini with consent of the client, or the rule-based summary | Dana with the client | ADR-2 updated, R-2 closed or kept |

The RQ2 evaluation (PB-17, PB-19) uses the provider chosen here for each language.
