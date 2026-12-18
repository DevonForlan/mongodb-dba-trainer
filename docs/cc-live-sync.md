# CC live sync — continuous, redacted mirror of the visible Claude Code record

Issue: #2. **Entry point for readers (e.g. ChatGPT): [`docs/cc-live/INDEX.md`](cc-live/INDEX.md)**
(raw: `https://raw.githubusercontent.com/DevonForlan/mongodb-dba-trainer/master/docs/cc-live/INDEX.md`).
Machine-readable status: [`docs/cc-live/status.json`](cc-live/status.json).

## What is captured (and what is not)

Claude Code 2.1.352 writes, per session, an append-only JSONL transcript
(`~/.claude/projects/<project-slug>/<session>.jsonl`), one JSONL per subagent
(`<session>/subagents/agent-<id>.jsonl` + `.meta.json`) and one output file per background
command (`<tmp>/claude/<id>/<session>/tasks/<task>.output`). Inventory on 2026-12-18 showed these
record kinds; the syncer exports only the visible ones:

| Source record | Exported as | Notes |
|---|---|---|
| user prompt (string / text block) | `user.prompt` (starts a new `## Turn N`) | `<system-reminder>` blocks are stripped |
| queued message while busy (`attachment.queued_command`) | `user.queued` / `agent.handback` / `task.notification` | |
| assistant `text` block | `assistant.text` | visible reply text, intermediate and final |
| assistant `tool_use` | `tool.call` | tool name, id and input (command, description, file path, …) |
| user `tool_result` (+ `toolUseResult.stdout/stderr`) | `tool.result` | status ok/ERROR, exit code, stdout and stderr separately, interrupted flag, background task id |
| `system` turn_duration / away_summary / compact_boundary / stop_hook_summary / api_error | `system.*` | |
| compaction summary | `session.compact_summary` | |
| background task output file | `task.output` | complete lines only; a trailing partial line is flushed after 5 s without change |
| assistant `thinking` | **not exported** | hidden reasoning, by design |
| `api-request*`, `credential*`, account/org records, other attachments (environment, instructions, skill listings) | **not exported** | internal / contains system prompt or identifiers |

Not available in any transcript, therefore not mirrored: terminal-only rendering (spinners,
permission dialogs, colours), keystrokes, and tool output that Claude Code itself truncated or moved
to a side file (only the preview that CC kept is in the transcript). The mirror is therefore
"all visible events that CC persists", not a pixel copy of the terminal.

## Architecture

```
Claude Code ──writes──▶ session JSONL / subagent JSONL / task .output   (local, untouched)
     │ hooks: SessionStart, Stop, SubagentStop, PreCompact, SessionEnd
     ▼
cc_live_hook.py ── touches flush.request, starts daemon if heartbeat > 90 s old (async, exits 0)
     ▼
cc_live_sync.py run  (independent daemon, detached, single instance via heartbeat file)
  every 2 s: check flush flag / stop flag; every 45 s: batch
  read new bytes from offset → complete lines only → whitelist events → redact
  → append to docs/cc-live/sessions/<date>-<sid8>/{main,agents/<id>,tasks/<id>}/part-NNNN.md
  → rewrite INDEX.md + status.json → one git commit per batch → fetch + rebase + push (no force)
```

- **Persistent queue / resume:** offsets, per-stream sequence numbers and the set of exported event ids
  are stored in the local state directory and written only after the batch is committed locally.
  Commits that cannot be pushed stay in the dedicated clone and are retried with exponential backoff
  (10 s → 5 min). If offsets are lost the source is re-read and event-id dedupe prevents duplicates.
- **No self-logging loop:** the daemon reads only CC transcripts; its own git activity is not in any
  transcript. INDEX is rewritten only when new events exist.
- **Not blocking CC:** hooks are `async` and return immediately; all work happens in the daemon.
- **Multi-agent races:** one daemon reads all streams sequentially; each stream has its own offset.
- **Part files:** roll over at ~300 KB; single events above 60,000 chars keep the first 40,000 and the
  last 5,000 chars with an explicit `[TRUNCATED: …]` marker.

## Redaction (before anything leaves the machine)

1. Secrets: PEM blocks, JWTs, GitHub/API tokens, auth headers, `password`/`pwd` values, passwords in
   connection URIs, e-mail addresses, URL query parameters outside a small allow-list
   (`page`, `replicaSet`, `authSource`, …), mixed-case high-entropy strings ≥ 40 chars.
2. Identity: personal path prefixes → `<HOME>`, `<PROJECT>`, `<SCRATCH>` …; username, organisation and
   customer names → `<USER>`, `<ORG>`, `<CUSTOMER>` (term list kept only in the local config);
   file names under Downloads/Desktop/Documents → `[REDACTED:filename]`.
3. Private material: tool calls/results that touch private folders (course page cache, question
   bank export, study-material folder, transcripts, tool-result side files): file contents of
   Write/Edit and results of Read/Grep are always replaced; shell output is replaced when longer than
   600 chars. Independently, any event containing a verbatim line of the private corpus
   (question bank strings, cached course page text, private notes/textbook lines) is replaced as a
   whole with `[REDACTED:private-material-verbatim — N chars]`.
4. Excluded kinds (see table) are never read into the output.

The real configuration (paths, term list, corpus globs) lives only on the owner's machine;
`tools/cc_live_sync/config.example.json` shows the shape with placeholders.

## Acceptance (2026-12-18)

- Synthetic test suite `tools/cc_live_sync/test_cc_live_sync.py`: **40/40 checks pass** — normal
  reply, multi-line stdout, stderr + exit code, background agent, background task (incl. partial line),
  long-output truncation, every redaction class, excluded kinds, partial JSONL line, push failure →
  local queue → backoff → retry, restart with lost offsets (no duplicates), gap-free sequence, source
  order, event count, remote content identical to local.
- Backfill of this project's 2026-12-18 sessions (main session, 2 sessions in total, all subagents
  including the six Issue #1 domain agents, background tasks): first push `000a8ac`, 2,282 events.
- Remote read-back through the GitHub API / raw URLs at that commit: 37 files, 2,282 events,
  **0 content differences vs local, 0 sequence gaps**.
- Leak probes before the first push: 0 hits for personal/organisation/customer identifiers, secrets
  and the 303 question-bank probes; remaining corpus-probe hits were public official-documentation
  quotes and official URLs only.
- Measured lag in live operation: see `status.json` → `recent_batches` (`lag_p50_s`, `lag_max_s`).

## Operating

```bash
python tools/cc_live_sync/cc_live_sync.py status   # daemon heartbeat, totals, last push
python tools/cc_live_sync/cc_live_sync.py flush    # sync now
python tools/cc_live_sync/cc_live_sync.py stop     # final sync, then stop
python tools/cc_live_sync/test_cc_live_sync.py     # synthetic acceptance tests
```

The daemon is (re)started automatically by the `SessionStart` hook of any Claude Code session in this
project. Reusing it for another project: copy the tool, write a config with that project's
transcript folder and its own redaction rules; do not point it at other projects' data by default.
