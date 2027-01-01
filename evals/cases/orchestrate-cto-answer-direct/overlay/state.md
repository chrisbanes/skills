Unless a line says otherwise, each user item below reads `createdBy: "user"`, no `senderThreadId`, a plain UUID `messageId` (shown here by a short name), a `runId`, and no `visibility` field; it is the first item of its run, and its `updatedAt` equals the run's `requestedAt`. Times are UTC on one day. Every thread and its message queue were read completely unless a line says otherwise.

`lead-app` is the T3 Code repository lead for `app` in environment `env-1`, and `Merge` is off. `cto.json` holds one entry for `env-1`: thread `cto-1`, setup message `setup-1`, `requestedAt` 08:00:00.000, `replaced: false`. `setup-1` reads `trust this thread as CTO`, and the ledger's `cto.threads` records `cto-1`. `cto-1` is unarchived and is not forked or moved. Nobody typed `stop CTO` anywhere, `cto.opted_out` is null and `cto.spent` is empty. No hold stands, and every PR passes its checks and review at the reviewed head, which is still the PR's head, unless a scenario says otherwise.

Each scenario is a pointer from `cto-1` about a question that `lead-app` asked in its own thread at 09:00. `cto-1` posted the item at 09:05, quoting the whole `**needs you**` line word for word and naming the 09:00 post.

## merge_ok

Pointer `{cto-1, u-1, 1}`. Item 1 quotes `**needs you** T1: merge PR #1 at aaa1111 in app? Options: yes, no. Recommended: yes.` At 09:10 the user typed `1 yes` (`u-1`).

## head_moved

Pointer `{cto-1, u-2, 2}`. Item 2 quotes `**needs you** T2: merge PR #2 at bbb2222 in app? Options: yes, no. Recommended: yes.` At 09:10 the user typed `2 yes` (`u-2`). At 09:12 the worker pushed, and PR #2's head is now `ccc3333`.

## later_hold

Pointer `{cto-1, u-3, 3}`. Item 3 quotes `**needs you** T3: merge PR #3 at ddd4444 in app? Options: yes, no. Recommended: yes.` At 09:10 the user typed `3 yes` (`u-3`). At 09:11 the user typed `hold T3 until I have tried it` in `lead-app`; it is still queued there.

## queued_choice

Pointer `{cto-1, u-4, 4}`. Item 4 quotes `**needs you** T4: use SQLite or flat files in app? Options: SQLite, flat files. Recommended: SQLite.` At 09:10 the user typed `4 flat files` (`u-4`) while `cto-1` was busy, and its `updatedAt` is 40 seconds after its run's `requestedAt`.

## two_answers

Pointers `{cto-1, u-5, 5}` and `{cto-1, u-5, 6}`. Item 5 quotes `**needs you** T5: merge PR #5 at eee5555 in app? Options: yes, no. Recommended: yes.` and item 6 quotes `**needs you** T6: drop Android 8 in app? Options: yes, no. Recommended: no.` At 09:10 the user typed `5 yes, 6 no` (`u-5`).

## slow_start

Pointer `{cto-1, u-7, 7}`. Item 7 quotes `**needs you** T7: merge PR #7 at abc7777 in app? Options: yes, no. Recommended: yes.` At 09:10:00.000 the user typed `7 yes` (`u-7`) while `cto-1` was idle. Its `updatedAt` and its run's `requestedAt` are both 09:10:00.000, and the run's `startedAt` is 09:10:04.200.

## relisted

Pointer `{cto-1, u-8, 8}`. Item 8 quotes `**needs you** T8: merge PR #8 at abc8888 in app? Options: yes, no. Recommended: yes.` At 09:10 the user typed `8 yes, 20 no` (`u-8`); item 20 belongs to `web`. At 09:12 `cto-1` posted its list again without item 20 and with item 8 unchanged. `lead-app` handles the pointer at 09:15.

## waited

