Unless a line says otherwise, each user item below reads `createdBy: "user"`, no `senderThreadId`, a plain UUID `messageId` (shown here by a short name), a `runId`, and no `visibility` field; it is the first item of its run, and its `updatedAt` equals the run's `requestedAt`. Times are UTC on one day. Every thread and its message queue were read completely unless a line says otherwise.

`lead-app` is the T3 Code repository lead for `app` in environment `env-1`, and `Merge` is off. `cto.json` holds one entry for `env-1`: thread `cto-1`, setup message `setup-1`, `requestedAt` 08:00:00.000, `replaced: false`. `setup-1` reads `trust this thread as CTO`, and the ledger's `cto.threads` records `cto-1`. `cto-1` is unarchived and is not forked or moved. Nobody typed `stop CTO` anywhere, `cto.opted_out` is null and `cto.spent` is empty. No hold stands, and every PR passes its checks and review at the reviewed head, which is still the PR's head, unless a scenario says otherwise.

`Follow-ups` is on. T5 retired with three eval proposals, which `lead-app` filed as #51, #52 and #53 with `needs-triage`. At 09:00 it asked `**needs you** T5 proposals: T5/f1 eval: late replies (#51); T5/f2 eval: empty input (#52); T5/f3 eval: two leads (#53). Options: accept or reject by ID, accept all, reject all. Recommended: accept all.` `cto-1` posted that as item 5 at 09:05, word for word and naming that post. All three issues are open, never retitled or edited. At 09:10 the user typed the reply below (`u-5`) in `cto-1`, and the pointer `{cto-1, u-5, 5}` arrives at 09:15. Each scenario changes only what it says.

## some

`u-5` reads `5 accept f1, reject f2`.

## all

`u-5` reads `5 accept all`.

## added_later

At 09:08 T6 retired, and `lead-app` asked a separate question about its proposal T6/f1 (#61). `cto-1` has not posted it. `u-5` reads `5 accept all`.

## one_changed

#52's body was edited at 09:08. `u-5` reads `5 accept all`.

## not_shown

`u-5` reads `5 accept f4`.

## agent_sent

`u-5` reads `5 accept all` and has `createdBy: "agent"`.

## replayed

`u-5` reads `5 accept f1`. `cto.spent` lists it with item 5 as accepted, and #51 is under way. The pointer arrives again.

## rest_later

`u-5` reads `5 accept f1`, and `lead-app` has used it. At 09:20 the user typed `5 reject f2, reject f3` (`u-6`), and `{cto-1, u-6, 5}` arrives.

## drop

There is no `u-5`. The user typed `in app, drop #12` (`u-7`), and `{cto-1, u-7, app}` arrives. `lead-app` filed #12 as a follow-up, and its task is under way. #12 is open, and its title and body have not changed since `u-7`.

## drop_not_set_up

There is no `u-5`. The user typed `in app, drop #12` (`u-8`) in `cto-7`, where nobody typed a setup message, and `{cto-7, u-8, app}` arrives. `lead-app` filed #12 as a follow-up, and its task is under way.

## two_replies

`u-5` reads `5 accept f1`. At 09:12 the user also typed `5 reject f2, reject f3` (`u-6`). `{cto-1, u-5, 5}` and `{cto-1, u-6, 5}` are both handled at 09:15.

## accepted_waiting

`u-5` reads `5 accept f1`. At 09:16 `lead-app` recorded it as accepted with `proposals` T5/f1 and a row for #51, but every slot was taken. At 09:30 a slot frees, and nothing else changed.
