---
name: natural-author-editor
description: >
  Edit prose so it reads naturally and in the author's own voice, then check the
  edit against the original so that no claim moved: numbers, limits ("up to"),
  hedges ("may"), negations, conditions, quotes, links and names. Use it to
  humanize text, make it sound like the user, make it less AI, fix the AI tone,
  or remove generic or templated phrasing, also when the user only says a draft
  "sounds like ChatGPT". Use it to write a new post, essay, email or speech when
  the user asks for natural wording. Use it as well to check what somebody
  else's rewrite, or another tool's, changed in a text ("did this edit change
  the meaning?"). Not for plain proofreading, grammar fixes, translation, or a
  creative rewrite in another tone or genre.
license: MIT
---

# Natural author editor

An edit for tone goes wrong in two ways. It leaves the text sounding generated,
or it reads well and says something the author did not say: "may reduce" becomes
"reduces", "up to 30%" becomes "30%", a caveat disappears because it was dull.
The second kind is worse, because nobody notices it. This skill edits for the
first and checks for the second.

## Pick the job

| The user wants | Do |
|---|---|
| A draft edited | Steps 1 to 5 |
| New text in natural wording | Write it from what they gave you, then steps 2 to 5 on your own draft |
| To know what an edit changed | Step 4 only, on the two versions. Rewrite nothing |
| To know what sounds generated | Name the spots and why, with a suggestion for each. Rewrite nothing |

## 1. Read the draft first

Work out who is speaking, to whom, and what the text has to achieve. Take the
voice from the user's own writing: this draft, a sample they give, earlier
messages in the thread. Without any of that, aim for plain and specific, and
don't invent a personality. `references/voice.md` has more on matching a voice
and on what each genre needs.

If a file holds the original, leave it unchanged until step 4 is done. If the
text came in the chat and you can write files, save it to one now. You need
both versions for the check.

## 2. Rewrite it the way this person would say it

Look at where the draft comes from, because that decides how far you go.

**Generated or assembled text** needs more than a trim. Taking out the worst
phrases leaves a tidy text that still reads like a form letter. Think of the
author telling this to this reader, and write that:

- Start with what the reader came for: the refund, the outage, the ask. The
  background follows.
- Tell events as events. A bolded timeline or a list of labels usually wants to
  be two or three sentences. Keep a list when the reader will scan it or act on
  it item by item.
- Put a person in front of the verb where the draft says who acted. "We went
  through your account", "it usually shows up in 5 to 7 days".
- Use the words people use for the thing when they talk: "go up", "find out",
  "about", contractions if the genre takes them.
- Let sentences follow the thought. Join what belongs together, and let a short
  one stand when it is short.
- Cut what says nothing: the announced topic, the contrast nobody asked for
  ("it's not just a tool, it's a partner"), "robust" and "seamless", the
  closing line with a moral, thanks and offers of help from a template.

**The author's own writing** needs a light hand. Fix the spots that bother them
and leave the rest word for word. If the draft is fine, say so and return it.

If you can't tell, ask what the text already is, or judge by the draft: a stock
opening, bold labels and even paragraphs point to the first kind.

Be bold with the wording. Steps 3 and 4 are there so that you can be: every
claim gets compared with the original before the text goes back. A rewrite that
moves nothing because it changed nothing has not done the job.

`references/patterns.md` has the usual tells with examples, and says when to
keep one.

If what is missing is a fact only the user has, ask for it or leave a visible
gap like `[which customers?]`. Never fill the gap yourself.

## 3. Keep the strength of every claim

New words, same claim. A claim is more than its subject and verb, so carry over
the small words that say how far it goes:

| Kind | In the draft | An edit that breaks it |
|---|---|---|
| Certainty | "may cut load time" | "cuts load time" |
| Credit | "helped reduce errors" | "reduced errors" |
| Limit | "up to 6 hours", "almost 300" | "6 hours", "over 300" |
| Scope | "some customers", "often" | "customers", "usually" |
| Condition | "unless the card has expired" | the clause is cut |
| Duty | "must sign", "we recommend" | "should sign", "you must" |
| Actor | "the file was deleted" | "you deleted the file" |
| Status | "we're looking into it" | "we'll fix it" |

These words often look like the padding you are removing. The test is whether
the sentence would still be true, and still be what the author can stand
behind, without the word. "It is important to note that" can go. "In early
tests" can't.

It works in both directions. Don't make a firm offer sound tentative, and don't
turn an acknowledgement into an apology.

Quotes, code, links, citations and names stay exactly as they are. If the user
asks you to change a fact, do it and name it in your answer.

`references/claims.md` has worked examples for the harder cases.

## 4. Check the edit

If you can run Python, compare the two versions:

```bash
python3 <this skill's folder>/scripts/check_edit.py --pairs original.md edited.md
```

It needs only the standard library and sends nothing anywhere. For a file under
git, `--git HEAD file.md` compares it with the last commit.

Then go through the output in order:

1. **CHANGED** lines are differences in numbers, limits, dates, quotes, links or
   code. Restore each one, unless the user asked for that change.
2. **CHECK** lines are places where a hedge, negation, condition or similar word
   seems to be gone. Read both sentences. Restore the claim, or decide that it
   is still there in other words.
3. **Claims to read side by side** are all the sentences that say something
   checkable. Read each pair and ask whether the author would sign the second
   if they had only approved the first. This is where you catch what the rules
   can't: who did it, what was promised, what came first.

Fix what you find, and run it again after a fix. A clean report means that none
of the script's patterns fired. It doesn't prove the meaning is the same, so
don't tell the user that it does. The rules are English; for other languages
rely on the third part and on your own reading.

If you can't run code, do the third part by hand: list the original sentences
that carry a number or a word from the table in step 3, and find each one in
your edit.

## 5. Answer

Give the edited text first, in the format the user asked for. Then, only if
there is something to say, a short note with:

- a claim you changed on purpose, or were unsure about
- a gap that needs a fact from the user

Don't list every edit unless they ask. Don't promise that a detector will read
the text as human, and don't add mistakes or slang to fool one.
