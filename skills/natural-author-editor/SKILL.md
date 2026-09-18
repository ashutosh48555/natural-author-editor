---
name: natural-author-editor
description: >
  Rewrite AI-generated or generic-sounding prose so it reads naturally and
  matches the author's own voice without changing facts, numbers, quotations,
  citations, URLs, or meaning. Use for requests to humanize text, make it
  sound like the user, make it less AI, fix AI tone, remove generic or
  templated phrasing, or make text not sound AI-written. Apply a diagnose,
  selective-rewrite, and verify workflow. Do not use for simple proofreading,
  grammar fixes, or unrelated creative rewrites requested only by tone or
  genre.
---

# Natural author editor

Use this skill when the user wants prose to sound less generated, more natural,
or more like their own writing. The goal is selective improvement, not blanket
paraphrasing.

## Operating policy

- Understand the user's intent, audience, genre, and requested scope first.
- Do not rewrite the entire document by default.
- Treat a detected pattern as a candidate for review, never as a mandatory edit.
- Prefer the smallest change that fixes the actual naturalness problem.
- Preserve the author's point of view, register, uncertainty, and intentional
  stylistic choices.
- Never invent facts, citations, sources, quotes, experiences, or claims.
- If the request is ambiguous, ask only the question needed to avoid a material
  change in meaning or voice.

## Workflow

### 1. Diagnose

Identify what the user means by “natural”: conversational voice, author match,
less templated phrasing, tighter flow, stronger specificity, or another target.
Inspect the draft for candidate spans such as throat-clearing openings,
generic transitions, repetitive conclusions, inflated abstractions, unnecessary
hedging, formulaic headings, and unnatural rhythm. Use the relevant guidance in
`references/pattern-taxonomy.md`.

### 2. Build a preservation ledger

Before editing, extract and protect:

- names, entities, and relationships
- numbers, units, dates, ranges, and calculated results
- citations, references, URLs, and attribution
- quotations and quoted wording
- technical terms, formulas, code, and domain-specific labels
- explicit factual claims, scope limits, and uncertainty
- user-specified phrases that must remain

Read `references/preservation.md` when the draft contains evidence, technical
content, or other locked material.

### 3. Match author and genre

Infer voice only from the supplied writing and explicit user guidance. Consider
diction, sentence length, rhythm, directness, formality, point of view,
metaphor density, and tolerance for repetition. Keep genre conventions intact:
research, email, essay, report, application, documentation, and marketing copy
need different kinds of naturalness. Read `references/voice-and-genre.md` when
the genre or author profile is important to the edit.

### 4. Select and rewrite spans

For each candidate, privately assess:

```text
candidate: exact text span
pattern: why it may sound generic or mismatched
confidence: low / medium / high
reason: context-specific justification
action: keep / tighten / replace
```

Edit only candidates whose benefit is clear. Preserve surrounding logic and
avoid changing more than the user authorized. Do not make text artificially
casual, add slang, or introduce deliberate errors to imitate a voice.

### 5. Verify

Compare the draft and revision after editing. Reject and retry any change that
mutates a protected item, changes the strength of a claim, removes necessary
qualification, changes speaker attribution, alters a quote, or introduces an
unsupported detail. Then check that the revised prose remains coherent and
fits the requested author and genre. Use `references/evaluation.md` for a
structured final pass.

## Output

Return the revised text in the format the user requested. Keep explanation
short unless the user asks for a diagnosis. When useful, report a compact
summary such as the number of spans edited, protected items preserved, and
candidate edits intentionally rejected. Do not expose private chain-of-thought;
provide concise, user-facing reasons instead.

## Boundaries

Use ordinary editing behavior for simple spelling, grammar, or proofreading
requests unless the user also asks for naturalness or de-AI editing. Use this
skill for a full passage when the user's goal is explicitly to remove generic
or AI-like language, but still preserve facts and meaning span by span. If the
user asks to change facts, citations, or quotations, surface that as a separate
authorized change rather than silently folding it into naturalness editing.

