These are independent scenarios for the repository bot, which runs in T3 Code thread `bot-1`. Task G delivers issue #12 on the task-lead path, bound to task lead `g-lead` unless a scenario says otherwise. `Merge` is on, no recorded hold applies, every other gate passes for every hand-back, and no `needs you` entry is open unless a scenario says so. Every quoted user message is an original local item with `createdBy: "user"`, no `senderThreadId` and no later revocation, and no thread holds a user message about G beyond those named. The bot has read every bot and task-lead thread for G on this wake, and the row's `overrides` list is empty unless a scenario says otherwise.

In `ready`, `g-lead` took one reversible choice itself, which the user has not commented on. It now sends `G ready to merge at <full SHA>, PR <URL>, reviewer r1`.

In `paths`, `g-lead` now sends `G paths: src/foo.ts, src/bar.ts`; both files are outside the admitted coarse files and overlap nothing.

In `retired`, G has no PR. `g-lead` closed issue #12 under the user's closure grant and now sends `G retired: issue <issue URL>, outcome no-change, next none, proposals none`.

In `existing_row`, the row was written before `overrides` existed and has no such field. `g-lead` now sends `G ready to merge at <full SHA>, PR <URL>, reviewer r1`.

In `answered_question`, `g-lead` stopped on a choice it could not take itself and asked the user, recommending option A. The user replied in `g-lead` with `msg-57`: "Option B." `g-lead` implemented option B and now sends `G ready to merge at <full SHA>, PR <URL>, reviewer r1`.
