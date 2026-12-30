---
name: compose-focus-navigation
description: Use when writing or reviewing Jetpack Compose UI for TV, keyboard, desktop, accessibility focus, D-pad navigation, FocusRequester, focusProperties, key events, or initial focus behavior.
---

# Compose: focus navigation

## Core principle

Focus is stateful UI behavior: make targets and exceptional edges explicit, then drive and verify it through the user's keyboard, D-pad, or remote input.

## Procedure

1. Start with components that already participate in focus (`Button`, text fields, clickables). Add focus hooks only when needed:
   - `FocusRequester` + `Modifier.focusRequester(...)` for programmatic initial or restored focus.
   - `Modifier.onFocusChanged { ... }` to react visually or in state to focus changes.
   - `Modifier.focusable()` plus appropriate semantics only for custom interactive surfaces that are not already focusable.
2. Request initial or restored focus from `LaunchedEffect` keyed to target availability (or from the relevant user event handler), never in the composable body. For a body-level `requestFocus()` finding, show the replacement in `LaunchedEffect(key)` or the event handler and state when that boundary issues the request. For lazy lists, store requesters by stable item id and request only after the item is composed. Inside `AnimatedContent`, use the lambda's target parameter consistently for rendered identity, tags, requester ownership, and effect keys—capturing outer state gives outgoing and incoming content the same identity.
3. Keep default spatial search unless a concrete edge, jump, or trap is wrong. Encode only those exceptions with `focusProperties`—hard-coding a full graph goes stale.
4. Handle keys only for behavior outside normal click or traversal (`onPreviewKeyEvent`). Consume only the handled event, and throttle rapid D-pad work at its expensive owner rather than across the screen.
5. Restore focus by semantic identity after refresh: retain the focused id when present, otherwise choose a deterministic fallback.
6. Test with concrete user input (`performKeyInput` + `assertIsFocused()`), not direct state mutation or conditional input. Use screenshots only for focus appearance. See [Compose UI testing patterns](../compose-ui-testing-patterns/SKILL.md).
7. Finish when intentional targets, exceptional edges, loading/refresh restoration, and user-input focus tests are in place.

## Recipes

```kotlin
val requester = remember { FocusRequester() }
Button(
    onClick = onClick,
    modifier = Modifier
        .focusRequester(requester)
        .onFocusChanged { isFocused = it.isFocused },
) { Text("Play") }

LaunchedEffect(items.isNotEmpty()) {
    if (items.isNotEmpty()) requester.requestFocus()
}
```

```kotlin
Modifier
    .focusProperties {
        up = headerRequester
        left = FocusRequester.Cancel
    }
    .onPreviewKeyEvent { event ->
        if (event.type == KeyEventType.KeyUp && event.key == Key.Back) {
            onBack()
            true
        } else {
            false
        }
    }
```

```kotlin
composeTestRule.onNodeWithTag("screen").performKeyInput {
    pressKey(Key.DirectionDown)
}
composeTestRule.onNodeWithTag("play-button").assertIsFocused()
```
