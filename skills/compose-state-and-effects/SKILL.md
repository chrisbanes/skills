---
name: compose-state-and-effects
description: Use when writing or reviewing Jetpack Compose state ownership, remember state, state hoisting, screen state holders, LaunchedEffect, DisposableEffect, SideEffect, Flow collection, navigation, snackbar, analytics, or focus requests.
---

# Compose state and effects

## Core principle

Give every piece of UI state its lowest responsible owner, and run imperative
work in the effect whose lifecycle matches that owner. Composition renders;
state and effects drive change safely.

## Procedure

1. **Require evidence before refactoring.** Recommend an ownership change only
   when code or task evidence shows a lifecycle, testability, business, or
   coordination need. Do not split a tiny composable that already takes plain
   values and callbacks, add a holder overload for symmetry, or flag an unused
   missing provider/writer.
2. **Avoid local and snapshot state traps.**
   - Use `remember { mutableStateOf(...) }` (or `rememberSaveable` across
     recreation) for mutable local UI state; a bare `var` resets on
     recomposition and does not invalidate. (`setContent` in tests *is* a
     composable scope; a `var` inside `remember`'s producer, a callback, or a
     non-composable helper is ordinary Kotlin.)
   - Use `mutableStateListOf`/`mutableStateMapOf` for in-place mutations; with
     `mutableStateOf(List/Map)`, replace the collection instead of mutating it.
   - Derive read-only results (e.g., `parent + overlay`) by reading snapshot
     collections during composition so in-place mutations invalidate; use
     `remember(keys)` only for immutable inputs replaced by identity. Keep
     mutations in events or effects.
   - `produceState` already provides a coroutine producer—do not nest a
     `LaunchedEffect` inside it.
3. **Hoist only as far as needed and separate screen seams.**
   - Keep state at the lowest owner: local `remember`/`rememberSaveable` →
     lowest common composable for shared siblings → plain UI state holder
     remembered in composition (only for coordinated UI mechanics, not a lone
     boolean) → screen holder (`ViewModel`/component) for repositories,
     business rules, and durable state.
   - At a screen boundary, separate three seams: thin wiring holds app
     dependencies, durable data, and intents; composition or a plain UI state
     holder owns Compose runtime objects (`LazyListState`, `FocusRequester`,
     `PagerState`, drawer state) and frame-clock coroutines (never put those in
     the screen holder or `viewModelScope`); and a plain, previewable content
     composable receives immutable UI state and event callbacks so sample state
     alone renders it (create runtime objects internally or give remembered
     defaults; `@Preview` is optional).
   - Persist only serializable values with `rememberSaveable`/a `Saver`, never
     runtime objects or callbacks.
4. **Match effect lifecycles and keys.**
   - Key `LaunchedEffect`/`DisposableEffect` (always paired with `onDispose`)
     by the semantic input that should restart or dispose work—never `Unit` to
     hide a changing identity, nor a broad state object when one field owns the
     lifecycle.
   - Use `rememberUpdatedState` only when a long-lived effect needs the latest
     callback *without* restarting, and read it lazily inside the effect or
     callback (never eagerly in `remember { ... }`, which snapshots the initial
     value). Never use it to avoid restarting work that should follow a key
     such as `userId`.
   - `SideEffect` runs after *every* successful recomposition—never use it for
     one-shot work. Start user-event coroutines with `rememberCoroutineScope()`,
     not boolean event flags. Give `snapshotFlow` a terminal `collect` in
     `LaunchedEffect`.
   - Prefer `collectAsStateWithLifecycle` on Android where available
     (`collectAsState()` elsewhere). Keep focus-derived side work in a keyed
     effect or `snapshotFlow`, never an `if` in composition.
5. **Route adjacent concerns.**
   - Frame-rate reads, cross-phase back-writing, and `@ReadOnlyComposable`
     contracts (reading snapshot `State.value` alone does not mutate the
     composer) → [Compose performance](../compose-performance/SKILL.md).
   - Focus ownership and keyboard/TV/D-pad navigation → [Compose focus navigation](../compose-focus-navigation/SKILL.md).
   - Testing plain UI without app dependencies → [Compose UI testing patterns](../compose-ui-testing-patterns/SKILL.md).

## Finish gate

Finish when every state value has one lowest owner, every effect has a
justified lifecycle and key, screens separate wiring and runtime objects from
previewable content, and review-only tasks make no edit when no evidence-backed
issue remains.
