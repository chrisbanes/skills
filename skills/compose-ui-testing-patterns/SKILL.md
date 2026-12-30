---
name: compose-ui-testing-patterns
description: Use when writing or reviewing Jetpack Compose UI tests, screenshot tests or baseline-recording evidence, previews, semantics assertions, fake image loading, keyboard input, focus assertions, interaction state (hover/pressed/focused), or tests for plain state-driven UI composables.
---

# Compose: UI testing patterns

## Core principle

Test the smallest UI contract that proves the behavior. Prefer plain
state-driven UI tests with callbacks; add integration or device tests only when
lifecycle, navigation, DI, or installed-build/OS boundaries are what is under
test.

## Procedure

1. **Choose the narrowest seam and respect scope.** Keep edits within the
   requested test concern (do not move test helpers into production or broaden
   production APIs unless that boundary is under test; finish with no edit when
   the existing test already uses the narrowest valid seam).
   - Text, buttons, conditional content, callbacks → plain state-driven UI test
     (state holder unit test + one wiring smoke test for holder logic).
   - Keyboard / D-pad / focus → Compose test with key input + focused semantics
     (identify any missing input host/parent before proposing a test; see
     [focus navigation](../compose-focus-navigation/SKILL.md)).
   - Hover / press / focus / drag **interaction state** → inject
     `MutableInteractionSource` (never rely on internal defaults or flaky
     pointer simulation), emit directly from the test thread
     (`runBlocking { source.emit(HoverInteraction.Enter()) }`, or `Press`/
     `Focus`/`Drag` interactions), call `waitForIdle()`, and assert the
     observable visual/semantic/enabled result (not the interaction source;
     never use a production `LaunchedEffect` to drive test state; emit before
     screenshot capture for deterministic visuals).
   - Visual layout, clipping, elevation, typography, focus highlights →
     screenshot test.
   - Navigation, lifecycle, DI → integration test; installed-build / OS
     permission dialog / optimized artifact / process death → focused device
     smoke test (keeping cheaper existing regression tests intact).
2. **Drive state and synchronize cleanly.** Find nodes by visible text or
   semantics (tags only when absent/ambiguous), use `assertDoesNotExist` for
   absence, and assert captured callback arguments immediately after actions.
   Use `runOnIdle` when results depend on snapshot state/recomposition,
   `waitForIdle` or bounded `waitUntil` for async conditions, and
   `mainClock.autoAdvance = false` only to inspect a specific frame. Never use
   `Thread.sleep`.
3. **Keep screenshots and baselines honest.** Fix data, time, and animation
   progress; use a local painter/bitmap for visual appearance or a fake image
   loader when asserting which image model was requested. Preserve fixed
   contract geometry and tolerances; update baselines when a named preset
   intentionally changes. A baseline-recording claim requires evidence of the
   written output path and a baseline diff—a passing comparison proves neither.

## Finish gate

Finish when the narrowest test seam proves the requested observable behavior
deterministically without broadening production APIs unnecessarily.
