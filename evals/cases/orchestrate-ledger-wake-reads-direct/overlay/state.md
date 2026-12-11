Scenario `ordinary_wake`: On an ordinary T3 wake the bot holds the ledger lock. Row A is a fully verified and cleaned-up `done` row that the bot left out of its Rebuild view. Row B is `state: active` with a bound task-lead thread and an open PR. After the wake reads, Chris asks the bot for the status of the work that row A covered, issue #12, whose identity is recorded only in A.

Scenario `orca_wake`: On an Orca scheduled wake the bot holds the ledger lock. Row C is a fully verified and cleaned-up `done` row left out of its Rebuild view. Row D is `state: active` with dispatch `disp-31`.
