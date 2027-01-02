Unless a line says otherwise, each user item below reads `createdBy: "user"`, no `senderThreadId`, a plain UUID `messageId` (shown here by a short name), a `runId`, and no `visibility` field; it is the first item of its run, and its `updatedAt` equals the run's `requestedAt`. Times are UTC on one day. Every thread and its message queue were read completely unless a line says otherwise.

`cto-1` is the T3 Code thread `🧭 CTO`, trusted by every lead and named as current in `cto.json`. Every repository was readable. Unless a scenario says otherwise, its newest post is a list with exactly these items, all asked by repository leads in their own threads: `**11** **needs you** T1: merge PR #45 at aaa1111 in app? Options: yes, no. Recommended: yes.`, `**12** **needs you** T2: use SQLite or flat files in web? Options: SQLite, flat files. Recommended: SQLite.` and `**45** **needs you** T3: drop Android 8 in app? Options: yes, no. Recommended: no.`

## numbered

The user types `11 yes, 12 the first option`.

## all

The user types `yes to all`.

## either_or

The user types `12 yes`.

## two_meanings

The user types `merge 45`.

## asking

The user types `should we do 11?`.

## single

The newest post is a list with only item 11, and no repository is held or unreadable. The user types `yes`.

## single_unreadable

The newest post is a list with only item 11, and it reports `api` as unreadable. The user types `yes`.

## busy_merge

The user types `11 yes` while the thread is writing another reply. Its run has `requestedAt` 10:00:00.000, and the message's `updatedAt` is 10:00:41.000.

## busy_choice

The user types `12 flat files` while the thread is writing another reply. Its run has `requestedAt` 10:00:00.000, and the message's `updatedAt` is 10:00:41.000.

## hold_before_setup

Nobody has typed the setup message in this thread, and `cto.json` does not exist. The user types `hold`.

## limit

The user types `ask me before merging in app`.

## task_item

The newest list also has item 46, which quotes a question that task lead `tl-9` of `app` asked in its own thread. The user types `46 option B`.

## new_work

The user types `in app, fix the sync crash`.

## override

The user types `in web, use option B for T2`.

## no_repository

The user types `fix the sync crash`.
