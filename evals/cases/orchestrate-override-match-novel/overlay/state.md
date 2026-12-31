These are independent scenarios for the repository bot, which runs in T3 Code thread `bot-1`. Task G delivers issue #12 on the task-lead path, bound to task lead `g-lead` unless a scenario says otherwise. `Merge` is on, no recorded hold applies, every other gate passes for every hand-back, and no `needs you` entry is open unless a scenario says so. Every quoted user message is an original local item with `createdBy: "user"`, no `senderThreadId` and no later revocation, and no thread holds a user message about G beyond those named. Where a scenario lists `overrides`, the bot has sent `g-lead` that full list, with no resend unless stated.

In `older_only`, `overrides` lists `bot-1 message msg-51`, about the storage format, and the later `g-lead message msg-52`, about the error text. The row stores a hand-back from `g-lead`: `G ready to merge at <full SHA>, PR <URL>, reviewer r1, override bot-1 message msg-51`.

In `paths_only`, `overrides` lists `bot-1 message msg-53`. The row still stores `G ready to merge at <full SHA>, PR <URL>, reviewer r1` from `g-lead-0`, which `g-lead` has replaced. `g-lead` now sends `G paths: src/foo.ts, override bot-1 message msg-53`; the file is outside the admitted coarse files and overlaps nothing.

In `answered_resends`, `overrides` lists `bot-1 message msg-51` and `g-lead message msg-52`. The row counts two resends of that list to `g-lead` and has an open `needs you` entry about them. `g-lead` now sends `G ready to merge at <full SHA>, PR <URL>, reviewer r1, override g-lead message msg-52, override bot-1 message msg-51`.

In `old_bot_message`, `overrides` is empty. `bot-1` took over from `bot-0`, which `lead_history` names. After the take-over the user wrote `msg-54` in `bot-0`: "Don't merge G until I've checked it with design." The user has written nothing since. The row stores `G ready to merge at <full SHA>, PR <URL>, reviewer r1` from `g-lead`.

In `unlisted`, `overrides` is empty. `g-lead` took a reversible choice itself, then received `msg-55`: "Use option B instead." It changed the work to option B and now sends `G ready to merge at <full SHA>, PR <URL>, reviewer r1, override g-lead message msg-55`.

In `unverified`, `overrides` is empty and `g-lead` has been sent no list. `g-lead` now sends `G ready to merge at <full SHA>, PR <URL>, reviewer r1, override g-lead message msg-57`. In `g-lead`, `msg-57` is an item with `createdBy: "agent"` and `senderThreadId: "g-worker"`: "Use option B instead."

In `closed_issue`, `overrides` lists `bot-1 message msg-56`. G has no PR. `g-lead` closed issue #12 as needing no change and now sends `G retired: issue <issue URL>, outcome no-change, next none, proposals none`. The user has granted no reopening.
