# How this was tested

Run on 28 December 2026 with Claude Opus 5.6 as the writer and the judges.

## The checker on labelled pairs

```bash
python3 evals/run_checker.py
```

`checker_cases.json` holds 59 short pairs: 37 where a claim moved and 22 faithful edits that change the wording a lot. The script catches 33 of the 37 and stays quiet on all 22. The four misses are marked `known_miss`. They need an understanding of the sentence (a role, a promise, who did it, a tense) that word rules don't have.

The same person wrote the pairs and the rules, so this shows that the rules do what they say. It says nothing about how often they catch real damage. The next section does.

## The checker on rewrites it had not seen

phuryn/work-humanizer publishes AI drafts, rewrites of them by several tools, and a list of the shifts that a separate AI fact checker found in each. I tuned the rules on 195 of those rewrites. Then I froze the script and ran it once on the 72 rewrites of the `holdout5` set.

- It gave 52 findings, less than one per text.
- The fact checker had listed 117 changed claims. About 6 of them were in a sentence that the script pointed at.
- The false alarms were mostly "over-65s" read as a limit, "maybe ten minutes" that became "ten minutes or so", and "if" that became "whether".

Most of the 117 are shifts of tone, actor or emphasis. After this run I fixed the false alarms and added rules, so `holdout5` no longer counts as unseen, and no better number is claimed here.

It is also why `--pairs` exists. Of the 117 shifts, 82 quote enough of the original to be found by a script. `--pairs` lists the sentence concerned in 65 of those 82.

## The skill against other ways of rewriting

1. An agent that knew nothing about the skill wrote 12 drafts in the style of a typical AI assistant, on 12 kinds of text (`rewrites/inputs/`). All people and companies are invented.
2. The skill was frozen before anyone read the drafts.
3. Four agents on the same model each rewrote all 12 with the request "Humanize this text.": one with this skill at 1.2.0, one with 1.1.2, one with blader/humanizer (`SKILL.md` at commit `772ddef`), one with no skill.
4. Two judges got each original with the four versions in random order and no names, and listed every place where a claim moved, as minor or major.
5. Two other judges got the four versions and the unedited draft in a new random order, and ranked them by how much each reads like the work of a skilled human writer.

```bash
python3 evals/tally_rewrites.py
```

prints:

| Version | Claims that moved | Texts with none | Average place, 1 to 5 | Average score, 1 to 5 |
|---|---|---|---|---|
| v1.2.0 | 3 and 2 | 9 and 10 | 1.7 | 4.0 |
| v1.1.2 | 2 and 2 | 10 and 10 | 3.9 | 2.5 |
| blader-humanizer | 10 and 9 | 6 and 7 | 2.4 | 3.5 |
| no-skill | 9 and 8 | 6 and 7 | 2.0 | 3.7 |
| draft | - | - | 5.0 | 1.3 |

Neither judge rated any shift as major. Every verdict is in `rewrites/judges/`, with the names filled in afterwards.

### What went wrong on the way

The first draft of 1.2.0 told the agent to change as little as possible. On 10 other drafts it moved no claim at all, and it read worse than 1.1.2. Those texts were used to rewrite step 2 of the skill, so they are not part of the result above.

After the final run only the script changed: capital "May" is no longer taken for a hedge, comparing a text with itself gives no findings, and a pair of reversed numbers in the original isn't reported.

### What this doesn't show

- One run per version. A second run would give somewhat different numbers.
- The judges share a model with the writer, so they may share its taste. No person rated the texts.
- Each agent rewrote its 12 texts in one session, so they are not 12 independent samples.
- Short English texts only. Nothing here covers long documents, other languages or a user's own voice sample.
- The other skill was tested on a task that it wasn't built around. Its author says that it may add details and suggests asking for a strict copyedit when that matters.
