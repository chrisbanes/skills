---
name: compose-component-design
description: Use when designing or reviewing reusable Jetpack Compose component APIs with modifier parameters, root layout placement, caller-provided variable content, primitive content parameters, optional content, or boolean shape flags.
---

# Compose component design

## Core principle

Reusable components own their invariant layout structure while callers retain
placement (`Modifier`), variable visual content (slots), and usage policy.

## Procedure

1. **Stay within scope and inventory all concerns.** A focused slot review does
   not authorize unrelated modifier/cleanup edits. In a broad API review,
   inventory *every* rendered region (including hard-coded text or icons) and
   report a separate finding for each requested concern without stopping after
   the first valid finding.
2. **Make layout-emitting components caller-placeable.**
   - Accept `modifier: Modifier = Modifier` after required parameters (a
     private/framework primitive may require it first; omit on non-layout
     `@ReadOnlyComposable` accessors, previews, or single-use test helpers).
   - Apply the caller `modifier` **first** on the root layout, then append
     intrinsic identity modifiers (`clip`, default size); leave positioning,
     padding, and general sizing to callers.
   - When `if` branches emit different root layouts, apply `modifier` to each
     branch root—do not merge branches into an extra wrapper. Hoist a condition
     outside a layout only when the layout has no semantics, layout arguments,
     siblings, or shared container role.
   - Build fluent modifier expressions (1–2 calls inline, 3+ one per line) using
     `.then(if (cond) Modifier.x() else Modifier)` unless procedural/animation
     state makes imperative style clearer. Use measure-phase
     `decorateMeasureConstraints` (`layout { ... }`) only when measurement must
     be consumed during measure (see [Compose performance](../compose-performance/SKILL.md)).
3. **Use slots for variable visual regions, primitives for fixed contracts.**
   - Replace unconstrained primitive content parameters and Boolean shape flags
     with named `@Composable` slots (`xxxContent` or a consistent semantic
     noun). Keep primitives for fixed semantic/design-system constraints (e.g.,
     `checked`), single-use helpers, or measured hot paths.
   - **Optional slots:** explain what omission does to layout—use a nullable
     slot (`(@Composable () -> Unit)? = null`) when absence suppresses a
     container, spacing, or contract, and an empty lambda (`= {}`) when absence
     simply emits zero nodes in the same layout.
   - Add `RowScope`/`ColumnScope`/`BoxScope` receivers only when caller control
     over child layout in that region is a public contract (e.g., `TopBar`
     `actions`); ordinary trailing slots stay `@Composable () -> Unit`. Group
     repeated defaults/tokens in `XxxDefaults`. Keep simple conditional
     structure inline.
4. **Route adjacent concerns:** animation contracts →
   [Compose animations](../compose-animations/SKILL.md), state ownership →
   [Compose state and effects](../compose-state-and-effects/SKILL.md),
   semantics/screenshot testing →
   [Compose UI testing patterns](../compose-ui-testing-patterns/SKILL.md).

## Finish gate

Finish with no edit when the existing API already satisfies the requested
concern; otherwise finish when callers can place the component, supply variable
content cleanly, and understand ownership without flag matrices.
