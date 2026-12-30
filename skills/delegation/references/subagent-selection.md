# Worker selection and handoff

Use [Implementation ownership](#implementation-ownership) before choosing who
edits; calling workflows retain delegation triggers, grants, and acceptance.

1. Keep the lead model unchanged; stay solo for small or tightly coupled work
   when delegation is optional.
2. Pick capability (discovery, mechanical check, implementation/repair owner,
   or fresh independent review) before runtime role or cost, confirming actual
   tools, permissions, isolation, capacity, and resumability.
3. Brief each agent with [Handoff brief](#handoff-brief). Prefer accessible
   pointers over copying plans/instructions (verifying every recipient can read
   them; fresh independent audits still need a self-contained brief with source,
   base/head, standard, and required verdict).
4. Classify model and effort independently of parent size or lead model using
   the provider's policy (or [Cross-provider model choice](#cross-provider-model-choice)
   when multiple providers are available).
5. Retain handles for repairs and inspect returned diffs/evidence before
   accepting—an owner's report is never independent acceptance.

## Cross-provider model choice

When multiple providers are available and none is required, first list every
available provider with one unfiltered capability call (on T3 Code,
`orchestrator_capabilities` without `search`)—name no provider until that list
is in hand. Apply symmetrically across whichever providers are enabled (never
default to the lead's provider):

1. Take each available provider's model/effort from its assignment row, weigh
   candidates using [Model hints](#model-hints) (hints cannot bypass an
   exceptional tier's justification rule), and pick the best suited.
2. On comparable candidates, prefer lower context/cache-write overhead or more
   remaining headroom; record ties explicitly.
3. **Independent reviewer:** choose separately after settling the worker,
   preferring a provider other than the worker's (taking its correctness-review
   row) when usable (enabled, catalog model, supports mode, launch accepted).
   This is a preference, not a gate—fall back to the worker's provider/row and
   record why rather than holding review or moving up a tier merely to differ
   (independence comes from a fresh, read-only, non-forked session).
4. Cite the relied-on hint (or tie) in the brief/proposal. Required providers,
   models, pins, and org limits override hints.

## Model hints

Advisory hints keyed by exact model ID covering task suitability and
provider-documented prompting quirks (`user` overrides on conflict;
`provider guidance` cites official docs; `sentiment` requires ≥2 independent
sources; carry hints forward on model succession with `carried from <old ID>`):

- `claude-fable-5-2`: demanding reasoning and long-horizon agentic work; start with Opus 5.6 and move to Fable when Opus falls short (source: provider guidance, https://platform.claude.com/docs/en/about-claude/models/choosing-a-model; checked 2026-12-21)
- `claude-opus-5-6`: UI and visual work (source: user, 2026-12-08; carried from claude-opus-5-5)
- `claude-opus-5-6`: reserve for UI/visual work, complex or ambiguous judgment, and hard escalations rather than non-UI routine bounded subagent work (source: user, 2026-12-18; carried from claude-opus-5-5)
- `claude-opus-5-6`: complex, open-ended work requiring sustained judgment; clearly stronger there than Sonnet 5.5 (source: provider guidance, https://platform.claude.com/docs/en/about-claude/models/choosing-a-model, https://www.anthropic.com/claude-sonnet-5-5; checked 2026-12-08; carried from claude-opus-5-5)
- `claude-sonnet-5-6`: well-scoped everyday tasks and bug fixes (source: provider guidance, https://www.anthropic.com/claude-sonnet-5-6, https://platform.claude.com/docs/en/about-claude/models/choosing-a-model; checked 2026-12-21)
- `claude-haiku-5-5`: narrowly scoped, high-volume and subagent tasks; Sonnet 5.5 and Opus 5.5 are better for complex agentic coding (source: provider guidance, https://www.anthropic.com/claude-haiku-5-5; checked 2026-12-08)
- `claude-haiku-5-5`: ahead of `gpt-6-luna` on terminal agentic tasks (Terminal-Bench 4.0) (source: sentiment, https://www.anthropic.com/claude-haiku-5-5, https://artificialanalysis.ai/articles/claude-haiku-5-5; checked 2026-12-08)
- `gpt-6.3-astra`: demanding work such as diagnosing a bug across services (source: provider guidance, https://learn.chatgpt.com/docs/models, https://learn.chatgpt.com/docs/agent-configuration/subagents.md; checked 2026-12-22)
- `gpt-6.3-astra`: frontend, web design and 3D work (source: provider guidance, https://openai.com/index/introducing-gpt-6-3-astra; checked 2026-12-22)
- `gpt-6.3-astra`: may omit blockers from reports; verify completion claims (source: provider guidance, https://openai.com/index/introducing-gpt-6-2-astra-sol; checked 2026-12-08; carried from gpt-6.2-astra)
- `gpt-6.2-sol`: everyday coding, writing and work across several sources (source: provider guidance, https://learn.chatgpt.com/docs/models; checked 2026-12-22)
- `gpt-6.2-sol`: UI and frontend builds often need extra polish (source: sentiment, https://coderabbit.ai/blog/gpt-6-2-sol-and-astra-review, https://promptslove.com/blog/gpt-6-2-sol-review/; checked 2026-12-08)
- `gpt-6.2-sol`: may omit blockers from reports; verify completion claims (source: provider guidance, https://openai.com/index/introducing-gpt-6-2-astra-sol; checked 2026-12-08)
- `gpt-6.1-terra`: writing, visual understanding and computer use; OpenAI recommends Sol and Astra for coding (source: provider guidance, https://learn.chatgpt.com/docs/models; checked 2026-12-08)
- `gpt-6-luna`: focused, repeatable tasks with a clear target output (source: provider guidance, https://learn.chatgpt.com/docs/models, https://openai.com/index/practical-guide-building-gpt-6/; checked 2026-12-08)
- `gemini-4-neon`: UI and visual work (source: user, 2026-12-08)
- `gemini-4-neon`: preferred underused active-provider option (no cache-write surcharge) for routine bounded implementation, refactoring, and cross-provider correctness reviews (source: user, 2026-12-18)
- `gemini-4-neon`: complex, interactive software engineering such as multi-file refactoring and repository-wide debugging; finishes faster than Carbon (source: provider guidance, https://aistudio.google.com/docs/choosing-a-model; checked 2026-12-08)
- `gemini-4-carbon`: long-horizon asynchronous work and deep verification; slowest of the three; escalate to it when Neon at high or xhigh gets stuck (source: provider guidance, https://aistudio.google.com/docs/choosing-a-model; checked 2026-12-08)
- `gemini-helium`: preferred low-overhead executor (no cache-write surcharge) for bounded discovery, mechanical checks, and narrow fix-verification rechecks (source: user, 2026-12-18)
- `gemini-helium`: fast executor for routine code edits and parallel worker subagents (source: provider guidance, https://aistudio.google.com/docs/choosing-a-model; checked 2026-12-08; carried from gemini-4-hydrogen)
- `kimi-k3.1-pro`: natively multimodal agentic model for coding and other agentic work; 65.7 on Terminal-Bench 4.0 against 66.4 for `claude-opus-5-5`, run at `max` effort in the Claude Code harness (source: provider guidance, https://huggingface.co/moonshotai/Kimi-K3.1-Pro; checked 2026-12-21)

## Implementation ownership

1. Assess solo vs. delegated ownership once from the whole graph and exposed
   lead settings (keep lead settings fixed). Explicit implementation pins apply
   first; automatic implementation routing (when opted in—picker/profile
   defaults alone do not opt in) requires policy-matched settings; otherwise
   policy is advisory for solo-eligible work.
2. Keep the lead when solo-eligible and verified to meet all required fields;
   otherwise assign one isolated, resumable worker (keeping it for all items
   and repairs, or workers for every writer in parallel graphs).
3. Record owner, reason, and effective model/effort in the delivery record.
   Wait if a compatible route is temporarily busy; pause before edits and ask
   before substituting if no authorized route satisfies required settings.
   Reviewer routing stays independent of implementation routing.

## Handoff brief

Fill every field (inline or via verified pointer; `n/a` if inapplicable):

- **Objective or question:** pass authoritative user or issue intent by
  accessible raw pointer, or quote it verbatim when inaccessible—never
  paraphrase it into derived rules, and label lead notes/hypotheses separately.
  Never use persona roleplay. For implementation and open investigation, state
  the goal, broader purpose, non-obvious user taste/quality bar, and required
  seam constraints with reasons instead of a step-by-step code recipe. For
  specific discovery, mechanical checks, and independent reviews, specify the
  concrete method, primary evidence source, and checks to run.
- **Workspace:** exact checkout path, branch, and base SHA. In editing briefs,
  include “Preserve others' edits, including concurrent changes in your owned
  files.” In every brief, include “Create scratch files, logs and backups with
  `mktemp`, or restore from Git (`HEAD` or a WIP commit); never use a fixed
  name in a shared temp directory, because parallel agents share `/tmp` when
  the sandbox is off.”
- **Instructions, evidence, acceptance, blockers, and allowed/forbidden
  actions:** keep authority, ownership, push-hold, and return invariants
  explicit. For any task-specific caution, state its scope, reason, and
  exception or go-ahead together so literal models do not stall on routine work.
- **Remote writes:** include “Remote writes are reserved to the root task and
  require user authorization.” State any current grant separately.
- **Further delegation:** state explicit grant or “Further delegation is
  forbidden.”
- **Implementation only:** owned files, focused validation, escalation triggers
  (stop and return on ambiguous spec, unowned-file edits, external interface
  changes, or broken test seam; verify claims about older releases at their
  tag before coding).
- **Review only:** raw approved source, approved plan contract where
  applicable, fixed base, exact candidate head, standards, check evidence,
  prior findings/dispositions on rechecks, and `ship`/`fix-first`/`rethink`
  verdict with coverage account. Exclude the worker's account and lead framing,
  praise, or "just verify X" nudges so the review starts cold.

Before dispatching, read the brief as the receiving model: could it succeed
with only this, does it know why, and is anything in it noise it would do
anyway (including "think harder" reminders, which belong in effort settings)?

## Return

Return each validation command (command, exit code, tested SHA, tail, and
complete-log path—or bounded summary/workflow ID when a wrapper like
`gradle-run` forbids raw logs), blockers, returned decisions, plus commit/base
SHA, changed files, and clean-tree state (implementation) or verdict, findings,
and coverage account (review).

## Claude Code

- Resume via `SendMessage`; forbid the Agent tool in briefs unless nesting is
  granted; never use one-shot `Explore`/`Plan` for resumable owners.
- When `delegation` is active, pass `model` and `effort` explicitly for
  unpinned fields per [Claude Code](claude-code.md).
- Top-level sessions run workers in background and wait for notifications (no
  polling); use `run_in_background: false` when a nested parent needs results
  before returning (batch independent calls in one message). Ensure command
  permissions exist before launching background writers.

## Antigravity

- Resume via `send_message` (`conversationId`); inspect/stop via
  `manage_subagents`. Completions arrive via reactive wakeup (end turn without
  tool calls; no polling or `sleep`).
- `invoke_subagent` exposes `Model` tiers (`inherit`, `flash_lite`, `flash`,
  `pro`) with no per-call effort (desktop personal Google Accounts may expose
  specific Gemini models); use `research` or read-only `define_subagent` for
  fresh independent reviews, and forbid nesting on `self`.
- Killing a subagent/swarm worker deletes its `share`/`branch` workspace—prefer
  `share` over `branch` to keep refs in the parent repo, and land commits
  before killing.
- On host/ACP (`model` + `thought_level`) and `agy`/`swarm` (`--model` +
  `--effort`), use concrete Gemini IDs directly; keep bounded workers off
  `gemini-pro-orchestrator*` unless requested.
