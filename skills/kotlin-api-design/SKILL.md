---
name: kotlin-api-design
description: Use when designing or reviewing Kotlin function ownership, member or extension functions, factories, single-field domain types, value classes, data classes, Kotlin Multiplatform expect/actual declarations, or platform service boundaries.
---

# Kotlin API design

## Core principle

Place behavior, types, and platform seams on the smallest accurate semantic
owner; extension syntax changes call shape, not ownership.

## Procedure

1. **Choose function ownership before adding helpers or extensions.**
   - Intrinsic project-owned behavior → member (preserve an existing private
     member intrinsic to its type with no other callers; not reading instance
     state is not a reason to move it to file scope).
   - Stateless operation spanning peers with no single owner → top-level
     function; construction/parsing → target companion factory or named
     top-level function (`UserId.parse(raw)`, not `String.toUserId()`). When
     changing ownership of a published public entry point, preserve or
     deprecate it unless the release is explicitly breaking.
   - Retained policy, state, I/O, clock, locale, or dependencies → injected
     collaborator/service (lack of retained state rules out a collaborator,
     not a member).
   - Extension on `String`, primitives, collections, `Flow`, or third-party/
     framework types requires **all five**: narrow cohesive `private`/`internal`
     scope, valid for every receiver value, no policy/state/I/O/dependency,
     materially clearer syntax, and no better project-owned owner. Any failure
     forbids the extension; name the right owner instead.
   - Check interface implementers on API changes: a deprecated forwarding
     extension cannot preserve source compatibility if an abstract interface
     member was renamed or removed.
2. **Keep sealed-result mappings exhaustive.** In public mappings over a sealed
   type, name every caller-visible outcome explicitly and flag catch-all `else`
   branches that hide subtypes or break smart casts (see
   [Kotlin control flow](../kotlin-control-flow/SKILL.md)).
3. **Pick the smallest single-field domain type.**
   - Use `@JvmInline value class` for a single-field domain distinction
     (`UserId`, `EmailAddress`, `Percentage`); keep a primitive/typealias when
     there is no domain meaning; use a `data class` for multiple fields, custom
     `equals`/`hashCode` (value classes delegate equality to the wrapped value),
     `copy()`/destructuring, or constructor bodies/delegates.
   - Verify contract traps before converting: `@Serializable` value classes
     encode as the wrapped scalar rather than a JSON object; Java callers see
     the underlying type; nullable/generic/`Any`/vararg hot paths box (measure
     first). Do not bit-pack multi-field data classes unless profiling proves
     allocation cost.
   - When callers must stay untouched, change only the type declaration (keep
     public constructor and property; add no private constructor/factory). For
     Compose stability, confirm a stable underlying type before replacing an
     `@Immutable` wrapper (see [Compose performance](../compose-performance/SKILL.md)).
4. **Keep Multiplatform common APIs semantic and platform details at leaves.**
   - Reject platform types/vocabulary in `commonMain` (`Context`, `Activity`,
     resource IDs, `Uri`, `Bundle`, `UIViewController`, `NSBundle`, broad
     `Platform` objects).
   - Use `expect`/`actual` for simple compile-time specialization or a leaf
     composable (passing `Modifier` through every expected UI composable); use
     a common interface + platform binding whenever common code needs fakes,
     DI, lifecycle ownership (e.g., Activity-owned `ShareSheet`, not generic
     `Context`), or runtime selection.
   - Keep business branching in common code, hide native interop lifecycle
     (`AndroidView`/`UIKitView`) inside platform actuals with remembered
     effects, and test common UI with fakes (see
     [Compose state and effects](../compose-state-and-effects/SKILL.md) and
     [Compose component design](../compose-component-design/SKILL.md)).

## Finish gate

Finish when every function, type, and platform boundary reflects its semantic
owner, affected source sets compile and pass tests, and no convenience
abstraction hides policy or platform leaks.
