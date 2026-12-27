# natural-author-editor

An agent skill that makes a draft sound like its author, then checks that the edit didn't change what it says.

[![tests](https://github.com/ashutosh48555/natural-author-editor/actions/workflows/test.yml/badge.svg)](https://github.com/ashutosh48555/natural-author-editor/actions/workflows/test.yml)

Ask an AI to humanize a text and the numbers usually survive. What shifts is how far each sentence goes:

| Draft | After a typical edit |
|---|---|
| The new cache **may** cut load time. | The new cache cuts load time. |
| Teams save **up to** 6 hours a week. | Teams save 6 hours a week. |
| The checklist **helps nurses catch** errors. | The checklist catches errors. |
| Refunds go to the original card **unless it has expired**. | Refunds go to the original card. |

The new version reads better, so nobody spots it. This skill rewrites the draft, puts every claim next to its new wording, and restores the ones that moved.

It works in Claude Code, Codex, Cursor and other agents that load a `SKILL.md`. The checker also runs alone, on edits made by any tool or person.

## Install

```bash
npx skills add ashutosh48555/natural-author-editor
```

Or as a Claude Code plugin:

```text
/plugin marketplace add ashutosh48555/natural-author-editor
/plugin install natural-author-editor@natural-author-editor
```

Or copy `skills/natural-author-editor` into your agent's skills folder.

## Use

| You want | Ask |
|---|---|
| A rewrite | "Humanize this:" and the text |
| Your own voice | "Make this sound like me. Here is something I wrote:" and a sample |
| A file edited | "Fix the AI tone in docs/launch.md" |
| To check someone else's edit | "Did this rewrite change the meaning?" and both versions |
| Notes only | "What sounds generated here? Don't rewrite it" |

## The checker

One Python file, standard library only, no network. Python 3.9 or newer.

```bash
cd skills/natural-author-editor/scripts
python3 check_edit.py original.md edited.md
python3 check_edit.py --git HEAD ../../../README.md   # against the last commit
```

```text
edited.md: 2 changed, 2 to check
  CHANGED limit         limit changed: up to 30% -> 30%
  CHANGED swap          direction reversed: from 36 to 8
  CHECK   certainty     a hedge is gone, so the claim is stronger ("may")
          before: The update may cut energy use by up to 30%.
          after:  The update cuts energy use by 30%.
  CHECK   condition     a condition is gone ("unless")
          before: Refunds go back to the original card unless it has expired.
          after:  Refunds go back to the original card.
```

`CHANGED` covers numbers, units, limits, dates, times, links, quotations, code and citations. `CHECK` covers hedges, credit ("helps"), negations, conditions, scope ("some" to "all"), duty ("must" to "should"), names and dropped caveats.

| Option | Effect |
|---|---|
| `--pairs` | also prints every claim next to its edited version, to read side by side |
| `--strict` | exits 1 on `CHECK` findings too, not only on `CHANGED` |
| `--allow TEXT` | ignores findings that contain TEXT, for a change you wanted |
| `--json` | machine-readable output |

Exit codes: 0 nothing changed, 1 something changed, 2 the check could not run.

## Does it work?

Twelve new drafts, each rewritten four ways by the same model. Two judges, who didn't know which version was which, listed every claim that moved. Two others ranked the texts by how well they read.

| Version | Claims that moved | Texts with none, of 12 | Average place for reading, 1 is best |
|---|---|---|---|
| **This skill, 1.2.0** | 3 and 2 | 9 and 10 | 1.7 |
| This skill, 1.1.2 | 2 and 2 | 10 and 10 | 3.9 |
| [blader/humanizer](https://github.com/blader/humanizer) | 10 and 9 | 6 and 7 | 2.4 |
| No skill, just "Humanize this text" | 9 and 8 | 6 and 7 | 2.0 |
| The unedited draft | | | 5.0 |

The pairs of numbers are the two judges. Read this before you quote it:

- It is one run on 12 short English drafts. The judges were AI agents on the same model that did the rewriting, not people.
- Every shift was rated minor. A good model with no skill already does most of the job.
- Version 1.1.2 kept claims just as well. It got there by changing little, and it read stiffly.
- The checks take time: this skill took about one and a half times as long as no skill.
- No text was run through an AI detector, and the skill doesn't try to beat one.

**The script alone misses most subtle shifts.** On 72 rewrites from another project it pointed at about 6 of the 117 shifts that a separate fact checker had listed. That is why the skill doesn't stop at the script: `--pairs` put the affected sentence in front of the reader in 65 of the 82 cases that could be located. A clean report means that no rule fired. It doesn't mean that the meaning is the same.

All drafts, rewrites, verdicts and the method are in [`evals/`](evals/README.md).

## Is this the one you need?

- For the largest catalogue of AI tells and a skill that thousands of people use, take [blader/humanizer](https://github.com/blader/humanizer).
- For work email and an interview about what your draft is missing, look at [phuryn/work-humanizer](https://github.com/phuryn/work-humanizer), which also tests for changed meaning.
- Use this one when somebody could hold you to the wording: support replies, policies, research summaries, bios, quotes, product claims. Or keep your favourite humanizer and run `check_edit.py` on what it returns.

The rules are English. In other languages the exact checks (numbers, links, quotations, code) mostly work, and the rest is up to the agent's reading.

## Contributing

The most useful thing you can send is a real edit where the checker missed a changed claim or cried wolf. See [CONTRIBUTING.md](CONTRIBUTING.md).

## Credits

The checker's rules were tuned on the public rewrites in [phuryn/work-humanizer](https://github.com/phuryn/work-humanizer/tree/main/evidence) (MIT). None of that text is copied here. For a long catalogue of tells, Wikipedia's [Signs of AI writing](https://en.wikipedia.org/wiki/Wikipedia:Signs_of_AI_writing) is the best place to start.

MIT licensed, see [LICENSE](LICENSE).
