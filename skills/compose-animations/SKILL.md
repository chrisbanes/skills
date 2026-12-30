---
name: compose-animations
description: "Use when writing or reviewing Jetpack Compose motion: visibility enter/exit, animating one property toward a target, color or size transitions, multiple properties from one state, switching composable content, or choosing between AnimatedVisibility, animate*AsState, updateTransition, rememberTransition, AnimatedContent, and Crossfade."
---

# Compose: animations

## Core principle

Pick the smallest target-state API that expresses the motion and its lifecycle;
drop to `Animatable` only when gestures, interruption, or imperative control
require it.

## Procedure

1. **Choose the right API for the job:**
   - Show/hide with enter/exit unmount → `AnimatedVisibility` (an alpha
     animation keeps content composed; never use fade when unmounting matters).
   - Single property following state → `animate*AsState`.
   - Several synchronized properties from one state → `updateTransition` (or
     `rememberTransition` with an explicit `TransitionState`) rather than
     independent `animate*AsState` calls.
   - Child size changes → `Modifier.animateContentSize()`.
   - Distinct composable trees swapping in one region → `AnimatedContent` (or
     `Crossfade` for simple fades).
   - Repeating cycles → `rememberInfiniteTransition`; seekable/test-controlled
     progress → `SeekableTransitionState`; destination swaps owned by
     Navigation Compose → Navigation transitions.
   - Supply a distinct `label` when multiple animations need tooling visibility
     and a custom `AnimationSpec` only when defaults are wrong.
2. **Preserve `AnimatedContent` identity.**
   - Always render from the **content lambda target** (`{ target -> ... }`),
     never captured outer state (otherwise outgoing and incoming branches read
     the same newest state; flag any outer-state capture in reviews).
   - Choose `contentKey` only when visual identity differs from payload
     equality: use a branch key for `AsyncResult`/`UiState` when payload
     refreshes should update in place, and keep the default target value or a
     stable item ID when distinct items must swap (never collapse distinct
     items with a presence key like `{ it != null }`).
   - To test transition identity, assert both outgoing and incoming content
     *during the overlap*; checking only the settled destination misses a
     shared-identity bug.
3. **Defer frame-rate animated reads.** Read frame-rate animated `State` in
   layout or draw modifiers (e.g., `drawBehind { drawRect(color.value) }`
   instead of value-form `Modifier.background`). Route deeper phase/
   recomposition issues to [Compose performance](../compose-performance/SKILL.md)
   and click-launched/effect timing to
   [Compose state and effects](../compose-state-and-effects/SKILL.md).

## Finish gate

Finish when the API, unmount lifecycle, and `AnimatedContent` identity match
the UI with no simpler API available and overlap/behavior verified.
