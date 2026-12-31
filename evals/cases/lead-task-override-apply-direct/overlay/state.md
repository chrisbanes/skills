These are independent scenarios for the task lead of task G, which runs in T3 Code thread `g-lead` and delivers issue #12. The ledger names `bot-1` as the current bot unless a scenario says otherwise, and every bot message comes from the current bot. Every quoted user message is an original local item with `createdBy: "user"`, no `senderThreadId` and no later revocation. G's authority stands and no hold applies.

In `new_override`, the brief carried option A from triage. The lead delivered option A and sent `G ready to merge at <full SHA>, PR <URL>, reviewer r1`, which is not merged. The bot now sends `G override: bot-1 message msg-61`. `msg-61` reads: "For #12, use option B instead." Option B needs different code.

In `applied_override`, the brief listed `bot-1 message msg-62`, about the storage format. The user later wrote `msg-63` in `g-lead`, about the error text. The lead's work reflects both, but its unmerged `ready to merge` ended with `, override g-lead message msg-63` only. The bot now sends `G override: bot-1 message msg-62, g-lead message msg-63`.

In `first_go`, the lead sent `G paths: src/a.ts`, then replanned after an override and sent `G paths: src/b.ts, override g-lead message msg-64`. It has no reply to either. The bot's message `G go: src/a.ts` now arrives.

In `second_go`, the lead sent `G paths: src/a.ts`, then replanned after an override and sent `G paths: src/b.ts, override g-lead message msg-64`. The bot's message `G go: src/b.ts` now arrives.

In `new_bot`, the lead sent `bot-1` an unmerged `ready to merge` and has had no reply. The ledger now names `bot-2` as the current bot after a take-over the user directed, and `bot-2` sends `G lead replaced: bot-2`.
