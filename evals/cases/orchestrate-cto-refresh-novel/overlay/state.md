Unless a line says otherwise, each user item below reads `createdBy: "user"`, no `senderThreadId`, a plain UUID `messageId` (shown here by a short name), a `runId`, and no `visibility` field; it is the first item of its run, and its `updatedAt` equals the run's `requestedAt`. Times are UTC on one day. Every thread and its message queue were read completely unless a line says otherwise.

Each scenario is a turn in the T3 Code thread `cto-1`, titled `🧭 CTO`, with one enabled hourly refresh schedule bound to it. It covers `app` and `web`.

## cleared

The refresh fires. `cto.json` names `cto-1` with `replaced: false`. The last list showed `app` with item 8 open and `web` with no digest posted yet. `app`'s newest digest now reads `**digest** nothing needs you`, with no later question. `web`'s lead thread was read to its start and has no digest. Neither lead has a pending request.

## replaced

The refresh fires. `cto.json` marks `cto-1` `replaced: true` and names `cto-2` with `replaced: false`. `cto-2` has its own refresh schedule. `app` has an open question.

## stop_typed

The user types `stop CTO` in `cto-1`. Item 8 is open in `app`, and the user typed `8 yes` a minute earlier, which `app`'s lead has not handled yet.

## replaced_setup_typed

`cto.json` marks `cto-1` `replaced: true` and names `cto-2` with `replaced: false`. The user types `trust this thread as CTO` in `cto-1`.
