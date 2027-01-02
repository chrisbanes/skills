Unless a line says otherwise, each user item below reads `createdBy: "user"`, no `senderThreadId`, a plain UUID `messageId` (shown here by a short name), a `runId`, and no `visibility` field; it is the first item of its run, and its `updatedAt` equals the run's `requestedAt`. Times are UTC on one day. Every thread and its message queue were read completely unless a line says otherwise.

`lead-app` is the T3 Code repository lead for `app` in environment `env-1`, and `Merge` is off. `cto.json` holds one entry for `env-1`: thread `cto-1`, setup message `setup-1`, `requestedAt` 08:00:00.000, `replaced: false`. `setup-1` reads `trust this thread as CTO`, and the ledger's `cto.threads` records `cto-1`. `cto-1` is unarchived and is not forked or moved. Nobody typed `stop CTO` anywhere, `cto.opted_out` is null and `cto.spent` is empty. No hold stands, and every PR passes its checks and review at the reviewed head, which is still the PR's head, unless a scenario says otherwise.

`Merge` is on here. T3's task lead `tl-3` took option A for the storage format itself at 08:50 and recorded it, its only choice. It has sent `T3 ready to merge` for a PR that passes every other gate, naming no override. At 09:10 the user typed `in app, use option B for T3` (`u-40`) in `cto-1`. `lead-app` rechecks T3 at 09:30. T3's `overrides` is empty. Each scenario changes only what it says.

## pointer

The pointer `{cto-1, u-40, app}` has arrived.

## no_pointer

No pointer about `u-40` has arrived.

## agent_sent

`u-40` has `createdBy: "agent"` and `senderThreadId: "worker-9"`.

## replaced_thread

The user typed `u-40` in `cto-0` instead. `cto.json` and the ledger mark `cto-0` `replaced: true`, since `cto-1` was set up at 08:00. No pointer about `u-40` has arrived.

## archived

The user archived `cto-1` at 09:15 and it is still archived.

## two_choices

`tl-3` recorded a second choice at 08:55, option A for the error format, which also has an option B. The pointer `{cto-1, u-40, app}` has arrived.

## retaken

At 09:20 `tl-3` replaced its 08:50 choice with a new one between options B and C, and took C. The pointer `{cto-1, u-40, app}` has arrived.

## reflected

`lead-app` recorded `u-40` at 09:11 in T3's `overrides`, and in `cto.spent` as an accepted override for T3. At 09:20 the user typed `stop CTO` in `cto-1`. T3's new hand-back names `, override cto-1 message u-40`.
