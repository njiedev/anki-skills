---
name: anki
description: Interactive version of turning what the user learned in this conversation into Anki cards via AnkiConnect. Proposes a short list of ideas the user earned (questions, corrections, aha moments), lets them prune it, may ask them to explain a shaky idea back, then shows the drafted cards for approval before importing. Use when the user says "/anki", "make anki cards", "card this", or asks to turn a learning conversation into flashcards and wants to review them. For fully hands-off card making use `anki-auto` instead.
allowed-tools: Read, Write, Bash, Agent
---

# anki (interactive): $ARGUMENTS

Turn what the user actually learned in this conversation into a few excellent
Anki cards, with the user steering at two checkpoints.

**First, read `PRINCIPLES.md` in this skill's folder in full.** It defines what
to card, how to write cards and how to check them. This file only adds the
interactive workflow. Helper: `python <this folder>/anki_tool.py <command>`
(run `--help` for the commands; it talks to AnkiConnect on the port in
`~/.claude/anki-data/config.json`, default 8765).

`$ARGUMENTS` may name a deck, a topic to focus on, or a part of the conversation
("only the Go-Explore part"). Default deck comes from config (`Default` unless set).

## 0. Preflight

1. `anki_tool.py ping`. If Anki is not reachable, say so in one line and offer
   to write the cards to a file for later import instead; stop until the user
   answers.
2. `anki_tool.py setup` (idempotent: makes sure the `LLM Basic` note type and
   the deck exist).
3. `anki_tool.py feedback`. Read the counts and examples: what the user kept
   (good), deleted, edited (before → after shows their taste), and keeps
   failing. Use them to calibrate selection and wording for this run.

## 1. Checkpoint 1: the idea list

Follow `PRINCIPLES.md` Step 1 on the conversation. Present every candidate
idea that passes the gates as a numbered list, each one line, most valuable
first:

```
1. [misconception fixed] DAgger needs a live expert to label new states — you
   first thought one replay was enough.            (general · DAgger, Ross 2011)
2. [your result] k=0 collapse: all-timeout rollouts made PPO advantages pure
   noise (approx_kl 0.56).                         (project:deadlock-rl)
3. [shaky] detachment vs derailment — you said "makes sense" but never used it.
```

Mark an idea `[shaky]` when the transcript shows engagement but no evidence of
grasp (see the understanding gate). Then ask in one message:

> Keep which? (e.g. "all", "drop 3", "add: the reason sticky cells stall the
> curriculum"). For the [shaky] ones, explain each back in a sentence and I'll
> card your version.

## 2. Explain-back (only for [shaky] ideas the user kept)

- Ask one short question per shaky idea: "In one line: why does X happen?"
- If the answer is right, card it **using the user's own phrasing** on the back
  where possible (self-generated wording is what makes cards stick).
- If it is wrong or partial, correct it in 2-3 sentences, then either card the
  corrected idea or tell the user it isn't ready to card yet. Their call.
- If they skip the question, drop that idea.

## 3. Draft and check

Write the cards for the kept ideas (`PRINCIPLES.md` Step 2) into a JSON file in
the scratchpad/temp directory using the schema in `anki_tool.py`'s docstring.
Then run every check in `PRINCIPLES.md` Step 3: `lint`, the blind-answer pass
(spawn one subagent with only the fronts), grounding, `search` for
ADD/UPDATE/NOOP, and the taste check. Fix or drop failures before showing them.

## 4. Checkpoint 2: approve the cards

Show a compact table:

| # | Front | Back | Type · Origin | Deck action |
|---|---|---|---|---|

Deck action is `ADD`, `UPDATE <noteId>` (better version of an existing note) or
`NOOP` (shown only so the user knows it was considered). Then ask:

> Import these? Reply "yes", or e.g. "drop 2, 4 back: '...', update ok".

Apply edits exactly as given. Nothing is written to Anki before this answer.

## 5. Import

- `anki_tool.py add cards.json --run <short-topic-date>` for ADDs.
- `anki_tool.py update <noteId> --field Back --value "..."` for approved
  UPDATEs (editing in place keeps the card's review history; never delete and
  re-add).
- Report in 2-4 lines: how many added/updated, the deck, and the tag to find
  them (`tag:llm-run::<run>`). Mention that the user's later deletions, edits
  and failures in Anki will steer future runs automatically.

When the user drops a card at checkpoint 2, ask nothing more, but if they gave a
reason ("too easy", "already know", "wrong") keep it in mind for the rest of
the session.
