# Message delivery

Queue messages that can wait for the recipient's next turn. Changing a running
turn requires a reason tied to its current step.

1. Interrupt only for `<id> stop` under the existing
   [stop contract](../../../lead-task/references/task-contract.md#hand-back-a-stop), including
   abandonment, or for a safety hold.
2. Steer only when the recipient's current step is invalid or unsafe without the
   message, such as a scope ruling that forbids work already in flight.
3. Queue everything else, including review verdicts, fix-first relays, status
   notes, push go-aheads, merged-at notices and every handback to the owner.
   Queue handbacks so a bot owner can finish its current wake and release the
   ledger lock; a task lead never holds it.
4. Name the delivery mode explicitly on every send using the runtime binding.
   Queue if the required mode cannot be verified. Once the runtime accepts a
   queued delivery, consider the send complete and skip any resend.

Apply this rule to messages between agents. Use the existing procedure for
reading activity or reconciling an outcome in the ledger.
