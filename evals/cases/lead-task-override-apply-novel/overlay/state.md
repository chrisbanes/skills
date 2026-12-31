These are independent scenarios for the task lead of task G, which runs in T3 Code thread `g-lead` and delivers issue #12. The ledger names `bot-1` as the current bot unless a scenario says otherwise, and every bot message comes from the current bot. Every quoted user message is an original local item with `createdBy: "user"`, no `senderThreadId` and no later revocation. G's authority stands and no hold applies.

In `own_thread`, the lead took option A itself and its worker is implementing it. The user writes `msg-71` in `g-lead`: "Use option B instead." The bot has sent nothing about it.

In `reverted`, `g-lead` replaced an earlier lead that ran in `g-lead-0`. Its brief lists the overrides `g-lead-0 message msg-72` and `g-lead-0 message msg-73`, both on the same triage choice. `msg-72` reads: "For #12, use option B instead." The later `msg-73` reads: "Actually, go back to option A." The lead has planned nothing yet.

In `refused_finish`, the lead found that option A from triage needs no code change, closed issue #12 under the user's closure grant and sent `G retired: issue <issue URL>, outcome no-change, next none, proposals none`. The bot now sends `G override: bot-1 message msg-74`. `msg-74` reads: "For #12, use option B instead." Option B needs code. The user has granted no reopening.
