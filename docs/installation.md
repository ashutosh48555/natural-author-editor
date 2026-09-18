# Installation

## Cross-agent skills CLI

From the published repository:

```bash
npx skills@latest add ashutosh48555/natural-author-editor --skill natural-author-editor --yes
```

To install directly from this repository's nested skill folder:

```bash
npx skills@latest add https://github.com/ashutosh48555/natural-author-editor/tree/main/skills/natural-author-editor --yes
```

## Codex

Use the built-in skill installer with either the GitHub repository or the direct path `skills/natural-author-editor`. The skill's `agents/openai.yaml` keeps implicit invocation enabled so matching writing requests can activate it automatically.

## Local validation

If the Codex skill creator utilities are available:

```bash
python3 "$CODEX_HOME/skills/.system/skill-creator/scripts/quick_validate.py" skills/natural-author-editor
```

Otherwise, verify that `skills/natural-author-editor/SKILL.md` exists, begins with valid YAML frontmatter containing `name` and `description`, and contains no scaffold placeholders.

