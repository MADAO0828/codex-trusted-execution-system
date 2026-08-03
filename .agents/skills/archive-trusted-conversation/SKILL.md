---
name: archive-trusted-conversation
description: Archive a specifically requested Codex task or thread into a readable, redacted Markdown record using only an official thread-reading interface. Use only when the user explicitly asks to archive, export, or preserve a Codex conversation; never read raw session JSONL, encrypted payloads, secrets, or unbounded tool output.
---

# Archive Trusted Conversation

Create a reviewable Markdown archive of an explicitly selected Codex task while
preserving provenance and making the completeness boundary visible. The archive
is a redacted summary, not a byte-for-byte session dump.

## Authorization and source gate

1. Require an explicit user request naming the task/thread or a stable task ID.
   Do not trigger this skill for ordinary status reports, summaries, or
   handoffs.
2. Read conversation material only through the platform's official thread
   reading interface when one is exposed (for example, a `read_thread`-style
   connector). Do not open, search, parse, copy, or hash raw session JSONL,
   backup JSONL, encrypted payloads, or internal session stores.
3. If the official interface is unavailable, archive only the user-supplied or
   currently visible context and set `source_limit` and `completeness` to
   `UNKNOWN`/partial. Never infer missing turns.
4. Record the source method, task ID, retrieval time, and any unavailable
   source in the archive. A tool name, UI label, or file path alone is not
   proof that the full thread was read.

## Redaction rules

- Keep user and assistant prose plus key decisions, results, tests, artifacts,
  blockers, and next actions in readable chronological order.
- Summarize tool calls as purpose, bounded result, and status. Omit raw request
  payloads, full long outputs, stack traces containing sensitive data, and
  repetitive progress chatter.
- Replace passwords, API keys, access tokens, cookies, signatures, private
  identifiers, personal data, session bodies, and other credentials with
  `[REDACTED:<category>]`. Do not preserve enough surrounding text to
  reconstruct a secret.
- Do not claim “全文” or “complete” unless the official reader returned the
  complete requested range and the result was independently checked. Otherwise
  state the exact visible range and the limitation.

## Markdown output contract

Write one UTF-8 (no BOM), LF-terminated Markdown file per requested task,
preferably `docs/conversations/<task-id>.md`. Include these fields near the
top:

```yaml
task_id: <stable id>
source_method: <official thread reader | current visible context | user supplied>
source_limit: <explicit boundary>
completeness: COMPLETE | PARTIAL | UNKNOWN
redaction: applied; secrets and raw session payloads excluded
```

Then include concise sections: scope and authorization, chronological
conversation record, key results and evidence, tool-call summaries, unresolved
items, and provenance/redaction notes. Keep unknowns explicit and do not fill
gaps with plausible text.

## Verification checklist

- Confirm the output path is inside the authorized workspace and no existing
  file outside the package was touched.
- Search the generated Markdown for common secret markers (`token`, `api_key`,
  `password`, `BEGIN ... KEY`, cookie/session fields) and inspect matches; keep
  only redacted labels or ordinary non-sensitive prose.
- Check UTF-8 without BOM and LF line endings.
- Report the archive path, source boundary, redaction check, and any missing
  official-reader evidence. Do not commit, push, publish, or modify global
  Codex configuration as part of archiving.
