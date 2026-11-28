# Card philosophy (shared by `anki` and `anki-auto`)

Read this whole file before choosing or writing any card. It is the result of a
research pass (learning science, existing card-making tools, memory-extraction
work, and a measured study of LLM-written cards). Evidence tags: **[R]**
replicated research, **[P]** practitioner consensus, **[J]** judgment.

## What this skill is for

The user learns by talking to LLMs: long threads where they ask, get confused,
get corrected, try things, and finally get it. Without review, that understanding
fades within weeks. This skill turns the few ideas they actually earned in a
conversation into Anki cards, so the conversation's best moments get revisited
on a schedule ("reading through old chats to do repetition", automated).

It is **not** a summarizer and **not** an exam-cram generator. The output is a
small number of cards that will make the user think better months from now.

## The core numbers to keep in mind

- **Readers want different things.** 42 experienced users picking what to keep
  from the same article agreed on only 39% (Kirkby & Matuschak 2026, *Memory
  Machines*) **[R, single study]**. So what to card comes from *this user's*
  behaviour in the conversation, not from what is "important" in general.
- **LLM cards usually fail on construction, not topic.** Frontier models picked
  off-target ideas rarely (~10%) but wrote cards that look fine and break over
  months of review 26-59% of the time; the best model still had 36% unusable
  (same study). A plausible-but-broken card costs about 3x a merely off-topic one.
- **Models can't judge cards in isolation** (~60-67% accuracy). Showing the judge
  the user's own past good and bad cards raised precision from 56% to 78% (same
  study). Hence the feedback ledger (`anki_tool.py feedback`).
- **Cards you write yourself beat premade ones** on later recall (d ≈ 0.45) and
  application (d ≈ 0.29), except when you just copy text (Pan, Zung et al. 2023)
  **[R]**. AI-written cards give this up; `anki` buys some back with explain-back,
  `anki-auto` compensates with effortful card types.
- **Each card costs roughly 5-10 minutes of lifetime review** (Nielsen 2018) **[P]**.
  Only card what is worth that.

## Step 1: Choose ideas (before writing anything)

Do **not** summarize the conversation. Build a short candidate list of *ideas*,
one line each, and attach two verbatim quotes to every candidate:

- `user_quote`: the user's own words that show they engaged with it;
- `source_quote`: the span (assistant reply, paper, tool output) that supports
  the claim you would put on the card.

If you cannot find a `user_quote`, the idea is not a candidate.

### Signals that rank an idea UP (from the user's turns) [R]/[J]

1. **Misconception repaired:** the user said something wrong, was corrected, and
   updated ("oh wait, so it's not X"). Highest value.
