# natural-author-editor

`natural-author-editor` is a portable Agent Skill for rewriting AI-generated or generic-sounding prose so it reads naturally and matches the author's voice without changing facts, numbers, quotes, citations, or meaning.

It is deliberately skill-first: the harness performs diagnosis, selective editing, and verification. No server, detector API, database, Python package, or external runtime is required.

## Install

Install the nested skill with the cross-agent skills CLI:

```bash
npx skills@latest add ashutosh48555/natural-author-editor --skill natural-author-editor --yes
```

Or install directly from the skill path:

```bash
npx skills@latest add https://github.com/ashutosh48555/natural-author-editor/tree/main/skills/natural-author-editor --yes
```

Codex users can also install `skills/natural-author-editor` with the built-in skill installer.

## What it handles

Use it for requests such as “humanize this,” “make it sound like me,” “make this less AI,” “fix the AI tone,” “remove generic phrasing,” or “this sounds like ChatGPT.” It also applies when the user describes the goal without using the word “humanize.”

It does not replace ordinary proofreading, grammar correction, or a full creative rewrite requested for tone or genre alone.

## Operating model

```text
User request → intent → preservation ledger → author/genre profile
             → candidate spans → selective edits → semantic/factual verification
             → voice/genre QA → final text
```

See [`skills/natural-author-editor/SKILL.md`](skills/natural-author-editor/SKILL.md) for the executable instructions and [`docs/architecture.md`](docs/architecture.md) for the design rationale.

