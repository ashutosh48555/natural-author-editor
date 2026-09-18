# Architecture

`natural-author-editor` is an internal reasoning workflow packaged as one portable Agent Skill. The harness supplies the model; the skill supplies the routing signal, editing policy, and verification gates.

## Runtime flow

1. Infer the user's intent and the requested output boundary.
2. Build a preservation ledger before editing.
3. Infer the author's voice and the document's genre from the supplied text and context.
4. Inspect candidate spans for generic, templated, padded, or mismatched phrasing.
5. Edit only spans whose change is justified by the user's goal.
6. Verify semantic equivalence and preservation constraints.
7. Run voice and genre QA, then return the revised text and a concise change summary when useful.

The candidate-span stage is not a command to rewrite every detected pattern. A pattern is evidence for review, not an automatic edit.

## Deliberate non-components

The package does not include a backend, frontend, database, detector API, Docker service, external executable, or runtime dependency. This keeps installation to one skill package and makes behavior portable across compatible harnesses.

