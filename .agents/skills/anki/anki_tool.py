#!/usr/bin/env python3
"""AnkiConnect helper for the `anki` and `anki-auto` skills (stdlib only).

Usage (all commands print JSON or plain text for the agent to read):
  python anki_tool.py ping
  python anki_tool.py setup [--deck "Default"]        # create note type + deck if missing
  python anki_tool.py search "<anki query>" [--limit 40]
  python anki_tool.py lint cards.json                 # deterministic checks, no Anki needed
  python anki_tool.py add cards.json [--run NAME]     # add notes, record them in the ledger
  python anki_tool.py update NOTE_ID --field Back --value "..."   # edit in place (keeps history)
  python anki_tool.py delete NOTE_ID [NOTE_ID ...]    # only when the user asks
  python anki_tool.py feedback [--examples 5]         # reconcile ledger with Anki -> good/bad examples
  python anki_tool.py ledger [--run NAME]             # list cards this skill created

cards.json:
  {"deck": "Default", "cards": [
     {"front": "...", "back": "...", "extra": "...", "source": "...",
      "origin": "general" | "project:<name>", "key": "topic/idea/angle",
      "tags": ["topic::rl::exploration"], "type": "mechanism|diagnose|predict|contrast|when|term",
      "user_quote": "...", "source_quote": "..."}]}

Data lives in ~/.claude/anki-data/ (config.json, ledger.jsonl) so skill updates never touch it.
"""
import argparse
import datetime as dt
import html
import json
import os
import re
import sys
import urllib.request

DATA = os.path.join(os.path.expanduser("~"), ".claude", "anki-data")
CONFIG = os.path.join(DATA, "config.json")
LEDGER = os.path.join(DATA, "ledger.jsonl")
DEFAULTS = {"url": "http://127.0.0.1:8765", "deck": "Default", "model": "LLM Basic"}
FIELDS = ["Front", "Back", "Extra", "Source", "Origin", "Key"]

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def config():
    cfg = dict(DEFAULTS)
    if os.path.exists(CONFIG):
        with open(CONFIG, encoding="utf-8") as f:
            cfg.update(json.load(f))
    return cfg


def save_config(cfg):
    os.makedirs(DATA, exist_ok=True)
    with open(CONFIG, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2)


