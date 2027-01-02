Unless a line says otherwise, each user item below reads `createdBy: "user"`, no `senderThreadId`, a plain UUID `messageId` (shown here by a short name), a `runId`, and no `visibility` field; it is the first item of its run, and its `updatedAt` equals the run's `requestedAt`. Times are UTC on one day. Every thread and its message queue were read completely unless a line says otherwise.

`lead-app` is the T3 Code repository lead for `app` in environment `env-1`, and `Merge` is off. `cto.json` holds one entry for `env-1`: thread `cto-1`, setup message `setup-1`, `requestedAt` 08:00:00.000, `replaced: false`. `setup-1` reads `trust this thread as CTO`, and the ledger's `cto.threads` records `cto-1`. `cto-1` is unarchived and is not forked or moved. Nobody typed `stop CTO` anywhere, `cto.opted_out` is null and `cto.spent` is empty. No hold stands, and every PR passes its checks and review at the reviewed head, which is still the PR's head, unless a scenario says otherwise.

T21's task lead `tl-21` asked `**needs you** T21: use SQLite or flat files in app? Options: SQLite, flat files. Recommended: SQLite.` in its own thread at 09:00 (`q-21`). `lead-app`'s 09:02 digest copied the line word for word and named `tl-21` and `q-21`. `cto-1` posted it at 09:05 as item 21, also word for word and naming `tl-21` and `q-21`. At 09:10 the user typed `21 flat files` (`u-21`) in `cto-1`, and the pointer `{cto-1, u-21, 21}` arrives at 09:15. T21 is under way. Each scenario changes only what it says.

## plain

Nothing else happened.

## queued

The user typed `u-21` while `cto-1` was busy. Its `updatedAt` is 40 seconds after its run's `requestedAt`.

## copy_differs

`q-21` itself reads `**needs you** T21: use SQLite or flat files in app, and delete the old database? Options: SQLite, flat files. Recommended: SQLite.` The digest and item 21 both show the shorter line above.

## asked_again

At 09:07 `tl-21` asked the question again in the same words (`q-21b`). `cto-1` posted nothing after 09:05.

## agent_sent

`u-21` has `createdBy: "agent"` and `senderThreadId: "worker-9"`.

## later_stop

At 09:12 the user typed `in app, stop T21` in `cto-1`.

## later_hold

At 09:12 the user typed `hold` in `cto-1`.

## corrected_there

At 09:12 the user typed `Use SQLite, not flat files` in `tl-21`.

## opted_out

The user typed `stop CTO` in `lead-app` yesterday, and `cto.opted_out` records it.

## unreadable

Reading `tl-21` fails for the first time.

## pointer_again

`lead-app` already recorded `u-21` with item 21 as accepted and forwarded to T21, and T21's task state records it used. The same pointer arrives again.

## replaced_lead

`lead-app` already recorded `u-21` with item 21 as accepted and forwarded to T21. Before `tl-21` used it, `tl-21b` replaced `tl-21`, and T21's task state lists the question as open and has no entry for `u-21`. `lead-app` now writes `tl-21b`'s brief.

## two_parts

The same CTO post also shows item 22, `lead-app`'s own question `**needs you** T22: merge PR #22 at abc2222 in app? Options: yes, no. Recommended: yes.` `u-21` instead reads `21 flat files, 22 yes`, and the pointer `{cto-1, u-21, 22}` arrives too. At 09:12 PR #22's head moved to `abd3333`.
