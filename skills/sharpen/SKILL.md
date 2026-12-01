---
name: sharpen
description: Use when explicitly asked to sharpen, challenge, or raise the ambition of a task, prompt, investigation, or recurring workflow before planning or execution.
disable-model-invocation: true
---

# Sharpen

## Core principle

Make a task deeper, better-aimed, or better-tested—not merely bigger—before
committing to a plan or implementation. Ground every upgrade in primary
material, concrete methods, and an independent outside judge, and stop for user
approval before executing expanded scope.

## Procedure

1. **Select applicable levers, or stop unchanged.** Read the supplied task,
   prompt, issue, or recurring workflow. This skill is read-only: do not edit
   files, open issues, or execute expanded scope. Evaluate **Depth**,
   **Altitude**, and **Range** against the lever table below; skip any lever
   whose `Skip when` condition applies and state why. If no lever applies (for
   example, a bounded bug fix already grounded in primary artifacts with a
   failing reproducer, or a settled contract ready for `to-plan`), leave the
   task unchanged, state briefly why it is already sharp, and stop.
2. **Inspect local reality only when needed.** If sharpening applies and the
   supplied context does not already identify available primary data, tools,
   and verification harnesses, inspect only the smallest relevant local files
   or context needed to verify what exists.
3. **Run the Depth pass (only when selected).** Before rewriting the task,
   answer four questions:
   - *Practitioner gap:* What would a field-leading practitioner check or build
     here that the current ask omits?
   - *Rawest primary material:* What primary data, logs, traces, git history,
     schemas, or source files exist instead of pre-digested summaries? Treat any
     claimed cause or conclusion as an unverified hypothesis to test against
     that primary material.
   - *Real instruments and methods:* Which concrete tools, queries, profilers,
     scripts, statistical checks, or simulations replace prose guesses?
   - *Independent outside judge:* What external check—other than the model or
     the user eyeballing the output—proves the result is right (deterministic
     test, holdout dataset, benchmark, historical replay, static check, or fresh
     independent reviewer)?
   If no real instrument or outside judge exists in the environment, name the
   exact missing tool, dataset, or harness as a prerequisite. Where the user
   controls an arbitrary incremental target, you may propose an ambitious
   stretch target alongside the baseline requirement.
4. **Run the Altitude pass (only when selected).** Identify the goal behind the
   goal and the decision or durable system the output serves. Propose one
   higher-altitude alternative (such as a repeatable check or decision workflow
   validated against past history alongside the current process). List every
   environment and wiring prerequisite needed to operate there (raw data access,
   version-to-commit mapping, reproducible test hosts, permissions); report
   missing prerequisites as setup blockers rather than claiming the route is
   ready.
5. **Run the Range pass (only when selected).**
   - Replace static artifact nouns with **verbs** describing what the work must
     accomplish (which audience must decide what under uncertainty, or which
     failure class must be caught).
   - Select one to three outside disciplines—including an adversarial check when
     high-stakes claims or assumptions are present—strictly by the **concrete
     technique or falsification check** each runs, naming exact checks and
     evidence sources instead of personas.
6. **Deliver the sharpened brief and pause.** Return:
   - Selected and skipped levers with brief reasons.
   - Findings for each selected lever, calling out unverified assumptions and
     missing environment prerequisites.
   - One ready-to-use rewritten task or prompt—or two bounded options
     (*deeper same-scope* vs. *higher-altitude*) when Altitude applies—naming
     primary inputs, instruments, methods, and the outside judge.
   - An explicit handoff question asking the user to confirm or select an option
     before moving to planning (`to-plan`), a design interview or multi-session
     mapping workflow when open design branches or larger scope remain (such as
     `grilling` or `wayfinder` if installed), or direct execution.

## Lever selection

| Signal | Lever | Skip when |
| --- | --- | --- |
| Surface summary, pre-digested input, unverified diagnosis, or generic prompt | **Depth** | The task already uses primary artifacts, concrete methods, and an outside judge |
| Recurring chore, status deck, manual triage, or fixing individual instances of an ongoing failure | **Altitude** | Fixed external spec, one-off bounded change, or purely creative work |
| Single-discipline blind spot, high-stakes narrative/decision, or untested failure modes | **Range** | The task is a narrow technical check with an established single-field method |

## Example

Weak ask: *"Our CI got slower this month—summarize recent PRs and suggest how
to make it 15% faster."*

- **Depth:** Use 60 days of raw CI timing logs and git history instead of PR
  summaries; test build-step regressions, cache misses, and fan-out with timing
  distributions; verify changes with repeated timed CI runs and check whether a
  50% cut is reachable.
- **Altitude (optional):** Propose an automated per-PR timing regression check
  validated against the past 60 days; prerequisite is structured CI timing
  export.
- **Range:** Reframe *"CI summary"* as *"cutting p90 developer wait time without
  reducing defect detection"* via critical-path queueing analysis and a
  defect-escape check.

## Boundaries and exceptions

- **Fixed contracts stay fixed:** Never silently rewrite an approved issue
  contract, PR requirement, or external constraint; offer any altitude upgrade
  as a separate option requiring approval.
- **No persona theater:** Never ask the model to "act like" or "write like" a
  role; drop any Range proposal that changes vocabulary without naming a
  distinct check, tool, or evidence source.
- **No self-graded outputs:** Never accept model self-review as the outside
  judge.

## Finish gate

Finish when the response either confirms the task is already sharp and stops
unchanged (Step 1), or delivers Step 6 within `Boundaries and exceptions` with
zero workspace or tracker mutations.
