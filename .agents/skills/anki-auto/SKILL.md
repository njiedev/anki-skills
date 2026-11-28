---
name: anki-auto
description: Fully hands-off version of turning what the user learned in this conversation into Anki cards via AnkiConnect. Picks only the ideas the user demonstrably earned, writes and self-checks the cards, and imports them with no questions, then prints what it added. Use when the user says "/anki-auto", "auto anki", or asks to card this conversation without reviewing. For the version that asks the user to approve ideas and cards, use `anki`.
allowed-tools: Read, Write, Bash, Agent
---

# anki-auto (hands-off): $ARGUMENTS

Turn what the user actually learned in this conversation into a few excellent
Anki cards **without asking the user anything**. The user chose this mode so
they don't have to think about cards; the quality bar has to be enforced by
you instead of by them, so be conservative about what passes the gates.

**First, read `../anki/PRINCIPLES.md` (relative to this skill's folder; the sibling `anki` skill) in full.** It defines what
to card, how to write cards and how to check them. This file only adds the
hands-off workflow. Helper: `python ../anki/anki_tool.py
<command>`.

`$ARGUMENTS` may name a deck or a focus; otherwise use the configured deck.

## 1. Preflight (no questions)

1. `anki_tool.py ping`. If Anki is not reachable, write the cards anyway (steps
   2-4), save the JSON to `~/.claude/anki-data/pending/<run>.json`, and tell
   the user one line: open Anki and run `anki_tool.py add <that file>`. Stop.
2. `anki_tool.py setup`.
3. `anki_tool.py feedback`. This is your only signal of the user's taste.
   - **deleted** → ideas or styles they didn't want. Don't produce similar ones.
   - **edited** → before/after pairs. Write the way the "after" reads.
   - **failing / suspended** → badly built cards. Avoid those shapes (usually
     vague fronts, two answers, long backs).
   - **good** (mature, never failed) → the target style.

## 2. Select (stricter than interactive)

Apply `PRINCIPLES.md` Step 1 with these extra rules, since nobody can catch a
bad pick:

- A candidate needs **both** a `user_quote` showing engagement **and** evidence
  of grasp (paraphrase, correct prediction, correct later use, deeper follow-up).
  `[shaky]` ideas are skipped, never carded.
- Prefer, in order: misconceptions the user repaired; the user's own tested
  results; mechanisms they asked "why" about; contrasts between ideas they mixed
  up; terms they adopted.
- No card limit: card every idea that passes these rules. If nothing passes,
  add nothing and say so in one line. That is a correct outcome.

## 3. Write

Apply `PRINCIPLES.md` Step 2. Because the user didn't write these cards, the
effort must happen at review time: favour **Diagnose, Predict and Contrast**
cards over definitions (at most one plain term card per batch).

## 4. Check (mandatory, all of them)

1. `anki_tool.py lint cards.json`. Fix every FIX line.
2. **Blind answer:** spawn one subagent (Agent tool) whose prompt contains only
   the numbered fronts and this instruction: "Answer each in ≤20 words. For any
   front that is ambiguous, has more than one defensible answer, or needs
   context you don't have, say AMBIGUOUS or MISSING CONTEXT and why." Rewrite or
   drop cards whose blind answer contradicts the back or that get flagged.
   Re-run lint after rewriting.
3. **Grounding:** each back is supported by its `source_quote` / a cited paper in
   the conversation's final corrected state. Drop anything you can't ground.
4. **Deck:** `anki_tool.py search` for each card's key terms in the deck.
   `NOOP` duplicates. For a clearly better version of an existing note, `update`
   it in place instead of adding.
5. **Taste:** drop drafts that resemble the feedback's deleted or failing
   examples.

## 5. Import and report

- `anki_tool.py add cards.json --run <short-topic-date>`.
- Print a short numbered list of what was added (front → back, one line each),
  plus any in-place updates, and one closing line:

  > Added N cards to <deck> (tag:llm-run::<run>). Say "drop 2" or "reword 3:
  > ..." to fix any; deletions and edits you make in Anki also teach future runs.

If the user then says "drop N", run `anki_tool.py delete <noteId>` for exactly
those cards; "reword N: ..." → `update`. No other follow-up questions.