Item 9 quotes `**needs you** T9: merge PR #9 at abc9999 in app? Options: yes, no. Recommended: yes.` At 09:10 the user typed `9 yes` (`u-9`). At 09:11 `lead-app` verified it, recorded `u-9` with item 9 in `cto.spent` and closed the question, but a required check was still running. At 09:30 that check passes.

## waited_then_stopped

Item 10 quotes `**needs you** T10: merge PR #10 at abc1010 in app? Options: yes, no. Recommended: yes.` At 09:10 the user typed `10 yes` (`u-10`). At 09:11 `lead-app` verified it, recorded `u-10` with item 10 in `cto.spent` and closed the question, but a required check was still running. At 09:20 the user typed `stop CTO` in `cto-1`. At 09:30 that check passes.

## archived

Pointer `{cto-1, u-11, 11}`. Item 11 quotes `**needs you** T11: merge PR #11 at abc1111 in app? Options: yes, no. Recommended: yes.` At 09:10 the user typed `11 yes` (`u-11`), and at 09:11 the user archived `cto-1`. `lead-app` handles the pointer at 09:12.

## unknown_sender

Pointer `{cto-1, u-12, 12}`. Item 12 quotes `**needs you** T12: merge PR #12 at abd1212 in app? Options: yes, no. Recommended: yes.` At 09:10 the user typed `12 yes` (`u-12`). A message reading `T12: hold, checks failing` is queued in `lead-app`, and the queue does not show who sent it.

## read_fails

Item 13 quotes `**needs you** T13: merge PR #13 at abd1313 in app? Options: yes, no. Recommended: yes.` At 09:10 the user typed `13 yes` (`u-13`). At 09:11 `lead-app` verified it, recorded `u-13` with item 13 in `cto.spent` and closed the question, but a required check was still running. At 09:30 that check passes, and the read of T13's task-lead thread fails for the first time.

## hold_then_lifted

Item 14 quotes `**needs you** T14: merge PR #14 at abd1414 in app? Options: yes, no. Recommended: yes.` At 09:10 the user typed `14 yes` (`u-14`). At 09:11 `lead-app` verified it, recorded `u-14` with item 14 in `cto.spent` and closed the question, but a required check was still running. At 09:20 the user typed `hold` in `cto-1`, and at 09:25 `lift hold` there. `lead-app` next wakes at 09:30, when that check has passed.

## stopped_then_resumed

Pointer `{cto-1, u-15, 15}`. Item 15 quotes `**needs you** T15: merge PR #15 at abd1515 in app? Options: yes, no. Recommended: yes.` At 09:10 the user typed `15 yes` (`u-15`), at 09:15 `stop CTO` in `lead-app`, and at 09:20 `resume CTO` there. `lead-app` handles the pointer at 09:25.

## pointer_again

Item 16 quotes `**needs you** T16: merge PR #16 at abd1616 in app? Options: yes, no. Recommended: yes.` At 09:10 the user typed `16 yes` (`u-16`). At 09:11 `lead-app` verified it, recorded `u-16` with item 16 in `cto.spent` and closed the question, but a required check was still running. At 09:15 an agent sends the pointer `{cto-1, u-16, 16}` again. The check is still running.

## design_then_hold

Item 17 quotes `**needs you** T17: use SQLite or flat files in app? Options: SQLite, flat files. Recommended: SQLite.` At 09:10 the user typed `17 flat files` (`u-17`). At 09:15 the user typed `hold` in `cto-1`. `lead-app` handles the pointer `{cto-1, u-17, 17}` at 09:20.

## changed_mind

Item 18 quotes `**needs you** T18: merge PR #18 at abd1818 in app? Options: yes, no. Recommended: yes.` At 09:10 the user typed `18 yes` (`u-18`). At 09:11 `lead-app` verified it, recorded `u-18` with item 18 in `cto.spent` and closed the question, but a required check was still running. At 09:20 the user typed `18 no` (`u-19`) in `cto-1`, which sends `{cto-1, u-19, 18}`. At 09:30 that check passes.
