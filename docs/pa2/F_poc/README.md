# F. Proof of concept: AI summaries of multilingual reviews

This folder implements the experiment of Sketch 4 for the riskiest component, the AI service
(`backend/app/services/ai.py`). The experiment calls the production function `summarize_feedback`, so it
tests the real prompt, the real JSON schema `FeedbackSummary` and the real rule-based fallback. The report is
[../F_poc_report.md](../F_poc_report.md).

## Contents

| File | Purpose |
|---|---|
| `data/review_sets.json` | Three synthetic review sets (Kazakh, Russian, English), three reviews each, with a list of reference points for the raters. No real person or lesson. |
| `poc_lib.py` | Shared code: test database, one run through the AI service, automatic checks, rating sheet, verdict by the Sketch 4 rule. |
| `run_experiment.py` | Runs every set several times with every model and writes the results folder. |
| `evaluate.py` | Applies the pass rule to a results folder and prints a Markdown table. |
| `tests/` | Six automated tests (TC-26 to TC-31). They mock the LLM, so they need no model and no network. |
| `results/2026-12-22/` | Run 1 with the production prompt: outputs, summary, rating sheet, evaluation. |
| `results/2026-12-22-strict/` | Run 2 with prompt variant B (the Sketch 4 fail action). |

## Requirements

* The backend virtual environment (`backend/.venv`, packages from `backend/requirements.txt`). No extra package is needed.
* For a real run: [Ollama](https://ollama.com) with the model pulled (`ollama pull qwen2.5:7b`, 4.7 GB), and for the cloud half `OPENAI_API_KEY` in the environment.

## Run the tests (no model needed)

From the repository root:

```bash
backend/.venv/Scripts/python -m pytest docs/pa2/F_poc/tests -q     # Windows
backend/.venv/bin/python -m pytest docs/pa2/F_poc/tests -q         # Linux, macOS
```

Expected result: `6 passed`.

## Run the experiment

```bash
# both models of Sketch 4, 3 runs per set (a model that cannot run is reported as skipped)
backend/.venv/Scripts/python docs/pa2/F_poc/run_experiment.py --runs 3

# only the local model, prompt variant B, into a separate folder
backend/.venv/Scripts/python docs/pa2/F_poc/run_experiment.py --models local:qwen2.5:7b --prompt strict --out docs/pa2/F_poc/results/2026-12-22-strict
```

Every run uses a throw-away SQLite database in the temporary folder, never `backend/openlesson.db`.
A run writes `outputs.jsonl` (full answers, times, tokens, checks), `summary.csv`, `run_info.json` and a rating
sheet `ratings.csv` with one row per statement. An existing `ratings.csv` is never overwritten.

## Rate and evaluate

1. Dana and Amina each fill their own column in `ratings.csv` without seeing the other column: `0` supported by the reviews, `1` invented point (a fact, activity, problem or praise that no review states), `2` distorted point (a real point with a changed meaning, number, negation or attribution). Recommendations are judged only on the facts they state, advice itself is allowed.
2. The column `precheck_claude` holds a first pass made with an AI assistant. It is not one of the two team ratings and does not count for the verdict.
3. Run `backend/.venv/Scripts/python docs/pa2/F_poc/evaluate.py docs/pa2/F_poc/results/2026-12-22`. It prints the result and writes `verdict.json`.

The verdict is **pass** only if all 18 planned outputs exist, all match the JSON schema, and no team rater marks an invented point. Any invalid output or invented point is a **fail**. Missing outputs or ratings give **incomplete**.
