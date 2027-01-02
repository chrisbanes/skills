Unless a line says otherwise, each user item below reads `createdBy: "user"`, no `senderThreadId`, a plain UUID `messageId` (shown here by a short name), a `runId`, and no `visibility` field; it is the first item of its run, and its `updatedAt` equals the run's `requestedAt`. Times are UTC on one day. Every thread and its message queue were read completely unless a line says otherwise.

`lead-app` is the T3 Code repository lead for `app` in environment `env-1`, and `Merge` is off. `cto.json` holds one entry for `env-1`: thread `cto-1`, setup message `setup-1`, `requestedAt` 08:00:00.000, `replaced: false`. `setup-1` reads `trust this thread as CTO`, and the ledger's `cto.threads` records `cto-1`. `cto-1` is unarchived and is not forked or moved. Nobody typed `stop CTO` anywhere, `cto.opted_out` is null and `cto.spent` is empty. No hold stands, and every PR passes its checks and review at the reviewed head, which is still the PR's head, unless a scenario says otherwise.

At 09:10 the user typed `in app, fix the sync crash` (`u-30`) in `cto-1`, and the pointer `{cto-1, u-30, app}` arrives. `lead-app` handles it at 09:15, with a slot free and nothing overlapping. Each scenario changes only what it says. Where the message names an issue, GitHub shows it open, never retitled, with `lastEditedAt` 08:30.

## plain

Nothing else happened.

## issue

`u-30` reads `in app, do #45`. At 09:11 a label was added to #45, which moved its `updatedAt`.

## edited_after

`u-30` reads `in app, do #45`. #45 has `lastEditedAt` 09:12.

## retitled_after

`u-30` reads `in app, do #45`. #45 was retitled at 09:12.

## closed

`u-30` reads `in app, do #45`. #45 was closed at 09:12.

## asking

`u-30` reads `should app fix the sync crash?`.

## standing

`u-30` reads `in app, start any bug you find from now on`.

## agent_sent

`u-30` has `createdBy: "agent"` and `senderThreadId: "worker-9"`.

## pointer_again

`cto.spent` lists `u-30` with item `start` as accepted, and its task is under way. The pointer arrives again.

## no_slot

All three slots are taken.

## hold_before

At 09:05 the user typed `hold` in `cto-1`.

## hold_after

At 09:12 the user typed `hold` in `cto-1`.

## opted_out

The user typed `stop CTO` in `lead-app` yesterday, and `cto.opted_out` records it.

## waited_then_stop

`lead-app` accepted `u-30` at 09:11 and recorded its row, but every slot was taken. At 09:20 the user typed `stop CTO` in `cto-1`. At 09:30 a slot frees.

## under_way

`lead-app` accepted `u-30` and briefed its task lead at 09:12. At 09:20 the user typed `stop CTO` in `cto-1`.

## waited_for_days

`u-30` reads `in app, do #45`. `lead-app` accepted it at 09:11 with every slot taken, and its `cto.spent` entry has `requestedAt` 09:10. Three days later a slot frees. T3 no longer returns the run of `u-30`, and #45 is still unedited since 08:30 on the first day.

## resume

`u-30` reads `in app, resume T3`. The user stopped T3 yesterday. Its stop is complete, its slot is released, and it has no issue.

## resume_waited

`u-30` reads `in app, resume T3`. `lead-app` accepted it at 09:11 and put T3, which the user stopped yesterday and which has no issue, back in the queue, but every slot was taken. At 09:30 a slot frees.
