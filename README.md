<p align="center">
  <img src=".github/social-preview.png" alt="Claude Playbook Loop — a self-modifying rulebook" width="100%">
</p>

# Claude Playbook Loop

**A 200-line Python loop that lets Claude rewrite its own rules every night.**

Most AI agents have memory. Very few have *opinions that change with evidence.*
This repo gives you a tiny pattern: a markdown playbook of rules + a nightly
loop that diffs the rules against fresh data and rewrites them.

Point it at your IG analytics, your build metrics, your customer support
threads — anywhere you have rules that should evolve. The playbook is just a
markdown file. You can read it. You can edit it. So can the model.

Companion to [claude-memory-framework](https://github.com/HUANGCHIHHUNGLeo/claude-memory-framework) — that one classifies what to remember; this one decides what to *change*.

---

## The pattern, in 60 seconds

```
playbook.md  ──►  load rules + log
                       │
                       ▼
   evidence.json  ──►  ask Claude: which rules survived today?
                       │
                       ▼
         Claude returns at most 2 changes + a one-line log entry
                       │
                       ▼
              apply diff, append log, write file
```

Three rules, no framework:

1. **The playbook is markdown.** You can `git diff` it. You can edit it
   between runs. There's no database.
2. **Conservative by default.** The model is told "no change is better than
   a noisy change." It returns at most 2 edits per run.
3. **Evidence-cited.** Every change must point to a row in your data. If it
   can't, it doesn't ship.

---

## Try it

```bash
pip install anthropic
export ANTHROPIC_API_KEY=sk-ant-...

python playbook_loop.py \
  --playbook example/playbook.md \
  --evidence example/evidence.json \
  --dry-run
```

You'll see the JSON diff Claude proposes. Drop `--dry-run` to apply it.

---

## What this is *not*

- Not an agent framework. There are no tools, no planner, no graph.
- Not a memory system. Use [claude-memory-framework](https://github.com/HUANGCHIHHUNGLeo/claude-memory-framework) for that.
- Not a vector store. The whole rulebook fits in a context window.
- Not magic. The model can still make bad calls — that's why every change
  cites its evidence and lands as one git commit you can revert.

---

## Why a markdown file instead of a database

Because the rules are short, you want to read them yourself, and you want
the model to read them too. A markdown file with a `## Rules` section and a
`## Iteration log` section is the simplest representation that satisfies all
three constraints. The day you outgrow it, you'll know.

---

## Built by

[@kanisleo328](https://www.threads.net/@kanisleo328) — solo founder running
[Cortexos](https://leoaido.com), an AI system for one-person companies.

This is the loop that rewrites my IG copy playbook every night at 20:07.

## License

MIT
