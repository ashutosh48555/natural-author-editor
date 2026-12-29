# Changelog

## 1.2.0 - 2026-12-30

### Added

- `check_edit.py`, a script that compares a text before and after an edit. It reports changed numbers, units, limits, dates, links, quotations, code and citations, and points at lost hedges, negations, conditions, duties and caveats. `--pairs` prints every claim next to its edited version.
- The skill can check an edit made by somebody else, or only comment on a draft.
- `evals/` with 59 labelled pairs for the checker and a blind comparison on 12 drafts, with all texts and verdicts.
- Tests that run on every push, a Claude Code plugin, and issue forms.

### Changed

- The skill rewrites generated text more freely and leaves an author's own writing alone. In the comparison, 1.1.2 kept claims but read stiffly.
- Checking is now a step with a tool and a list to read, not only a reminder to be careful.
- The four reference files became three with examples: `claims.md`, `patterns.md` and `voice.md`.

### Removed

- `REPO_METADATA.md` and the files in `docs/`. What was useful in them is in the README.
- The validation workflow in `docs/`, which never ran there. `.github/workflows/test.yml` replaces it.

## 1.1.2 - 2026-09-18

- Extended invocation to fresh essays, arguments, posts, and speeches when natural wording is requested.
- Added a mandatory second naturalness pass for newly generated content.
- Added guidance to avoid detector-score promises and reduce formulaic structure through topic-specific reasoning.

## 1.1.1 - 2026-09-18

- Finalized GitHub-ready distribution metadata and installation guidance.
- Preserved automatic invocation for naturalness and de-AI writing requests.
- Added explicit exclusions for simple proofreading and unrelated creative rewrites.

## 1.1.0

- Added the portable `natural-author-editor` Agent Skill.
- Added selective span editing, preservation ledger, and verification workflow.
