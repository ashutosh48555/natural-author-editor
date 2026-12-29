#!/usr/bin/env python3
"""Score check_edit.py on the labelled pairs in checker_cases.json."""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "skills" / "natural-author-editor" / "scripts"))
from check_edit import compare  # noqa: E402


def score(cases):
    """Return (caught, missed, quiet, noisy) lists of case ids."""
    caught, missed, quiet, noisy = [], [], [], []
    for case in cases:
        kinds = {f.kind for f in compare(case["original"], case["edited"])}
        if case["expect"]:
            (caught if kinds & set(case["expect"]) else missed).append(case["id"])
        else:
            (noisy if kinds else quiet).append(case["id"])
    return caught, missed, quiet, noisy


def main():
    cases = json.loads((HERE / "checker_cases.json").read_text(encoding="utf-8"))
    caught, missed, quiet, noisy = score(cases)
    print(f"claims that moved:  {len(caught)} of {len(caught) + len(missed)} caught")
    print(f"faithful edits:     {len(quiet)} of {len(quiet) + len(noisy)} with no finding")
    print("missed:", ", ".join(missed) or "none")
    print("false alarms:", ", ".join(noisy) or "none")


if __name__ == "__main__":
    main()
