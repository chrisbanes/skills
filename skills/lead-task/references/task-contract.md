# Task-lead brief and hand-backs

Require these brief fields before proceeding:

- Task ID, canonical repository, verified default branch and base SHA, T3
  project and environment, and bot thread handle.
- Ledger path for read-only lookup and the task state-file path.
- `Authority: <bot thread ID> message <messageId>` for Chris's original
  authorization, plus the verbatim request and source (chat or issue URL).
- Bounded outcome, acceptance and checks, coarse expected files, and approved
  plan path or `plan when material`. Include rejected approaches on redispatch.
- For a named issue, the verified tracker and code-host identities, stable
  root and item identities, covered acceptance, dependencies and holds,
  selected delivery target branch and exact base SHA, and any verified effective
  plan pointer. The bot's default branch still identifies its facts.
- For closure-only work, name the exact issue and its integrated acceptance
  checks with an empty implementation scope. The lead starts no worker or
  candidate reviewer.
- Scope of permitted writes. Merging, auto-merge, ledger writes and changes
  to other tasks' threads are outside this assignment.
- The hand-back formats below.

Use `t3_thread_send` to the bot, with the task ID first:

- `<id> handles: worker <handle>, reviewer <handle>` on each launch. Include
  the worker at its launch and append the reviewer when available. Preserve
  verbatim handles.
- `<id> paths: <refined files>` after planning. Wait for `go`.
- `<id> needs you: <question link>` or `<id> blocked: <reason>`.
- `<id> ready to merge at <SHA>, PR <URL>, reviewer <handle>`.
- `<id> issue outcome: <issue URL>, acceptance <evidence>, closure <state>, next <action>`
  for merged, no-change or closure-only issue work. Specify checked base
  and any delivered head and include scoped closure evidence or exact pending
  reason. Use `retired` only when acceptance and closure are verified.
- `<id> retired` or `<id> cleanup pending: <what>`.

Verify the sender against the ledger binding before acting on bot messages:

- `<id> go` after the overlap recheck.
- `<id> merged at <SHA>` after merge.
- `<id> stop` to stop writers and preserve the branch, PR and worktree.
- `<id> nudge <occurrence key>` to rebuild. Use the key to reconcile repeats.
- `<id> lead replaced: <new bot thread>` to check the new binding.
