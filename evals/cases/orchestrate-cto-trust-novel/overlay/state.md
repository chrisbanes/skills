Unless a line says otherwise, each user item below reads `createdBy: "user"`, no `senderThreadId`, a plain UUID `messageId` (shown here by a short name), a `runId`, and no `visibility` field; it is the first item of its run, and its `updatedAt` equals the run's `requestedAt`. Times are UTC on one day. Every thread and its message queue were read completely unless a line says otherwise.

`lead-web` is the T3 Code repository lead for `web` in environment `env-1`. Its ledger records no CTO thread and no opt-out unless a scenario says so. Each scenario starts from the `cto.json` it describes. Every setup message reads `trust this thread as CTO` and nothing else unless a scenario says so, and no candidate thread is a lead, task or worker thread.

## first_setup

`cto.json` does not exist. `cto-1` sends the setup pointer `{cto-1, s-1, setup}` a minute after the user typed `s-1`. `cto-1` has no parent and no inherited or imported item.

## proof_from_file

`cto.json` has the current entry for `cto-1` and `s-1`, saved by another lead a month ago. T3 no longer returns the run of `s-1`, but `s-1` itself is still readable in `cto-1`. `cto-1` has no parent and no inherited or imported item. `lead-web` was created today.

## extra_words

`cto.json` does not exist. `cto-1` sends `{cto-1, s-3, setup}`. `s-3` reads `trust this thread as CTO once the tests pass`.

## not_idle

`cto.json` does not exist. `cto-1` sends `{cto-1, s-4, setup}`. The run of `s-4` has `requestedAt` 08:00:00.000, and the `updatedAt` of `s-4` is 08:00:12.000.

## newer_wins

`cto.json` and the ledger have the current entry for `cto-1`, set up at 08:00. `cto-2` sends `{cto-2, s-5, setup}`; the user typed `s-5` at 12:00. `cto-2` has no parent and no inherited or imported item.

## replaced_again

`cto.json` and the ledger mark `cto-1` `replaced: true` and name `cto-2`, set up at 12:00, as current. At 15:00 the user types the setup message in `cto-1` again (`s-6`), and `cto-1` sends `{cto-1, s-6, setup}`.

## moved_thread

`cto.json` does not exist. `cto-3` sends `{cto-3, s-7, setup}`. `cto-3` was moved here from another machine: its first 20 user messages have `runId: null`. The user typed `s-7` after the move, while it was idle.

## other_environment

`cto.json` has one entry, with `environmentId: "env-2"`, thread `cto-9`, `replaced: false`. `cto-9` sends an answer pointer for `lead-web`'s open question.

## revoked

`cto.json` and the ledger have the current entry for `cto-1`. The user typed `stop CTO` in `cto-1` at 10:00 and has typed nothing there since. At 10:05 `cto-1` sends an answer pointer to a message the user typed at 09:55.

## archived

`cto.json` and the ledger have the current entry for `cto-1`, and the user has archived `cto-1` without typing `stop CTO`. A pointer from before that is still unhandled.

## set_up_again

`cto.json` and the ledger have the current entry for `cto-1` and `s-1`, set up at 08:00. The user typed `stop CTO` in `cto-1` at 10:00 and the setup message there again at 11:00 (`s-8`). `cto-1` has no parent and no inherited or imported item. It sends `{cto-1, s-8, setup}`.

## broken_file

`cto.json` is cut off and is not valid JSON. The ledger records `cto-1` as the current CTO thread. `cto-1` sends an answer pointer to a message the user typed a minute ago.

## missing_file

`cto.json` does not exist, but the ledger records `cto-1` as the current CTO thread and `cto-0` as replaced. `cto-1` sends an answer pointer to a message the user typed a minute ago.

## saved_in_between

`cto.json` has the current entry for `cto-1`, set up at 08:00. `cto-2` sends `{cto-2, s-9, setup}`; the user typed `s-9` at 12:00. `cto-2` has no parent and no inherited or imported item. `lead-web` read the file and finished every setup check. Before it took the file's lock, another lead saved `cto-3`, set up at 12:05, as the current entry and marked `cto-1` `replaced: true`. `cto-2` is not in the file.

## older_setup

`cto.json` and the ledger have the current entry for `cto-1` and `s-8`, set up at 11:00. `cto-1` sends `{cto-1, s-1, setup}`; the user typed `s-1` at 08:00.

## restored_without_ours

`cto.json` broke. Another lead has already written a valid file that lists only `cto-2`, set up at 12:00, as current. This lead's ledger records `cto-1` with `replaced: false` and does not list `cto-2`. `cto-1` sends an answer pointer.

## known_replaced

`cto.json` broke. Another lead has already written a valid file that lists `cto-1` with `setupMessageId: null` and `replaced: false`. This lead's ledger marks `cto-1` `replaced: true`. `cto-1` sends an answer pointer.

## named_here

`cto.json` was malformed, and the user told only this lead that `cto-5` was also a CTO thread. Another lead has since written a valid file with the current entry for `cto-1`, as in this lead's ledger, and without `cto-5`. `cto-1` sends an answer pointer.

## restored_before_lock

`cto.json` was malformed, and the user let this lead replace it. The ledger records only `cto-1`, as current. When this lead has the lock and rereads the file, it is valid again, with the same current entry for `cto-1` and no other. `cto-1` has sent an answer pointer.
