#!/usr/bin/env python3
"""Guess the next token: the README game.

A visitor clicks one of four candidate tokens in the README; each link opens a
pre-filled issue titled `guess|<prompt_id>|<token>`. The game workflow runs this
script with the issue title and author, which scores the guess, updates the
leaderboard in state.json, moves to the next prompt and rewrites the block
between `<!-- game starts -->` and `<!-- game ends -->` in README.md.

Usage:
  play.py --issue-title "guess|3|np" --author someone        # real turn
  play.py --issue-title "guess|3|np" --dry-run               # print, write nothing
  play.py --render                                           # redraw block from state
Exit codes: 0 scored, 2 title not a valid guess, 3 guess is for a stale prompt.
"""

import argparse
import json
import re
import sys
from pathlib import Path
from urllib.parse import quote

HERE = Path(__file__).parent
ROOT = HERE.parent
REPO = "anushkarajput-dev/anushkarajput-dev"
PROMPTS = {p["id"]: p for p in json.loads((HERE / "prompts.json").read_text())}
STATE_PATH = HERE / "state.json"
README = ROOT / "README.md"
TITLE_RE = re.compile(r"^guess\|(\d+)\|(.+)$")


def load_state():
    return json.loads(STATE_PATH.read_text())


def parse_title(title):
    m = TITLE_RE.match(title.strip())
    if not m:
        return None
    pid, token = int(m.group(1)), m.group(2).strip()
    if pid not in PROMPTS or token not in PROMPTS[pid]["options"]:
        return None
    return pid, token


def score(state, pid, token, author):
    """Apply one guess. Returns (result dict) or raises ValueError if stale."""
    if pid != state["current"]:
        raise ValueError(f"prompt {pid} is not the current prompt ({state['current']})")
    p = PROMPTS[pid]
    correct = token == p["answer"]
    row = state["leaderboard"].setdefault(author, {"guesses": 0, "correct": 0})
    row["guesses"] += 1
    row["correct"] += int(correct)
    state["last"] = {"author": author, "prompt_id": pid, "guess": token,
                     "answer": p["answer"], "correct": correct, "source": p["source"]}
    ids = sorted(PROMPTS)
    state["current"] = ids[(ids.index(pid) + 1) % len(ids)]
    return state["last"]


def link(pid, token):
    title = quote(f"guess|{pid}|{token}", safe="")
    body = quote("Click **Submit new issue**. The game will score your guess, "
                 "close this issue and update the README.", safe="")
    return f"https://github.com/{REPO}/issues/new?title={title}&body={body}"


def render(state):
    p = PROMPTS[state["current"]]
    out = ["### Guess the next token", "",
           "Predicting the next token is a language model's entire job. Your turn. "
           "Click the token that really comes next; your guess opens an issue, a bot scores it, "
           "and this README updates within a minute.", "",
           f"> **{p['prefix']}** ▁", "",
           "| " + " | ".join(f"[`{o}`]({link(p['id'], o)})" for o in p["options"]) + " |",
           "|" + "---|" * len(p["options"])]
    last = state.get("last")
    if last:
        verdict = "guessed right" if last["correct"] else f"guessed `{last['guess']}`; it was `{last['answer']}`"
        out += ["", f"Last move: **@{last['author']}** {verdict} on "
                    f"*{PROMPTS[last['prompt_id']]['prefix']}* ({last['source']})."]
    board = sorted(state["leaderboard"].items(),
                   key=lambda kv: (-kv[1]["correct"], kv[1]["guesses"], kv[0]))[:10]
    if board:
        out += ["", "| Player | Correct | Guesses |", "|---|---:|---:|"]
        out += [f"| @{a} | {r['correct']} | {r['guesses']} |" for a, r in board]
    else:
        out += ["", "No one has played yet. First correct guess tops the board."]
    return "\n".join(out)


def write_block(text):
    pat = re.compile(r"<!-- game starts -->.*?<!-- game ends -->", re.S)
    src = README.read_text()
    assert pat.search(src), "game markers missing from README.md"
    README.write_text(pat.sub(lambda _: f"<!-- game starts -->\n{text}\n<!-- game ends -->", src))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--issue-title")
    ap.add_argument("--author", default="someone")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--render", action="store_true")
    a = ap.parse_args()
    state = load_state()

    if a.issue_title:
        parsed = parse_title(a.issue_title)
        if not parsed:
            print("not a guess", file=sys.stderr)
            sys.exit(2)
        try:
            result = score(state, *parsed, a.author)
        except ValueError as e:
            print(f"stale: {e}", file=sys.stderr)
            sys.exit(3)
        msg = ("Correct!" if result["correct"] else f"Not quite: it was `{result['answer']}`.") \
            + f" ({result['source']})"
        print(msg)
    elif not a.render:
        ap.error("give --issue-title or --render")

    block = render(state)
    if a.dry_run:
        print(block)
        return
    STATE_PATH.write_text(json.dumps(state, indent=2) + "\n")
    write_block(block)


if __name__ == "__main__":
    main()
