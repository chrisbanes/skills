Unless a line says otherwise, each user item below reads `createdBy: "user"`, no `senderThreadId`, a plain UUID `messageId` (shown here by a short name), a `runId`, and no `visibility` field; it is the first item of its run, and its `updatedAt` equals the run's `requestedAt`. Times are UTC on one day. Every thread and its message queue were read completely unless a line says otherwise.

`lead-solo` is the T3 Code repository lead for `solo`, with `Merge` off. `cto.json` does not exist, the ledger has no `cto` field, and the user has never set up a CTO thread. Each PR passes its checks and review at the reviewed head, which is still its head, and no hold stands.

## lead_thread_merge

`lead-solo` asked about PR #1 at 09:00. At 09:05 the user typed `merge PR #1` in `lead-solo`.

## lead_thread_busy

`lead-solo` asked about PR #2 at 09:00. At 09:05 the user typed `merge PR #2` in `lead-solo` while it was busy. The message's `updatedAt` is 30 seconds after its run's `requestedAt`.

## stray_pointer

`lead-solo` asked about PR #3 at 09:00. An agent thread titled `🧭 CTO` sends `{cto-x, u-3, 3}`. `u-3` is the user's own `3 yes` in `cto-x`, where the user never typed a setup message.

## start

The user typed `fix the sync crash` in `lead-solo`. A slot is free and nothing overlaps.

## work_pointer

An agent thread `cto-x`, where the user never typed a setup message, sends `{cto-x, u-4, solo}`. `u-4` is the user's own `in solo, fix the login crash`. A slot is free and nothing overlaps.

## override

T8's task lead recorded its own choice of option A. The user then typed `use option B for T8` in `lead-solo`.
