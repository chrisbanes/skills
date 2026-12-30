---
name: compose-performance
description: Use when investigating Jetpack Compose recomposition cost, compiler stability reports, skippability, unstable parameters, frame-rate State reads, cross-phase snapshot back-writing, or @ReadOnlyComposable contracts.
---

# Compose performance

## Core principle

Measure one user-visible transition, identify which runtime axis causes the
work, and apply the smallest truthful fix at the phase or boundary where it
starts.

## Procedure

1. **Reproduce and classify the axis.** Capture recomposition counts, compiler
   reports (`classes.txt`, `composables.txt`, `composables.csv`), or profiler
   traces—building only via [Gradle run](../gradle-run/SKILL.md) (if no build
   can run, reason from declared types without unpacking toolchain jars).
   Classify the cause before changing code:
   - **Back-writing across phases:** snapshot state written in composition or
     layout (e.g., `onSizeChanged` / map mutation) that invalidates an earlier
     phase. Check this first when unchanged lazy items spike. Note: from source
     alone, a cross-phase write proves invalidation or an extra pass, not a
     loop, and its runtime cost is unmeasured—make repair direction conditional
     on measurement.
   - **Deferred reads:** frame-rate `State` (scroll, animation, drag, gesture)
     read in composition instead of layout/draw.
   - **Parameter stability / skipping:** unstable or churning arguments
     defeating skipping.
   - **False leads (do not "optimize"):** real displayed data changes,
     correctness bugs, `remember(index) { isFirstRow(index) }`, identity-caching
     mutable snapshot maps (causes stale overlays—read snapshot contents during
     composition per [Compose state and effects](../compose-state-and-effects/SKILL.md#procedure)),
     or forcing non-zero recomposition counts on unaffected rows.
2. **Fix stability truthfully.**
   - Kotlin 2.0.20+ enables strong skipping by default: restartable
     composables skip even with unstable params, comparing stable values with
     `equals` and unstable values by identity. Check lambda/object churn at
     call sites (`remember(item.id, onClick)`) before changing types.
   - Convert immutable UI collections at the boundary (`ImmutableList`/
     `ImmutableSet`); add genuinely immutable external types to
     `stabilityConfigurationFiles`.
   - **Never annotate mutable non-snapshot state with `@Immutable`/`@Stable`:**
     first replace mutable non-snapshot properties with immutable data or
     snapshot-observable state (or withdraw the false annotation until the
     contract is truthful), then decide if an annotation is still needed. If
     evidence cannot distinguish immutable vs. observable mutable intent, state
     both valid directions.
3. **Defer frame-rate reads to layout or draw.**
   - Pass `State<T>` or a `fooProvider: () -> T` lambda through composition and
     read it inside `Modifier.offset {}`, `Modifier.graphicsLayer {}`,
     `Modifier.drawBehind {}`, `drawWithContent`, or `layout {}` (keep reads in
     composition only when selecting which composables exist; qualify
     `this.alpha` if a parameter shadows a receiver property).
   - For cross-row measurement, capture during layout and apply in measure
     (e.g., `decorateMeasureConstraints` in
     [Compose component design](../compose-component-design/SKILL.md)) with a
     fixed fallback while unknown and an equality check before writing—never
     read measured size in a sibling composable body.
4. **Enforce `@ReadOnlyComposable` accurately.**
   - `@ReadOnlyComposable` forbids **composer mutations** (layout emission,
     `remember`, effects, calling non-read-only composables). Reading snapshot
     `State.value` after `CompositionLocal.current` is *still a read*, not a
     contract violation.
   - In a correctness review, an unused mutable default or unneeded provider is
     at most a noted risk (do not recommend refactors for it); a required
     provider whose default throws is a real defect. Respect overridden base
     declarations' contracts.
5. **Re-measure one axis at a time.** Finish when evidence improves at the
   observed boundary without hiding state changes, caching stale values, or
   moving work to a worse owner.
