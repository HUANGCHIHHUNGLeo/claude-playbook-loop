#!/usr/bin/env python3
"""
playbook_loop.py — a tiny self-modifying playbook loop for Claude Code.

The idea: instead of asking an LLM to "remember what worked," write the rules
to a markdown file the LLM can read AND rewrite. Every run, the loop:

  1. Loads the current playbook (rules + iteration log)
  2. Pulls fresh evidence (your data source — Threads stats, build metrics, etc.)
  3. Asks Claude to diff the rules against evidence and propose changes
  4. Applies the diff and appends one line to the iteration log

Run it on a cron, point it at your data, and the playbook rewrites itself.

Usage:
    python playbook_loop.py --playbook playbook.md --evidence evidence.json

Config via env:
    ANTHROPIC_API_KEY    required
    PLAYBOOK_MODEL       defaults to claude-sonnet-4-6
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys
from pathlib import Path

try:
    from anthropic import Anthropic
except ImportError:
    sys.exit("missing dep: pip install anthropic")

MODEL = os.environ.get("PLAYBOOK_MODEL", "claude-sonnet-4-6")
LOG_HEADER = "## Iteration log"

SYSTEM = """You maintain a living playbook of rules.

You will receive:
  1. The current playbook markdown (rules + an iteration log)
  2. Fresh evidence (data the rules should be tested against)

Your job:
  - Decide which rules were validated, contradicted, or are now irrelevant
  - Propose AT MOST 2 changes (add / modify / delete a rule)
  - Be conservative — no change is better than a noisy change
  - Each change must cite the evidence row that justifies it

Return STRICT JSON:
{
  "changes": [
    {"op": "add"|"modify"|"delete", "rule": "<text>", "reason": "<one line>"}
  ],
  "log_line": "<one line summary for the iteration log, max 120 chars>"
}
If nothing should change, return {"changes": [], "log_line": "no change — <reason>"}.
"""


def load_playbook(path: Path) -> str:
    if not path.exists():
        sys.exit(f"playbook not found: {path}")
    return path.read_text(encoding="utf-8")


def load_evidence(path: Path) -> str:
    if not path.exists():
        sys.exit(f"evidence not found: {path}")
    return path.read_text(encoding="utf-8")


def call_claude(playbook: str, evidence: str) -> dict:
    client = Anthropic()
    msg = client.messages.create(
        model=MODEL,
        max_tokens=1024,
        system=SYSTEM,
        messages=[{
            "role": "user",
            "content": (
                f"<playbook>\n{playbook}\n</playbook>\n\n"
                f"<evidence>\n{evidence}\n</evidence>"
            ),
        }],
    )
    text = "".join(b.text for b in msg.content if hasattr(b, "text")).strip()
    if text.startswith("```"):
        text = text.strip("`")
        text = text.split("\n", 1)[1] if "\n" in text else text
        text = text.rsplit("```", 1)[0]
    return json.loads(text)


def apply_changes(playbook: str, plan: dict) -> str:
    """Naive apply: rewrite the rules section line-by-line.

    Looks for a `## Rules` section. Each rule is a `- ` bullet.
    Modifies / appends / removes lines that fuzzy-match.
    """
    lines = playbook.splitlines()
    try:
        rules_start = next(i for i, ln in enumerate(lines) if ln.strip().lower() == "## rules")
    except StopIteration:
        sys.exit("playbook is missing a `## Rules` section")
    rules_end = len(lines)
    for i in range(rules_start + 1, len(lines)):
        if lines[i].startswith("## "):
            rules_end = i
            break

    rules = lines[rules_start + 1: rules_end]

    def find(rule: str) -> int:
        target = rule.lower()[:30]
        for i, ln in enumerate(rules):
            if target and target in ln.lower():
                return i
        return -1

    for ch in plan.get("changes", []):
        op, rule = ch["op"], ch["rule"]
        if op == "add":
            rules.append(f"- {rule}")
        elif op == "delete":
            i = find(rule)
            if i >= 0:
                rules.pop(i)
        elif op == "modify":
            i = find(rule)
            new = f"- {rule}"
            if i >= 0:
                rules[i] = new
            else:
                rules.append(new)

    return "\n".join(lines[: rules_start + 1] + rules + lines[rules_end:])


def append_log(playbook: str, line: str) -> str:
    today = dt.date.today().isoformat()
    entry = f"- {today}｜{line}"
    if LOG_HEADER not in playbook:
        return playbook.rstrip() + f"\n\n{LOG_HEADER}\n\n{entry}\n"
    return playbook.rstrip() + f"\n{entry}\n"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--playbook", required=True, type=Path)
    ap.add_argument("--evidence", required=True, type=Path)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    playbook = load_playbook(args.playbook)
    evidence = load_evidence(args.evidence)

    plan = call_claude(playbook, evidence)
    print(json.dumps(plan, ensure_ascii=False, indent=2))

    if args.dry_run:
        return

    updated = apply_changes(playbook, plan)
    updated = append_log(updated, plan.get("log_line", "no log line"))
    args.playbook.write_text(updated, encoding="utf-8")
    print(f"\n✓ wrote {args.playbook}")


if __name__ == "__main__":
    main()
