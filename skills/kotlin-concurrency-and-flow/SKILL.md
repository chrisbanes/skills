---
name: kotlin-concurrency-and-flow
description: Use when writing or reviewing Kotlin coroutine scope ownership, raw Thread or Executor work, init launches, non-suspending launch APIs, runBlocking, cancellation, StateFlow, SharedFlow, Channel, stateIn, SharingStarted, state updates, or one-shot events.
---

# Kotlin concurrency and Flow

## Core principle

Give asynchronous work an explicit owner and lifetime, and pick Flow/event
primitives whose replay, fan-out, buffer, and synchronous-read semantics match
the contract.

## Procedure

1. **Preserve already-correct suspend APIs.** If a `suspend` API already gives
   its caller cancellation, result, and failure ownership, make no change—do
   not wrap it in a stored scope, `launch`, callback, or `Deferred`.
2. **Enforce structured concurrency and scope ownership.**
   - Repositories, managers, use cases, and data sources should expose
     `suspend` functions rather than retaining a `CoroutineScope` (a `Deferred`
     from `scope.async` is still owned by that stored scope, and a cancelled
     stored scope silently drops future launches).
   - Never launch from a constructor or `Initializer.initialize()`; move work
     to an explicit suspending bootstrap or named launch site.
   - Treat bare `Thread.start` or `Executor.execute`/`submit` as detached work
     when no caller can observe completion, cancellation, and failure. Do not
     flag an executor solely because it backs a `CoroutineDispatcher` or
     thread-affinity adapter—verify both owners: `withContext(dispatcher)`
     keeps execution in the caller's hierarchy, and the resource owner's
     `dispatcher.close()` shuts down the backing executor.
   - Non-suspending launches belong only at a UI state-holder boundary (class
     owns UI state, scope cancels with UI such as `viewModelScope` or
     remembered Compose scope, caller is a UI event/lifecycle hook) or
     lifecycle infrastructure with explicit start/stop/error ownership.
3. **Preserve cancellation and bound blocking edges.**
   - Rethrow `CancellationException` in any broad `catch` or `runCatching`
     around suspension—trace both jobs: an independently cancelled `Deferred`
     throws `CancellationException` to an active caller where `ensureActive()`
     alone misses it.
   - Use `withTimeoutOrNull` to translate only a boundary's own timeout
     (wrapping nullable results in a non-null holder to distinguish `null`
     success from timeout) so caller cancellation still propagates.
   - Use `runTest` in tests and keep `runBlocking` strictly to true blocking
     edges (CLI `main`, required Java/framework bridges like Android
     `ContentProvider` member methods—not helpers/companions). Wrap a single
     interruptible blocking JVM call in `runInterruptible(dispatcher)`.
4. **Model state and one-shot events honestly.**
   - Pick the primitive from consumer count, absent-collector loss, replay,
     buffer, and `.value` needs (if unknown, state the options and decision
     needed before choosing):
     - `StateFlow`: current renderable state with synchronous `.value`. Model
       absence/loading/error explicitly (`User?`, sealed state)—never invent
       fake sentinel domain values like `NoUser`. Keep `update {}` lambdas pure
       and fast (capture I/O, time, random IDs outside).
     - `SharedFlow`: deliberate hot broadcast to all active consumers.
     - Bounded `Channel` + `receiveAsFlow()`: best-effort single-consumer
       handoff across collector gaps; handle failed `trySend` / suspending
       `send`. Note that receiving dequeues *before* handling finishes, so
       collector cancellation after receipt loses the event even with one
       consumer.
     - Pending state with unique ID + explicit `acknowledge(id)` (or queue if
       all items must survive): use when work must survive collector
       cancellation, acknowledging only *after* handling succeeds (pair with
       idempotent handling or persistence if needed).
   - For `stateIn`: `SharingStarted.Eagerly` keeps upstream active with zero
     subscribers until scope cancellation, *and* its coroutine can lag behind
     an upstream write so immediate `.value` reads may see stale state (as can
     `WhileSubscribed` when stopped). For an immediate read after a write,
     project the upstream snapshot directly (`val currentName get() = userState.value.name`).
5. **Validate and state boundary evidence.** Build/test Gradle projects through
   [Gradle run](../gradle-run/SKILL.md) (never raw `./gradlew`). In reviews
   (including no-change recommendations), explicitly state the owner, trigger,
   and caller/replacement-collector outcome at the boundary.

## Related

- [Kotlin control flow](../kotlin-control-flow/SKILL.md) — state and event branching.
- [Compose state and effects](../compose-state-and-effects/SKILL.md) — UI collection and effects.
