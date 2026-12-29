# Contributing

## Send an edit that went wrong

This helps most. Open an issue with the original sentence, the edited one, and what the checker or the skill did. Two sentences are enough. Leave out anything private, or change the names and numbers.

## Change a rule in the checker

1. Add the pair to `evals/checker_cases.json`. For a missed claim, give the finding kinds you expect. For a false alarm, leave `expect` empty.
2. Run `python3 -m unittest discover -s tests` and see it fail.
3. Change `skills/natural-author-editor/scripts/check_edit.py` until it passes. A rule that finds one more thing and cries wolf on a faithful edit is a loss, so add a faithful edit that comes close to your rule as well.
4. Run `python3 evals/run_checker.py`. If the numbers change, update `evals/README.md`.

The script stays one file with no dependencies, so that it can be copied anywhere an agent runs.

## Change the skill text

Say in the pull request what a reader would see differently, with a before and after from a real run. Name the agent and model. Keep `SKILL.md` short and put detail in `references/`.

Please don't send rules that aim at a detector score, or text copied from another project without its licence.

## Release

1. Update `VERSION` in `check_edit.py`, `.claude-plugin/plugin.json` and `CHANGELOG.md`. A test checks that they agree.
2. Merge, then tag the commit `vX.Y.Z`.
