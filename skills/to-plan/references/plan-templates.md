# Full plan templates

## Tracker plan marker

```markdown
<!-- to-plan:implementation-plan:v2 -->

**Revision:** <positive integer>
**Supersedes:** <previous plan permalink or none>
**Replan report:** <verified report permalink or none>

## Implementation plan

**Issue:** <canonical issue URL>
**Planned against:** `<branch>` at `<full SHA>`
**Publication mode:** Reviewed | Autonomous
**Local state:** Clean | Unrelated changes present
```

## Conversation plan

```markdown
<!-- to-plan:conversation-plan:v1 id=<lowercase UUIDv4> -->

# <Established task title>

**Planned against:** `<branch>` at `<full SHA>`
**Local state:** Clean | Unrelated changes present

## Approved source contract

<Self-contained goal, acceptance criteria, scope, constraints, and material
decisions; fresh sessions must not rely on chat history.>
```

## Full plan body

Append this body to the selected header (nest headings one level deeper under
`## Implementation plan` in tracker plans). Include any commissioned review as
a dependent slice.

```markdown
## Approach

<Concise intended route.>

## Guardrails

- <Contracts or behaviors that must remain unchanged; explicit out-of-scope items.>
- Routine implementation and fixture corrections stay within unchanged
  requirements, coverage, architecture, and authority; record them and renew
  affected evidence. Factual plan mismatches allow one diagnosis and two repair
  cycles (ordinary repairs do not consume that budget). Stop on material
  contract/design changes or exhausted authority.

## Planning decisions

- <Non-obvious choice and supporting evidence; optional bounded proof slice.>

## Implementation context

- **Existing:** `<path>` — `<symbol>` (<responsibility and callers>).
- **New / Follow:** `<path>` — `<symbol>` (omit if unused).

## Implementation slices

**Task graph and parallelism:** <Confirm acyclic DAG; distinguish behavioral
prerequisites, shared-file conflicts, and final integration requirements; name
ready concurrent tasks and stop boundaries.>

### 1. <Observable increment>

**Task ID:** `<unique ID, e.g. T1>`
**Depends on:** `none` | `<task ID>, ...`
**Files and symbols:** <Affected files, ownership/interfaces, entry/new symbols.>
**Test:** <Test file/seam, inputs, assertions, expected results; omit if
non-test validation applies.>
**Implementation:** <Observable change and settled decisions; exact wiring or
error branches only where risk or ambiguity warrants it.>
**Validate:** From `<working directory>`, after <setup or none>, run `<exact
command>`; expect <observable result>.
**Complete when:** <Observable deliverable and passing focused check.>

## Acceptance coverage

| Acceptance criterion | Slice | Verification |
| --- | ---: | --- |
| <One observable acceptance criterion> | <slice #> | <Focused check> |

## Final validation

- From `<working directory>`, after <setup or none>, run `<exact command>` at
  <integrated candidate or repo/provider trigger>; expect <observable result>.

## Review focus

- <Task-specific risk; omit if none.>
```

## Integrated-candidate review task

See the [task lead’s review requirement](../../lead-task/references/review.md#commission-candidate-review)
and [behavioral review and repair](../../lead-task/references/behavioral-review.md).
For a standalone plan declaring this task, give a fresh independent reviewer
the approved source/plan, standards, base, exact clean head, diff, and check
evidence. Return repairs to the owner, renew checks, and resume the same
reviewer (escalate after three rounds without `ship`). Gate push, publication,
and acceptance on `ship` at the exact final head.
