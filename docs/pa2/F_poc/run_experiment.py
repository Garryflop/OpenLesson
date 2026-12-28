"""Run the Sketch 4 experiment: summarise each synthetic review set several times with each model.

Usage (from the repository root, with the backend virtual environment):

    backend/.venv/Scripts/python docs/pa2/F_poc/run_experiment.py
    backend/.venv/Scripts/python docs/pa2/F_poc/run_experiment.py --models local:qwen2.5:7b --runs 3

A model is written as provider:model. "local" is an OpenAI-compatible server such as Ollama
(AI_BASE_URL, default http://localhost:11434/v1). "openai" needs OPENAI_API_KEY in the environment.
A model that cannot run (no key, server down) is reported as skipped and does not stop the others.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import platform
import sys
from datetime import datetime
from pathlib import Path

import poc_lib

poc_lib.bootstrap()

import httpx  # noqa: E402

import app.models  # noqa: E402,F401  (registers the tables)
from app.db import Base, SessionLocal, engine  # noqa: E402


def server_info(base_url: str) -> dict:
    """Version and model digests of a local Ollama server, if it answers."""
    root = base_url.rstrip("/").removesuffix("/v1")
    info = {"base_url": base_url}
    try:
        info["ollama_version"] = httpx.get(f"{root}/api/version", timeout=5).json().get("version")
        info["models"] = {m["name"]: m.get("digest", "")[:12] for m in httpx.get(f"{root}/api/tags", timeout=5).json().get("models", [])}
    except (httpx.HTTPError, ValueError) as exc:
        info["error"] = str(exc)
    return info


def can_run(provider: str, model: str, local_info: dict) -> str | None:
    """None if the model can run, otherwise the reason to skip it."""
    if provider == "openai" and not os.environ.get("OPENAI_API_KEY"):
        return "OPENAI_API_KEY is not set"
    if provider == "local":
        if "error" in local_info:
            return f"local server not reachable: {local_info['error']}"
        if model not in local_info.get("models", {}):
            return f"model {model} is not pulled on the local server"
    return None


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--models", nargs="+", default=["local:qwen2.5:7b", "openai:gpt-4o-mini"])
    p.add_argument("--runs", type=int, default=3)
    p.add_argument("--sets", nargs="+", help="set ids to use, default all (KK RU EN)")
    p.add_argument("--prompt", choices=["production", "strict"], default="production",
                   help="strict appends the rules of prompt variant B (poc_lib.STRICT_RULES)")
    p.add_argument("--out", type=Path, default=poc_lib.HERE / "results" / datetime.now().strftime("%Y-%m-%d"))
    a = p.parse_args()

    from app.config import settings

    local_url = settings.ai_base_url or "http://localhost:11434/v1"
    local_info = server_info(local_url)
    sets = [s for s in poc_lib.load_sets() if not a.sets or s["set_id"] in a.sets]
    a.out.mkdir(parents=True, exist_ok=True)

    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    records, skipped = [], []
    with SessionLocal() as db:
        lessons = {s["set_id"]: poc_lib.seed_lesson(db, s) for s in sets}
        for spec in a.models:
            provider, model = spec.split(":", 1)
            reason = can_run(provider, model, local_info)
            if reason:
                skipped.append({"model": spec, "reason": reason, "outputs_not_produced": len(sets) * a.runs})
                print(f"SKIP {spec}: {reason}")
                continue
            for s in sets:
                for run in range(1, a.runs + 1):
                    r = poc_lib.run_once(db, lessons[s["set_id"]], s, provider, model, run, a.prompt)
                    records.append(r)
                    c = r["checks"]
                    print(f"{r['output_id']:22} valid_json={r['valid_json']!s:5} lang={c['language']} "
                          f"counts={c['counts']} {r['seconds']:6.1f}s tokens={r['prompt_tokens']}+{r['completion_tokens']}"
                          + (f"  error: {r['error'][:120]}" if r["error"] else ""))

    with open(a.out / "outputs.jsonl", "w", encoding="utf-8") as fh:
        for r in records:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    with open(a.out / "summary.csv", "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["output_id", "set", "model", "provider_used", "valid_json", "language", "language_ok", "counts_ok",
                    "names_absent", "statements", "seconds", "prompt_tokens", "completion_tokens", "error"])
        for r in records:
            c = r["checks"]
            w.writerow([r["output_id"], r["set"], r["requested_model"], r["provider_used"], r["valid_json"], c["language"],
                        c["language_ok"], c["counts_ok"], c["names_absent"], c["statements"], r["seconds"],
                        r["prompt_tokens"], r["completion_tokens"], r["error"] or ""])
    sheet = a.out / "ratings.csv"
    if sheet.exists():
        print(f"{sheet} exists and was kept (it may already hold ratings)")
    else:
        rows = poc_lib.write_rating_sheet(records, sheet)
        print(f"rating sheet: {sheet} ({rows} statements)")
    run_info = {
        "started": datetime.now().isoformat(timespec="seconds"),
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "local_server": local_info,
        "models": a.models,
        "runs_per_set": a.runs,
        "prompt_variant": a.prompt,
        "sets": [s["set_id"] for s in sets],
        "skipped": skipped,
        "temperature": 0.3,
        "ai_timeout_s": settings.ai_timeout,
    }
    (a.out / "run_info.json").write_text(json.dumps(run_info, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n{len(records)} outputs written to {a.out}")


if __name__ == "__main__":
    main()
