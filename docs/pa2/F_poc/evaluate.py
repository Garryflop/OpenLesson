"""Apply the Sketch 4 pass rule to one experiment folder and print a Markdown result table.

Usage (from the repository root):

    backend/.venv/Scripts/python docs/pa2/F_poc/evaluate.py docs/pa2/F_poc/results/2026-12-22

Reads outputs.jsonl, run_info.json and ratings.csv of the folder and writes verdict.json next to them.
Rating codes in ratings.csv: 0 supported by the reviews, 1 invented point, 2 distorted point.
"""
from __future__ import annotations

import argparse
import json
import statistics
from pathlib import Path

import poc_lib


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("folder", type=Path)
    a = p.parse_args()

    records = [json.loads(line) for line in (a.folder / "outputs.jsonl").read_text(encoding="utf-8").splitlines() if line]
    info = json.loads((a.folder / "run_info.json").read_text(encoding="utf-8"))
    ratings = poc_lib.read_ratings(a.folder / "ratings.csv")
    v = poc_lib.verdict(records, ratings)
    v["skipped_models"] = info.get("skipped", [])

    print(f"## Result: {v['status'].upper()}\n")
    print("| Output | Valid JSON | Language | Lists in range | Names absent | Statements | Time, s | Tokens in + out |")
    print("|---|---|---|---|---|---|---|---|")
    for r in records:
        c = r["checks"]
        print(f"| {r['output_id']} | {'yes' if r['valid_json'] else 'no'} | {c['language']} "
              f"{'ok' if c['language_ok'] else 'WRONG'} | {'yes' if c['counts_ok'] else 'no'} | "
              f"{'yes' if c['names_absent'] else 'no'} | {c['statements']} | {r['seconds']} | "
              f"{r['prompt_tokens']} + {r['completion_tokens']} |")
    if records:
        secs = [r["seconds"] for r in records]
        print(f"\nTime per summary: median {statistics.median(secs):.1f} s, max {max(secs):.1f} s.")
        print(f"Tokens per summary: mean {statistics.mean(r['prompt_tokens'] for r in records):.0f} in, "
              f"{statistics.mean(r['completion_tokens'] for r in records):.0f} out.")
    print(f"\nProduced {v['produced']} of {v['planned']} planned outputs, {v['valid_json']} valid.")
    for s in v["skipped_models"]:
        print(f"Skipped {s['model']}: {s['reason']} ({s['outputs_not_produced']} outputs not produced).")
    print(f"Statements to rate: {v['statements']}.")
    for rater in v["invented_by_rater"]:
        print(f"{rater}: invented {v['invented_by_rater'][rater]}, distorted {v['distorted_by_rater'][rater]}, "
              f"unrated {v['unrated_by_rater'][rater]}.")
    pc = v["precheck"]
    print(f"Pre-check (not a team rating): {pc['rated']} rated, invented {pc['invented']}, distorted {pc['distorted']}. "
          f"By the Sketch 4 rule it indicates: {pc['indicates'].upper()}.")
    if v["reasons"]:
        print("Reasons: " + ", ".join(v["reasons"]) + ".")
    (a.folder / "verdict.json").write_text(json.dumps(v, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
