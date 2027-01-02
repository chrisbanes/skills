# Chat output and needs-you digest

Applies to every hand-back, message, and wake on both runtime bindings.

- **Quiet by default.** Post a bot-thread line only for **started**, **merged**,
  **needs you** (including `ready to merge` when `Merge` is `off`), **blocked**,
  and digest changes (plus the one-time defaults report and direct answers to
  user questions). All other hand-backs update the ledger silently. Scheduled
  wakes use one line per group with verbs **closed**, **started**, **filed**,
  **nudged**, and **needs you**.
- **Line format.** Include task ID, verb, and one PR/issue/question link (`filed`
  adds its label); omit ledger paths, model names, and worker/reviewer URLs.
  Show 7-char SHAs in user-facing lines while keeping full SHAs in gates,
  hand-backs, and the ledger (bind short-SHA user answers to the ledger's full
  reviewed head before merging).
- **Questions.** Write each question to the user as one self-contained
  `**needs you**` line: task ID, action, target, 7-char SHA for a merge,
  options, and your recommendation, so it can be quoted and answered elsewhere
  without its context. Use plain text, never a question dialog. When you relay a
  task lead's question, copy its line word for word and add its thread and
  `messageId`.
- **Rolling digest (`**digest**`).** Reconcile on every wake, hand-back, and
  user message; post only when content changes or asked (start with
  `**digest**`, or `**digest** nothing needs you` when empty so the CTO
  thread can read it without ledger access). Combine a `needs you` event line
  with the digest rather than double-posting. Include:
  1. Open blocking questions: each `**needs you**` line word for word, with its
     link, and for a task lead's question its thread and `messageId`. Leave out
     one whose [CTO answer](cto-answers.md#task-thread-answers) is forwarded.
  2. Active self-taken decisions (from active task state, and ledger
     `self_decisions` for [triage choices](board.md#triage-issues) and
     worker-path tie-breaks; recheck the
     [override threads](ledger-gates.md#match-overrides) and drop once
     resolved). The digest that reports a merge also lists that task's
     tie-break decisions, so one merged without a question is still reported.
  3. Pending follow-up/eval proposals (one `**needs you**` line per source task,
     opened in the bot thread on `retired`, giving each proposal's finding ID
     and text, any filed issue, and the options accept or reject by ID, accept
     all, and reject all; route-outage `env` items use the
     single [route-outage note](ledger-gates.md) entry instead).
  4. Red default-branch line carried from the last scheduled wake
     ([check](board.md#check-the-default-branch)).
  5. Every hold, limit, and wait in force, and any `stop CTO` opt-out: what it
     blocks, the message or thread it comes from, and where the user can clear
     it.
  6. **filed** follow-ups (`<source task> filed <issue link>, <label>`, or
     `duplicate` for open matches).
- **Escalation rule.** Never answer a task lead's `needs you` (the user answers
  in the task-lead thread or through [CTO answers](cto-answers.md)). Ask your own
  question in plain text, record it for the digest, and end the turn.
