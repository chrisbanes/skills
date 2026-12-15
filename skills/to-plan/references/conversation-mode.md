# Conversation mode

Read this reference after [choosing the source](../SKILL.md#choose-the-source)
and selecting conversation mode. Establish the desired outcome, scope,
acceptance boundary, and every material user-facing decision. Resolve routine
implementation detail from repository evidence and the conversation.

A conversation source is decision-complete only when its stated contract plus
repository-supported details establish title, goal, success criteria, scope,
constraints, decisions, trade-offs, repository target, validation, and re-plan
boundaries with no material unresolved choice. Without an authorized,
decision-complete source:

1. Ask one direct, answerable question about the next material decision, with a
   recommended option, and discover facts rather than asking the user to find
   them. Do not just describe the missing decision.
2. Continue until every required contract component is clear.
3. Present one compact, self-contained summary of the goal, success criteria,
   scope, constraints, and decisions; explicitly ask the user to confirm it
   before drafting.

When reviewing a blocked conversation source, state the next missing decision
as one direct question to ask and say drafting remains blocked. Also make the
later handoff explicit: after the answers complete the contract, present the
self-contained summary and ask the user to confirm it before drafting. Do not
bundle the next decision with later questions. A decision-complete current
instruction or an already confirmed summary needs no new confirmation.

Without an inline task, reuse prior conversation only when exactly one compact,
decision-complete summary is followed by explicit user confirmation. If Plan
mode is active, ask the user to switch to Default mode before writing; this
applies even to an already authorized source and does not require reconfirmation.

Use the decision-complete current instruction or the confirmed summary before
the user's confirmation, then inspect later messages for changes. Linked issues
and rejected options are context. Return to the interview for a later conflict
or contract-creating choice.

## Choose the draft size

1. Apply the shared workflow’s [baseline](workflow.md#establish-context-and-baseline)
   and [discovery](workflow.md#validate-and-discover) sections. Read those sections
   through the end of discovery for a compact draft. Verify the files, focused
   check and committed baseline before choosing it.
2. Use a compact draft for one settled edit and its check when one person can
   complete and verify both in one checkout. If an assumption needs proof, the
   work crosses a consequential boundary, or the plan assigns more than one task
   (including any review task), use the [full workflow](workflow.md) with the
   [conversation header](plan-templates.md#conversation-plan) and [shared full plan body](plan-templates.md#full-plan-body).
   Record review owned by another workflow as a caller constraint in either draft size.
3. For a compact draft, write the marker below and the title. Record the branch
   and full SHA under `**Planned against:**` and the checkout condition under
   `**Local state:**`. State the edit, its boundaries and the exact
   acceptance check (input, command or manual action, working directory and
   expected result). Keep repairs within the confirmed scope. Allow one focused diagnosis and at most two repair cycles for a factual plan mismatch; ordinary repairs do not consume that budget. Stop on changed requirements or exhausted authority. Include explicit caller constraints.
   Omit graph fields unless requested. Check the draft alone suffices for
   execution. Preserve compatible existing edits and stop on conflict.

```text
<!-- to-plan:conversation-plan:v1 id=<lowercase UUIDv4> -->
```

For a new draft, derive `.scratch/to-plan/<conversation-slug>.md` from the
authorized title: lowercase, replace runs outside `[a-z0-9]` with `-`, trim,
truncate to 60 characters and trim again, or use `plan`. Generate one lowercase
UUIDv4 plan ID. Reuse a prior path only when this conversation returned that
exact path and ID and its marker still matches; otherwise select `-2`, `-3`, and
so on. Stop rather than overwrite a missing or mismatched established marker.

Keep drafts and replans local. Revalidate the draft, then return path,
baseline, validation evidence, plan ID, concise summary, and this handoff.
For local delivery, tell the caller to open one MR from the executor's verified
integration branch when authorized.

```text
Use implement-with-subagents to execute the approved plan at <absolute scratch path>. Delete the plan file only after successful implementation; preserve it on blockers.
```
