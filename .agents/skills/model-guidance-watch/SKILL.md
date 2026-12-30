---
name: model-guidance-watch
description: Use when running the scheduled model-guidance scan that checks provider model releases, deprecations, and benchmarks against the delegation routing references.
metadata:
  internal: true
---

# Model guidance watch

Maintainer-only scan for this repository; `metadata.internal` keeps it out of
`npx skills` installs. Read this file from `origin/main`, not a local checkout.

## Core principle

You are a read-only scanner: report findings and hand changes to one
delegate. Do not edit files, commit, push, or open PRs yourself.

## 1. Baseline

Run `git fetch origin` and read each reference from origin/main
(`git show origin/main:<path>`):

- `skills/delegation/references/codex.md` pins full model IDs
  (Luna/Sol/Terra/Astra) and reasoning efforts per assignment row.
- `skills/delegation/references/claude-code.md` uses aliases
  (haiku/sonnet/opus/fable), effort levels, and Claude Code mechanics
  (per-call effort version floor, Agent fields). A new Claude version behind an
  existing alias does not by itself need an edit.
- `skills/delegation/references/antigravity.md` pins Gemini base
  model IDs (Hydrogen/Neon/Carbon, such as `gemini-4-hydrogen`),
  effort/`thought_level` values per assignment row, `invoke_subagent` tiers
  (`inherit`/`flash_lite`/`flash`/`pro`), `agy`/`swarm` slugs and `--effort`
  values, and the Carbon-unavailable fallback.
- `skills/delegation/references/open-models.md` lists open-model names
  (Kimi, DeepSeek, GLM, Qwen, Mistral) in preference order per assignment
  row, with efforts, the top routine row, and default-effort warnings.
- `skills/delegation/references/pi.md` relies on `pi-subagents` mechanics:
  `provider/id:thinking` dispatch, thinking levels, `context`, the wait and
  resume tools (`subagent_wait`, `subagent_resume`, and their 0.90
  equivalents), `modelScope`, `maxThinking`, and bundled agent defaults.

- `skills/delegation/references/subagent-selection.md`, under
  `## Model hints`, lists advisory hints by exact model ID: `user` hints
  with a date, and `provider guidance` or `sentiment` hints with their sources
  and checked date.

If a provider reference is added under
`skills/delegation/references/`, include it and its provider's
sources.

## 2. Sources

Use standard web search. If a URL moved, find the current official page.

Official sources are sufficient on their own:

- Anthropic: models overview, model deprecations, release notes, and prompting
  guides (platform.claude.com/docs).
- Claude Code: <https://code.claude.com/docs/en/sub-agents>, the
  model-configuration docs, and best practices posts
  (<https://claude.com/resources/best-practices>).
- OpenAI: platform.openai.com/docs/models, platform.openai.com/docs/deprecations,
  prompting guides (developers.openai.com / platform.openai.com/docs/guides),
  and the changelog.
- Codex: developers.openai.com/codex models and config reference (model IDs,
  `reasoning_effort` values, subagent and agent role settings).
- Google Gemini: ai.google.dev/gemini-api/docs/models, the Gemini API
  deprecations page, changelog or release notes, thinking-level docs, and
  prompting guides (ai.google.dev/gemini-api/docs/prompting-strategies).
- Antigravity: the official Antigravity docs and changelog (`invoke_subagent`
  tiers, `define_subagent`, `agy`/`swarm` model and effort options, agent
  definition locations).
- Open models: each family's official model card or release post (Moonshot
  Kimi, DeepSeek, Z.ai GLM, Qwen, Mistral on Hugging Face or the vendor
  blog), including whether weights are public and image input is supported.
- Pi: the `pi-subagents` docs
  (<https://github.com/nicobailon/pi-subagents/tree/main/docs>) and changelog.

Benchmarks only corroborate:

- Public agentic-coding leaderboards: SWE-bench (Verified/Pro),
  Terminal-Bench, and the Artificial Analysis Intelligence and Coding Agent
  indexes (open-weights rankings). Vendor-run scores in a model card count
  as provider guidance, not independent benchmarks.
- This repository's own results in `evals/artifacts/` on origin/main.

## 3. Classify each finding

A finding is **change-required** if any of these hold:

- A pinned model ID is deprecated, retired, or superseded within its tier by
  its provider.
- Official guidance moves a use case to a different tier or model, or changes
  the available effort levels.
- Official guidance or at least two independent benchmarks show a new open
  model overtaking a listed one in its row, or a listed open model is
  superseded or loses public availability.
- An alias, Agent field, or Claude Code, Codex, Antigravity, or Pi mechanism
  the skill relies on changes, including `invoke_subagent` tier names and
  `agy`/`swarm` model or effort flags.
- At least two independent benchmarks agree that two adjacent tiers should
  swap order.
- A hinted model ID is superseded: carry its hints to the successor with
  `carried from <old ID>`.
- Evidence that meets the hint rules in `## Model hints` contradicts a hint
  of any label, including `user`, or supports a new hint.

Otherwise classify it as **noted** (such as a single benchmark, or a new model
with no tier implication) or **already-handled**. Ignore findings published
before the last commit touching the reference files unless the files still
contradict them.

## 4. Dedupe through GitHub

Use the `gh` CLI.

- If a PR from a branch starting `automation/model-guidance-` is open and new
  change-required findings exist, add one PR comment with them and their
  evidence. Start no task.
- If a closed, unmerged PR from such a branch cited the same evidence, treat it
  as the user's rejection and report the finding as already-handled.

## 5. Delegate the update

Skip this step unless new change-required findings remain and no such PR is
open.

Call `orchestrator_capabilities`, then start exactly one `delegate_task` with
isolation `worktree`, role `implementation`, and title
`Update delegation model guidance`. Make its brief self-contained:

- **Objective:** update the model routing guidance to reflect the findings.
  List each finding with its source URL, checked date, and the exact table rows
  or lines to change.
- **Checkout:** the new worktree from origin/main, on a new branch
  `automation/model-guidance-<YYYY-MM-DD>`.
- **Scope:** the reference files from step 1. Grep for every old model ID,
  alias, effort, or tier being replaced across `skills/`, `evals/cases/`,
  `README.md`, and `evals/README.md`, and update them consistently, except
  the `<old ID>` in a `carried from <old ID>` note. Eval cases
  that name models include `delegation-*`,
  `delegation-antigravity-*`, `delegation-pi-*`, `subagent-handoff-*`, and
  `shepherd-large-log-helper-novel`. Do not
  edit `evals/artifacts/`, which is historical. If
  `skills/delegation/references/subagent-selection.md` would change,
  edit that file directly.
- **Rules:** follow AGENTS.md's skill authoring checklist. No version bumps,
  no live model evaluations, and no AI attribution in commits or PRs.
- **Validation:** `npm run lint`, `npm run evals:validate`,
  and `npm test` must pass. Report each command, exit code, and output tail.
- **Finish:** commit, push, and open a PR against main with an evidence table
  (finding, source URL, checked date, change made) and the validation results.
  Link the PR. Do not merge.
- **Blocker:** if the evidence is ambiguous about which tier a model belongs
  in, stop and report rather than guessing. Further delegation is forbidden.

## 6. Report

Finish by posting a brief report:

- Sources checked, one line each, including any that failed to load.
- Findings by class (change-required, noted, already-handled), each with its
  source and provider (Anthropic, OpenAI, Google, an open-model vendor, or Pi).
- Action taken: none, a PR comment (link), or a started task (task ID or
  thread link).
