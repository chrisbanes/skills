# Message delivery

Queue agent messages by default; only disrupt a running turn when its current
step is unsafe or invalid:

1. **Interrupt (`restart`):** only for `<id> stop`
   ([stop contract](../../../lead-task/references/task-contract.md#hand-back-a-stop))
   or a safety hold.
2. **Steer (`steer`):** only when the recipient's current step is invalid
   without the message (e.g. a scope ruling forbidding in-flight work).
3. **Queue (`queue`):** everything else (verdicts, relays, push go-aheads,
   merges, hand-backs so a bot owner finishes its wake and releases the lock).
4. Name the mode explicitly on every send (default `queue` if unverifiable;
   never `auto`). Once queued, consider the send accepted and do not repeat it.
   A re-send that a rule calls for, such as the override list after
   [refusing a hand-back](ledger-gates.md#match-overrides), is a new message.