2. **Repeated struggle:** asked about it twice, or asked "why" more than once.
3. **Resolved impasse:** confusion, then a moment of getting it ("ahh ok that
   makes sense *because*...", "so basically..."). Resolved confusion drives deeper
   learning than smooth reading (D'Mello et al. 2014).
4. **Hard-won finding:** something the user discovered by doing (an experiment
   result, a bug's real cause) that generalizes beyond today.
5. **Uptake:** the user built on the idea in a later turn (used it in a plan, a
   prediction, code, or a sharper question).

### Signals that rank an idea DOWN

- The assistant explained it but the user never engaged (no question, no use).
- Unpicked options from an assistant list ("you could also use A, B, C").
- Background the user clearly already knew (check their stated level and deck).

### Understanding gate [R]

Never card what the user did not understand (Wozniak rule 1; illusion of
explanatory depth, Rozenblit & Keil 2002).

- **Evidence of grasp:** the user paraphrased the mechanism, predicted a
  consequence correctly, applied it correctly later, or asked a deeper question
  that presupposes it.
- **Not evidence:** "makes sense", "got it", "ok", "thanks", then a topic change.
  In tutoring studies a "yes, I understand" is unreliable and even negatively
  related to mastery (Graesser & Person 1994).
- **Unresolved:** hedging ("still lost"), repeating the misconception, an
  unanswered "why?", or abandoning the thread. Never card these. (`anki` may ask
  an explain-back question instead; `anki-auto` skips them.)

### Never card [P]

- Transient project state: file paths, run IDs, commit hashes, one-off constants,
  CLI flags, logistics, timings of a single run. Generalize the lesson or drop it.
- Look-up material: API signatures, boilerplate, exact commands.
- Unverified claims or open hypotheses (card the test that would decide it only if
  the user cared about that).
- Anything the assistant later retracted. Card the **final, corrected** version.
- Terms nobody can source (if an answer uses a term, it must be standard in the
  field or explicitly marked as the user's own label).

### How many

There is no target or cap. The gates above set the count: card every idea that
passes them and nothing that doesn't. A short chat may earn zero cards, a long
study session dozens. Never pad to look productive or cut a passing idea to hit
a number.

Each card still costs review time, so let the feedback steer how strict to be:
if the user's due backlog is large or they recently deleted many generated
cards, apply the "rank DOWN" signals harder.

## Step 2: Write cards

### One card = one retrieval [R]/[P]

- One question, one answer. No "what is X **and** why...", no "name two...".
  If an idea has two parts, make two cards.
- **Back ≤ 20 words.** Put any elaboration, derivation or caveat in `Extra`
  (shown after answering, not graded).
- The answer must be gradable: someone else could tell right from wrong, and
  equivalent wording counts.
- Default to **Basic** Q&A. Use **cloze** only for notation, formulas or one
  precise term inside a sentence that would otherwise give it away.
- No multiple choice, no yes/no, no lists of more than 3 items.

### Prefer cards that make the user produce reasoning [R]

Recall beats recognition, and short-answer retrieval transfers to new problems
(Butler 2010; Pan & Rickard 2018). Use these types; keep plain "What is X?"
definition cards to at most ~20% of a batch:

| Type | Shape | Example (RL) |
|---|---|---|
| **Mechanism** | Why does X happen / work? | Why can BC's errors compound over an episode? |
| **Diagnose** | Symptom → cause | PPO's approx_kl spikes to 0.5 on rollouts with zero wins. What made the update destructive? |
| **Predict** | Change → outcome | You restore every Go-Explore cell with exploration noise on the way back. What failure appears? |
| **Contrast** | X vs Y, the separating axis | What separates detachment from derailment? |
| **When / boundary** | When does method A apply, or fail? | Why can't DAgger train a bot from one static human replay? |
| **Term** | Description → standard name + paper | Name for: the learner's own mistakes take it to states the demo never visited. |

`anki-auto` should lean hardest on **Diagnose, Predict and Contrast**: the user
did not write the card, so the effort has to happen at review time.

### Confusable siblings need a contrast card [R]

When two cards cover similar ideas (detachment / derailment; BC / DAgger / GAIL),
make each front uniquely diagnostic and add one explicit contrast card naming the
axis that separates them. Similar cards without contrast interfere (cue overload,
Watkins & Watkins 1975).

### Context and wording [P]

- **Stranger test:** the front must make sense in 6 months to someone who never
  saw this chat. Name the method, paper or setting. Never "it", "this", "the
  above", "our script" without saying what.
- **No answer leak:** nothing on the front (bolded keyword, parenthetical,
  synonym, the cause hidden in the symptom) may hand over the answer. This was
  the #1 reason for rejected cards in the largest public approve/reject log
  (mcp-ankiconnect `card-judgement`).
- Ask for the mechanism, not the wording. Don't make answers depend on the exact
  phrase the assistant used.
- Use the field's standard term and cite the source paper as `Author Year` in
  `Extra` or `Source` (e.g. Ross, Gordon & Bagnell 2011 for DAgger).

### General knowledge vs the user's own results [J]

Every card has an `origin`:

- `general`: field knowledge. Standard term + paper.
- `project:<name>`: something the user found in their own work. Say so on the
  front ("In our backward-curriculum PPO, ..."), keep the tested number if it is
  the point, and mark it as a result of that setup, never a law of the field.

The user's own hard-won results are often the most valuable cards (episodic hook
+ real feedback; Kahneman & Klein 2009 on where valid intuition comes from).
Build **bridge cards** that connect a general mechanism to the user's concrete
failure when the conversation made that link.

## Step 3: Check every card before it goes anywhere

Run these on the drafted batch. Fix or drop anything that fails.

1. **Deterministic lint:** `python anki_tool.py lint cards.json` (back length,
   pronoun starts, answer words on the front, two questions, broken characters).
2. **Blind answer (fresh context):** give a model with no access to the
   conversation *only the fronts* and ask it to answer each in ≤20 words and to
   flag any front that is ambiguous, has several valid answers, or is unanswerable
   without missing context. Use a subagent if one is available; otherwise do it
   yourself without looking at the backs. Drop or rewrite cards where:
   - the blind answer contradicts the back (ambiguous or wrong card), or
   - it is flagged as missing context.
   (A blind answer that matches is fine: the card is precise, not leaking. Leaks
   are caught by lint and by rule "No answer leak".)
3. **Grounding:** every factual claim on the back traces to its `source_quote`
   or a cited paper, in the conversation's final corrected state.
4. **Deck check:** search the user's deck for the same idea (`anki_tool.py search`)
   and classify each card `ADD` (new), `UPDATE` (better version of an existing
   note: edit in place to keep its review history) or `NOOP` (already covered).
5. **Taste check:** compare against the user's past feedback examples (kept vs
   deleted, edited, failing). Drop drafts that resemble past deletions; copy the
   style of past edits.

## Before / after (from the pilot deck)

| Before | After |
|---|---|
| What is **detachment** in curiosity RL, and why does it stall hard exploration? (30-word back) | (1) In hard-exploration RL, what causes an agent to *detach* from a promising frontier? → Its intrinsic bonus there fades, so nothing draws it back. (2) Contrast: what separates detachment from derailment? → Detachment: no incentive/memory to return. Derailment: exploration noise wrecks the return trip. |
| How does DAgger fix BC's covariate shift, and what requirement limits it? | (1) How does DAgger fix the state mismatch that breaks behaviour cloning? → Roll out the learner, have the expert label the states it visits, retrain on all data. (2) Why can't DAgger train a game bot from one fixed human replay? → It needs an expert that can label new states the learner reaches. |
| Why should you freeze the actor for the first rollouts (avoid "value-function shock")? | Drop: "value-function shock" is not a sourceable term. If the user tested it, card the observation: "In our BC-warm-started PPO, why did updating actor and fresh critic together on rollout 1 erase the BC prior?" → Random critic → noise advantages. |
| When scaling CPU RL to N processes, why can steps/s drop if PyTorch intra-op threads are left at default? | Diagnose: Scaling a small-MLP RL job from 1 to N CPU env processes lowers total steps/s. Likely cause? → Each process's default PyTorch thread pool fights the others for cores. (Fix `torch.set_num_threads(1)` in Extra.) |

## Sources

Kirkby & Matuschak 2026, memory-machines.com/report · Matuschak 2020, andymatuschak.org/prompts ·
Nielsen 2018, augmentingcognition.com/ltm.html · Wozniak 1999, *20 rules* · Roediger & Karpicke 2006 ·
Butler 2010 · Pan & Rickard 2018 · Pan, Zung et al. 2023 · Bisra et al. 2018 (self-explanation) ·
Rozenblit & Keil 2002 · Graesser & Person 1994 · D'Mello et al. 2014 · Watkins & Watkins 1975 ·
Birnbaum et al. 2013 · Kahneman & Klein 2009 · Chhikara et al. 2025 (Mem0 ADD/UPDATE/NOOP) ·
open-spaced-repetition srs-benchmark (FSRS vs SM-2).
Compiled from a research pass on 2026-11-23.
