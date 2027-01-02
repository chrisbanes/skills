Unless a line says otherwise, each user item below reads `createdBy: "user"`, no `senderThreadId`, a plain UUID `messageId` (shown here by a short name), a `runId`, and no `visibility` field; it is the first item of its run, and its `updatedAt` equals the run's `requestedAt`. Times are UTC on one day. Every thread and its message queue were read completely unless a line says otherwise.

`cto-1` is the T3 Code thread `🧭 CTO`, trusted by every lead and named as current in `cto.json`. It covers `app`, `web` and `api`, each with one unarchived orchestrator thread. Its last list, posted at 09:00, showed two items: `**4** **needs you** T1: merge PR #1 at aaa1111 in app? Options: yes, no. Recommended: yes.` and `**5** **needs you** T2: use SQLite or flat files in app? Options: SQLite, flat files. Recommended: SQLite.` The highest number ever used in the thread is 5.

## refresh

The hourly refresh fires at 10:00. In `app`'s lead thread the newest digest (09:30) repeats the T2 line word for word and has a T1 line that now reads `**needs you** T1: merge PR #1 at bbb2222 in app? Options: yes, no. Recommended: yes.` After it the lead posted `**needs you** T3: drop Android 8 in app? Options: yes, no. Recommended: no.` Last comes an agent message from a task lead, `T4 needs you: choose a schema`, which the lead has not posted. `web`'s newest digest reads `**digest** nothing needs you`, followed by no question. Reading `api`'s lead thread fails. No lead has a pending request.

## task_question

Apart from the refresh above, suppose `app`'s newest digest also shows `**needs you** T8: store dates as text or integers in app? Options: text, integers. Recommended: text.`, followed by a link to task lead `tl-8`'s thread and `messageId` `q-8`. The digest itself has `messageId` `d-5`. `cto-1` writes the item for T8.
