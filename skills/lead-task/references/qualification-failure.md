# Live qualification and failure recovery

Apply this procedure **only** when the approved source requires live
qualification that runs asynchronously or persists state in a real external
store; ordinary offline checks keep their normal validation path.

## Core principle

Keep every live attempt bounded with known execution state, persisted effects,
and remaining allowance. A failed assertion never proves an async action
stopped or a persistent write did not occur.

## Procedure

1. **Preflight and harness checks.** Record finite pass conditions, required
   external resources/access, invocation authority, and attempt/budget
   allowances (withhold dependent dispatch if anything is missing). Before the
   first live attempt, validate only the harness capabilities actually present
   in the source (reusing valid evidence): test persisted state against an
   isolated production store across recovery (never an in-memory fake), and
   test async paths (delayed replies, mid-flight failure, shutdown/recovery,
   no duplicate redispatch) via a fake runtime when that path exists. Do not
   invent stores, conversation lifecycles, or handles that the source lacks.
   Fix harness failures under [ticket failure handling](issue-delivery.md#resolve-a-ticket-failure).
2. **Bound every live attempt.** Verify access, approved runtime/isolation,
   remaining allowance, and applicable state (conversation/archive state,
   provider execution identity/handle, recovery state) before starting. Offline
   fakes never prove live behavior. Set a finite reconciliation deadline or
   max status-read budget from provider docs/runbook within existing authority
   and record it beforehand.
3. **Observe and reconcile failures.** Track async executions using the
   provider's observation mechanism/handle within the recorded bound (for sync
   work, reconcile only explicitly unknown results). On failure, stop dependent
   dispatch and reconcile applicable persisted/async/archive state until
   terminal or bound expiry. On expiry, stop polling—never silently reset the
   bound, retry, or claim safe recovery while the outcome is unknown.
4. **Checkpoint and stop safely.** Save a durable checkpoint recording only
   applicable identities/state, the failed condition, remaining allowance,
   reconciliation bound/reads, and next action. If async work may still run
   after expiry, use only a documented bounded cancel/stop operation (never
   force-terminate) and reconcile its effects. Shut down only once terminality
   and persistence are known safe; otherwise preserve the runtime/checkpoint
   and hand back blocked.
5. **Repairs and replans.** Follow [ticket failure handling](issue-delivery.md#resolve-a-ticket-failure).
   Repairs never replenish consumed allowances; changing the qualification
   contract or live allowance requires a recorded user decision in the
   task-lead thread.

## Finish gate

Report qualification complete only when every finite pass condition has
exact-attempt evidence and all applicable persistence/async/lifecycle states
are safely accounted for; otherwise preserve the checkpoint and report the
unresolved operation, consumed allowance, and next action.