def call(action, **params):
    body = json.dumps({"action": action, "version": 6, "params": params}).encode()
    req = urllib.request.Request(config()["url"], body, {"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            out = json.loads(r.read())
    except OSError as e:
        sys.exit(f"ERROR: AnkiConnect not reachable at {config()['url']} ({e}). "
                 "Is desktop Anki open with the AnkiConnect add-on?")
    if out.get("error"):
        raise RuntimeError(f"{action}: {out['error']}")
    return out["result"]


def strip(s):
    return html.unescape(re.sub(r"<[^>]+>", " ", s or "")).strip()


def words(s):
    return re.findall(r"[A-Za-z0-9_\-]+", strip(s).lower())


def load_cards(path):
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    return data.get("deck") or config()["deck"], data["cards"]


def read_ledger():
    rows = []
    if os.path.exists(LEDGER):
        with open(LEDGER, encoding="utf-8") as f:
            rows = [json.loads(l) for l in f if l.strip()]
    return rows


# ---------------------------------------------------------------- commands

def cmd_ping(a):
    print(json.dumps({"ankiconnect_version": call("version"), "url": config()["url"],
                      "decks": call("deckNames")}))


def cmd_setup(a):
    cfg = config()
    if a.deck:
        cfg["deck"] = a.deck
    save_config(cfg)
    if cfg["model"] not in call("modelNames"):
        call("createModel", modelName=cfg["model"], inOrderFields=FIELDS, isCloze=False,
             css=(".card{font-family:system-ui,sans-serif;font-size:20px;text-align:left;"
                  "max-width:42em;margin:auto}.extra{margin-top:1em;font-size:16px;color:#888}"
                  ".src{margin-top:.6em;font-size:12px;color:#999}"),
             cardTemplates=[{"Name": "Card 1", "Front": "{{Front}}",
                             "Back": "{{FrontSide}}<hr id=answer>{{Back}}"
                                     "{{#Extra}}<div class=extra>{{Extra}}</div>{{/Extra}}"
                                     "{{#Source}}<div class=src>{{Source}}</div>{{/Source}}"}])
        print(f"created note type {cfg['model']}")
    call("createDeck", deck=cfg["deck"])
    print(json.dumps({"deck": cfg["deck"], "model": cfg["model"], "data": DATA}))


def cmd_search(a):
    ids = call("findNotes", query=a.query)[: a.limit]
    for n in call("notesInfo", notes=ids) if ids else []:
        f = n["fields"]
        first = next(iter(f.values()))["value"] if f else ""
        back = (f.get("Back") or f.get("Extra") or {"value": ""})["value"]
        print(json.dumps({"noteId": n["noteId"], "front": strip(f.get("Front", {"value": first})["value"]),
                          "back": strip(back)[:200], "tags": n["tags"]}, ensure_ascii=False))
    print(f"# {len(ids)} notes shown for query: {a.query}")


PRONOUN_START = re.compile(r"^\s*(it|this|that|these|those|they|the above|above)\b", re.I)
STOP = set("the a an of to in on for and or is are be by with what why how when which does do "
           "can its it this that as at from into than then not no your you our we".split())


def lint_card(c):
    issues = []
    front, back = strip(c.get("front")), strip(c.get("back"))
    if not front or not back:
        return ["empty front or back"]
    nb = len(words(back))
    if nb > 20:
        issues.append(f"back has {nb} words (max 20; move detail to extra)")
    if PRONOUN_START.match(front):
        issues.append("front starts with a context-free pronoun")
    if front.count("?") > 1:
        issues.append("front asks more than one question")
    if re.search(r"\b(and why|and how|and what|name (two|three|\d))\b", front, re.I):
        issues.append("front looks compound (and why / name N)")
    bw = [w for w in words(back) if w not in STOP and len(w) > 3]
    fw = set(words(front))
    leaked = [w for w in bw if w in fw]
    if bw and len(leaked) >= max(2, len(bw) // 2):
        issues.append(f"answer words appear on the front: {sorted(set(leaked))}")
    if re.search(r"(�|Ã.|â€|I\?\()", c.get("front", "") + c.get("back", "")):
        issues.append("broken characters (encoding)")
    if not c.get("origin"):
        issues.append("missing origin (general | project:<name>)")
    if not c.get("user_quote") or not c.get("source_quote"):
        issues.append("missing user_quote or source_quote (grounding)")
    if re.search(r"\b(yes or no|true or false)\b|\b[a-d]\)", front, re.I):
        issues.append("multiple choice / yes-no format")
    return issues


def cmd_lint(a):
    _, cards = load_cards(a.file)
    bad = 0
    for i, c in enumerate(cards, 1):
        issues = lint_card(c)
        bad += bool(issues)
        print(f"{i:>2}. {'OK ' if not issues else 'FIX'} {strip(c.get('front'))[:90]}")
        for s in issues:
            print(f"      - {s}")
    print(f"# {len(cards) - bad}/{len(cards)} pass")
    sys.exit(1 if bad else 0)


def cmd_add(a):
    cfg = config()
    deck, cards = load_cards(a.file)
    run = a.run or dt.datetime.now().strftime("%Y-%m-%d-%H%M")
    if cfg["model"] not in call("modelNames"):
        sys.exit("ERROR: note type missing; run `setup` first")
    call("createDeck", deck=deck)
    os.makedirs(DATA, exist_ok=True)
    added = []
    with open(LEDGER, "a", encoding="utf-8") as led:
        for i, c in enumerate(cards, 1):
            origin = c.get("origin", "general")
            tags = list(c.get("tags", [])) + ["llm", f"llm-run::{run}",
                                              "origin::" + origin.replace(":", "::").replace(" ", "-")]
            note = {"deckName": deck, "modelName": cfg["model"],
                    "fields": {"Front": c["front"], "Back": c["back"], "Extra": c.get("extra", ""),
                               "Source": c.get("source", ""), "Origin": origin, "Key": c.get("key", "")},
                    "tags": tags, "options": {"allowDuplicate": False, "duplicateScope": "deck"}}
            try:
                nid = call("addNote", note=note)
            except RuntimeError as e:
                print(f"{i:>2}. SKIPPED ({e}) {strip(c['front'])[:80]}")
                continue
            cids = call("findCards", query=f"nid:{nid}")
            led.write(json.dumps({"noteId": nid, "cardIds": cids, "run": run, "deck": deck,
                                  "date": dt.date.today().isoformat(), "front": c["front"],
                                  "back": c["back"], "extra": c.get("extra", ""), "origin": origin,
                                  "key": c.get("key", ""), "type": c.get("type", ""),
                                  "source": c.get("source", ""), "user_quote": c.get("user_quote", ""),
                                  "source_quote": c.get("source_quote", "")}, ensure_ascii=False) + "\n")
            added.append(nid)
            print(f"{i:>2}. added {nid}  {strip(c['front'])[:80]}")
    print(f"# run {run}: {len(added)}/{len(cards)} added to {deck}; find them in Anki with tag:llm-run::{run}")


def cmd_update(a):
    call("updateNoteFields", note={"id": int(a.note), "fields": {a.field: a.value}})
    print(f"updated {a.note}.{a.field}")


def cmd_delete(a):
    call("deleteNotes", notes=[int(n) for n in a.notes])
    print(f"deleted {len(a.notes)} notes")


def cmd_ledger(a):
    for r in read_ledger():
        if not a.run or r["run"] == a.run:
            print(f"{r['run']}  {r['noteId']}  [{r.get('origin','')}] {strip(r['front'])[:90]}")


def cmd_feedback(a):
    rows = read_ledger()
    if not rows:
        print("# ledger empty: no feedback yet")
        return
    info = {n["noteId"]: n for n in call("notesInfo", notes=[r["noteId"] for r in rows]) if n}
    cids = [c for r in rows for c in r.get("cardIds", [])]
    cards = {c["cardId"]: c for c in call("cardsInfo", cards=cids) if c} if cids else {}
    out = {"deleted": [], "edited": [], "failing": [], "suspended": [], "good": [], "young": []}
    today = dt.date.today()
    for r in rows:
        n = info.get(r["noteId"])
        base = {"front": strip(r["front"]), "back": strip(r["back"]), "origin": r.get("origin"),
                "type": r.get("type"), "date": r["date"]}
        if not n:
            out["deleted"].append(base)
            continue
        f = {k: v["value"] for k, v in n["fields"].items()}
        if strip(f.get("Front")) != base["front"] or strip(f.get("Back")) != base["back"]:
            out["edited"].append({**base, "now_front": strip(f.get("Front")), "now_back": strip(f.get("Back"))})
        cs = [cards[c] for c in r.get("cardIds", []) if c in cards]
        lapses = max((c.get("lapses", 0) for c in cs), default=0)
        ivl = max((c.get("interval", 0) for c in cs), default=0)
        if any(c.get("queue") == -1 for c in cs):
            out["suspended"].append({**base, "lapses": lapses})
        elif lapses >= 3 or "leech" in n.get("tags", []):
            out["failing"].append({**base, "lapses": lapses})
        elif ivl >= 21 and lapses == 0:
            out["good"].append({**base, "interval": ivl})
        else:
            age = (today - dt.date.fromisoformat(r["date"])).days
            out["young"].append({**base, "age_days": age, "lapses": lapses})
    k = a.examples
    print(json.dumps({"counts": {key: len(v) for key, v in out.items()},
                      "deleted": out["deleted"][-k:], "edited": out["edited"][-k:],
                      "failing": out["failing"][-k:], "suspended": out["suspended"][-k:],
                      "good": out["good"][-k:]}, ensure_ascii=False, indent=1))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="cmd", required=True)
    s.add_parser("ping").set_defaults(fn=cmd_ping)
    q = s.add_parser("setup"); q.add_argument("--deck"); q.set_defaults(fn=cmd_setup)
    q = s.add_parser("search"); q.add_argument("query"); q.add_argument("--limit", type=int, default=40)
    q.set_defaults(fn=cmd_search)
    q = s.add_parser("lint"); q.add_argument("file"); q.set_defaults(fn=cmd_lint)
    q = s.add_parser("add"); q.add_argument("file"); q.add_argument("--run"); q.set_defaults(fn=cmd_add)
    q = s.add_parser("update"); q.add_argument("note"); q.add_argument("--field", required=True)
    q.add_argument("--value", required=True); q.set_defaults(fn=cmd_update)
    q = s.add_parser("delete"); q.add_argument("notes", nargs="+"); q.set_defaults(fn=cmd_delete)
    q = s.add_parser("feedback"); q.add_argument("--examples", type=int, default=5)
    q.set_defaults(fn=cmd_feedback)
    q = s.add_parser("ledger"); q.add_argument("--run"); q.set_defaults(fn=cmd_ledger)
    a = p.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
