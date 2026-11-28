# Anki skills

Agent skills that turn what you learned in a conversation into a few good Anki cards. They pick the ideas you actually earned (corrections, questions you pushed on, results you found), write cards that test reasoning instead of wording, check them, and import them through AnkiConnect. See [AGENTS.md](AGENTS.md) for when to use each skill.

| Skill | What it does |
| --- | --- |
| `anki` | Proposes the ideas you earned, lets you prune them, may ask you to explain a shaky one back, then shows the cards for approval before importing. |
| `anki-auto` | Picks, writes, checks and imports cards with no questions, then lists what it added. Stricter selection. Neither skill caps the number of cards: what passes the checks gets carded. |

The card philosophy, with its research sources, is in [PRINCIPLES.md](.agents/skills/anki/PRINCIPLES.md).

## Install with an agent

Give your agent this instruction:

> Download all skills from https://github.com/njiedev/anki-skills. Read its README and install them for this project. Preserve existing instructions and skills, and report any conflicts.

The agent should:

1. Clone or download this repository to a temporary directory.
2. Copy the complete folders from `.agents/skills/` into the target's skill directory (`.agents/skills/` for a project, or `~/.claude/skills/` for Claude Code). Keep `anki` and `anki-auto` side by side: `anki-auto` reads `../anki/PRINCIPLES.md` and runs `../anki/anki_tool.py`. Skip identical existing folders; report differing folders instead of overwriting them.
3. Merge the routing guidance from this repository's `AGENTS.md` into the project's `AGENTS.md`. Preserve existing instructions and avoid duplicate entries.
4. Confirm that every `SKILL.md`, `PRINCIPLES.md` and `anki_tool.py` is present. Reload the agent session if the new skills are not discovered.

## Requirements

- [Anki](https://apps.ankiweb.net/) running with the [AnkiConnect](https://ankiweb.net/shared/info/2055492159) add-on.
- Python 3. `anki_tool.py` uses only the standard library.
- A subagent tool is used for the blind-answer check when available; otherwise the agent does that check itself.

If Anki isn't running, `anki` offers to save the cards to a file and `anki-auto` saves them to `~/.claude/anki-data/pending/` for later import.

## Configure

Settings and the card ledger live in `~/.claude/anki-data/`, outside the skill folders, so updating the skills never touches them. To change the defaults, create `~/.claude/anki-data/config.json`:

```json
{"url": "http://127.0.0.1:8765", "deck": "Default", "model": "LLM Basic"}
```

`anki_tool.py setup` creates the `LLM Basic` note type and the deck if they are missing.

## How it learns your taste

Every card the skills add is recorded in `ledger.jsonl` and tagged `llm-run::<run>`. On each run, `anki_tool.py feedback` compares the ledger with your collection: cards you deleted, edited, keep failing, or kept without trouble. The skills use those examples to choose and word the next batch.

## Edit

Edit the relevant `SKILL.md`, `PRINCIPLES.md` or `anki_tool.py`. Run `python .agents/skills/anki/anki_tool.py --help` to see the helper's commands. Keep the routing links valid and include complete skill folders when sharing updates.
