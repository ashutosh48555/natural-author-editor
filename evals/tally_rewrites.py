#!/usr/bin/env python3
"""Print the results table of evals/README.md from the judges' files."""
import json
from pathlib import Path

JUDGES = Path(__file__).resolve().parent / "rewrites" / "judges"
VERSIONS = ["v1.2.0", "v1.1.2", "blader-humanizer", "no-skill", "draft"]


def load(name):
    return json.loads((JUDGES / name).read_text(encoding="utf-8"))


def main():
    claims = [load("claims-1.json"), load("claims-2.json")]
    reading = [load("reading-1.json"), load("reading-2.json")]
    print("| Version | Claims that moved | Texts with none | Average place, 1 to 5 | Average score, 1 to 5 |")
    print("|---|---|---|---|---|")
    for v in VERSIONS:
        if v == "draft":
            moved = clean = "-"
        else:
            moved = " and ".join(str(sum(len(t[v]) for t in judge.values())) for judge in claims)
            clean = " and ".join(f"{sum(not t[v] for t in judge.values())}" for judge in claims)
        n = sum(len(judge) for judge in reading)
        place = sum(t["ranking"].index(v) + 1 for judge in reading for t in judge.values()) / n
        score = sum(t["scores"][v] for judge in reading for t in judge.values()) / n
        print(f"| {v} | {moved} | {clean} | {place:.1f} | {score:.1f} |")


if __name__ == "__main__":
    main()
