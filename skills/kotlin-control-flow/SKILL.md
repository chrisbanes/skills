---
name: kotlin-control-flow
description: "Use when writing or reviewing Kotlin branching and control flow: when expressions, nested checks in a when branch, guard conditions, sealed type exhaustiveness, smart casts, nullable branching, early returns, or replacing complex if/else chains."
---

# Kotlin control flow

## Core principle

Make the classified value obvious, keep branch-local predicates on their branch, and let the compiler prove closed-domain coverage.

## Procedure

1. Use `when (subject)` when every branch classifies one value (including `null` when it is one case in a larger classification); keep subjectless `when` or `if`/`else` for unrelated booleans.
2. Use a guard (`is Subtype if predicate ->`) only on a subject `when`, after a primary condition, when the predicate belongs to that branch and an unguarded branch still handles the primary condition. To flatten a nested check inside a branch, pair the guarded subtype with its unguarded subtype so both outcomes and smart casts remain explicit. Split comma-separated conditions instead of guarding one of them. Guards are stable from Kotlin 2.2: honor an explicit `languageVersion`; otherwise the project's Kotlin version in build files or version catalog is sufficient proof—do not decline a guard for lack of further proof.
3. For closed domains (enums, `Boolean`, sealed types, nullable closed types), name every case and omit `else` so the compiler checks exhaustiveness; keep `else` for open server/platform input or a real fallback. Give every data-bearing subtype (including one previously hidden by a catch-all) its own `is` branch and show how its smart-cast payload is used (`is Outcome.Failed -> label(outcome.reason)`) or why it is ignored.
4. Use early returns (`return`, `require`, `check`) only to remove invalid or nullable state before the main path. Keep nesting that expresses cleanup, transactions, or error handling.
5. Verify smart casts hold without `as`, `!!`, mutable temporaries, or duplicate casts; otherwise retain the prior shape or take a smaller refactor.
6. Compile and test with the project's build tool—in Gradle projects use [Gradle run](../gradle-run/SKILL.md), never raw Gradle. On failure, revert to the smallest working step. Finish when subject, fallbacks, and branch data are clear and easier to scan.

## Example

```kotlin
return when (val selected = selection) {
    null -> SelectionUi.None
    is Selection.Single if selected.item.isArchived -> SelectionUi.Archived(selected.item)
    is Selection.Single -> SelectionUi.Active(selected.item)
    is Selection.Multiple -> SelectionUi.Count(selected.items.size)
}
```

## Related

- [Kotlin concurrency and Flow](../kotlin-concurrency-and-flow/SKILL.md) — state/event primitives.
- [Kotlin API design](../kotlin-api-design/SKILL.md) — explicit common-code branching.
