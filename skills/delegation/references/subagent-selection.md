# Worker selection and handoff

Use Implementation ownership before choosing who will edit. Use the handoff
procedure once delegation is permitted or required. The calling workflow
owns delegation triggers, scope, grants, and acceptance rules.

1. Read the user's instructions, repository agent guidance, and the calling
   workflow's role, scope, and permission requirements. Keep the selected lead
   model unchanged. If delegation is optional, stay in the current agent for
   small or tightly coupled work without an independent task.
2. Choose by required capability before runtime role name or cost. Match the
   task to bounded discovery, predetermined checking, implementation and
   repair ownership, or independent judgment-based review. Use an exceptional
   investigator for a concrete unresolved question backed by evidence, not a
   broad topic or large task. Respect configured agent and model choices; this
   reference does not pin a model or reasoning level. Confirm the chosen
   agent's actual read/write access, tools, isolation, capacity, and ability to
   persist or resume for the required work.
3. Give the agent one bounded assignment using the handoff brief below. Prefer
   pointers to existing plans, instructions, checkout state, and evidence over
   copying their contents when each recipient can retrieve the referenced
   material. Keep task-specific scope and permission differences explicit in
   the brief. Verify that every recipient can access each reference and that it
   still describes the assigned state; replace an inaccessible or stale pointer
   with a corrected reference or the smallest necessary excerpt. A pointer does
   not supply missing scope, action authority, acceptance criteria, or source
   authority. A fresh independent audit must still receive a self-contained
   brief, including the approved source, fixed base and candidate, review
   standard, and required verdict and coverage; pointers may provide supporting
   context but cannot make those essentials depend on inherited conversation.
4. After bounding the assignment, select model and reasoning together under
   the user's model-selection policy for delegated work. Classify the actual
   delegated work independently of the parent ticket, caller's model, or role
   name: worker and independent reviewer describe responsibilities, not model
   tiers.
   Preserve explicit configured selections and apply that policy to unspecified
   settings before dispatch; do not duplicate its model table here. When the
   route can launch more than one provider and none is required, apply
   [cross-provider model choice](#cross-provider-model-choice).
5. Retain the agent handle when follow-up or repair may be needed. Inspect its
   returned work and evidence under the calling workflow's acceptance rules;
   an agent's success report is not independent acceptance. Return failed work
   to the same owner when the calling workflow requires that continuity.

Finish this handoff with the selected capability and actual runtime role, the
model and reasoning level only when exposed, the bounded brief, and the result
or blocker. If a required capability is unavailable, report it to the caller;
if delegation was optional, the caller may continue solo within its own rules.

## Cross-provider model choice

When the route may launch more than one provider, first list every provider it
can launch with one unfiltered capability call (on T3 Code,
`orchestrator_capabilities` without `search`). A filtered result, an earlier
plan or a provider that refused one launch does not settle which providers are
available. Name no provider in a brief or report until that list is in hand.

Apply this when the route can launch more than one provider and none is
required; otherwise use that provider's table alone. Do not assume any specific
provider (such as Codex) is active; rely on the unfiltered capability list so
cross-provider routing works symmetrically between whichever providers are
enabled (for example, Claude and Antigravity/Gemini). Choose the worker, and
the reviewer's model and effort, on the merit of the assignment, not by the
lead's provider, a project default, or earlier launches. The reviewer's
provider is the one stated exception: step 3 prefers one other than the
worker's.

1. For each available provider, take the model and effort from its
   assignment row. Weigh those candidates with the
   [model hints](#model-hints) and choose the best suited. A hint may select
   another model the route offers, except a tier its provider file reserves
   for justified exceptions; that tier still needs the stated justification.
   Use the effort from the chosen provider's assignment row.
2. When candidates from active providers are comparably suited (for example,
   routine bounded implementation, discovery, synthesis, or independent review),
   prefer the provider with lower context/cache-write overhead or more
   remaining quota/headroom when the runtime or hints distinguish them, rather
   than defaulting to the lead's provider. Keep higher-tier models (such as
   `claude-opus-5-5` for UI/visual judgment and hard escalations) where their
   capability or hint genuinely governs. When neither quota nor overhead
   distinguishes an exact tie (or the runtime exposes neither), pick either and
   record the tie.
3. After settling the worker, choose the independent reviewer separately
   from it. Prefer a provider other than the worker's, and take that
   provider's correctness-review row (model and effort), when it is usable for
   the route: enabled in the unfiltered list, a catalog model, supports the
   required runtime mode, and the launch is accepted. When several such
   providers are usable, choose among them as in steps 1 and 2. This is a
   preference, not a requirement. Otherwise keep the worker's provider and the
   model and effort its correctness-review row selects, even when the worker
   uses that model, and record the fallback
   reason (for example no other provider enabled, mode unsupported, launch
   refused or failed, or a required provider or pin). Independence comes from
   a fresh, read-only, non-forked session; a fallback never holds the review.
   Never move up a tier only to differ from the worker.
4. Name each hint relied on, or the tie, in the brief or dispatch proposal.
   Required providers or models, installed pins and organization
   restrictions override hints.

## Model hints

Hints are advisory and keyed by exact model ID. A `user` hint records the user's
own view, needs no source, and overrides others on conflict. A
`provider guidance` hint states only what the provider's own docs or
announcement say and cites only those pages. A `sentiment` hint needs at least
two independent sources; outlets relaying the same benchmark or author count
once. Exclude price-only claims, comparisons only against a model's
predecessor, single-source claims, and sources that do not name the exact
model version. Models without a hint are omitted. When a provider supersedes a
model, carry its hints to the successor and append `carried from <old ID>`;
drop that note once evidence for the successor confirms the hint, and drop the
hints when a model is retired without a successor.

- `claude-fable-5-2`: demanding reasoning and long-horizon agentic work; start with Opus 5.5 and move to Fable when Opus falls short (source: provider guidance, https://platform.claude.com/docs/en/about-claude/models/choosing-a-model; checked 2026-12-08)
- `claude-opus-5-5`: UI and visual work (source: user, 2026-12-08)
- `claude-opus-5-5`: reserve for UI/visual judgment, complex or ambiguous judgment, and hard escalations rather than routine bounded subagent work (source: user, 2026-12-18)
- `claude-opus-5-5`: complex, open-ended work requiring sustained judgment; clearly stronger there than Sonnet 5.5 (source: provider guidance, https://platform.claude.com/docs/en/about-claude/models/choosing-a-model, https://www.anthropic.com/claude-sonnet-5-5; checked 2026-12-08)
- `claude-sonnet-5-5`: prefer over Opus 5.5 for ordinary bounded implementation, fixes, and refactoring when staying on Claude (source: user, 2026-12-18)
- `claude-sonnet-5-5`: well-scoped everyday tasks and bug fixes (source: provider guidance, https://www.anthropic.com/claude-sonnet-5-5, https://platform.claude.com/docs/en/about-claude/models/choosing-a-model; checked 2026-12-08)
- `claude-haiku-5-5`: narrowly scoped, high-volume and subagent tasks; Sonnet 5.5 and Opus 5.5 are better for complex agentic coding (source: provider guidance, https://www.anthropic.com/claude-haiku-5-5; checked 2026-12-08)
- `claude-haiku-5-5`: ahead of `gpt-6-luna` on terminal agentic tasks (Terminal-Bench 4.0) (source: sentiment, https://www.anthropic.com/claude-haiku-5-5, https://artificialanalysis.ai/articles/claude-haiku-5-5; checked 2026-12-08)
- `gpt-6.3-astra`: demanding work such as diagnosing a bug across services (source: provider guidance, https://learn.chatgpt.com/docs/models; checked 2026-12-08; carried from gpt-6.2-astra)
- `gpt-6.3-astra`: frontend, web design and 3D work; leads Sol on AA-3D (source: provider guidance, https://openai.com/index/introducing-gpt-6-2-astra-sol; checked 2026-12-08; carried from gpt-6.2-astra)
- `gpt-6.3-astra`: may omit blockers from reports; verify completion claims (source: provider guidance, https://openai.com/index/introducing-gpt-6-2-astra-sol; checked 2026-12-08; carried from gpt-6.2-astra)
- `gpt-6.2-sol`: everyday coding, writing and work across several sources; within 0.5 points of Astra on FrontierCode 2.0 (source: provider guidance, https://learn.chatgpt.com/docs/models, https://openai.com/index/introducing-gpt-6-2-astra-sol; checked 2026-12-08)
- `gpt-6.2-sol`: UI and frontend builds often need extra polish (source: sentiment, https://coderabbit.ai/blog/gpt-6-2-sol-and-astra-review, https://promptslove.com/blog/gpt-6-2-sol-review/; checked 2026-12-08)
- `gpt-6.2-sol`: may omit blockers from reports; verify completion claims (source: provider guidance, https://openai.com/index/introducing-gpt-6-2-astra-sol; checked 2026-12-08)
- `gpt-6.1-terra`: writing, visual understanding and computer use; OpenAI recommends Sol and Astra for coding (source: provider guidance, https://learn.chatgpt.com/docs/models; checked 2026-12-08)
- `gpt-6-luna`: focused, repeatable tasks with a clear target output (source: provider guidance, https://learn.chatgpt.com/docs/models, https://openai.com/index/practical-guide-building-gpt-6/; checked 2026-12-08)
- `gemini-4-neon`: UI and visual work (source: user, 2026-12-08)
- `gemini-4-neon`: preferred underused active-provider option (no cache-write surcharge) for routine bounded implementation, refactoring, and cross-provider correctness reviews alongside or instead of Claude (source: user, 2026-12-18)
- `gemini-4-neon`: complex, interactive software engineering such as multi-file refactoring and repository-wide debugging; finishes faster than Carbon (source: provider guidance, https://aistudio.google.com/docs/choosing-a-model; checked 2026-12-08)
- `gemini-4-carbon`: long-horizon asynchronous work and deep verification; slowest of the three; escalate to it when Neon at high or xhigh gets stuck (source: provider guidance, https://aistudio.google.com/docs/choosing-a-model; checked 2026-12-08)
- `gemini-helium`: preferred low-overhead executor (no cache-write surcharge) for bounded discovery, mechanical checks, and narrow fix-verification rechecks; legacy catalog alias `gemini-4-hydrogen` occupies the same tier (source: user, 2026-12-18)
- `gemini-helium`: fast executor for routine code edits and parallel worker subagents (source: provider guidance, https://aistudio.google.com/docs/choosing-a-model; checked 2026-12-08; carried from gemini-4-hydrogen)

## Implementation ownership

1. Classify the approved work under the calling workflow's ownership rules
   and the applicable runtime model and effort policy. For an otherwise
   solo-eligible item or serial chain, assess the judgment needed for the
   entire assignment. For parallel work, assess each worker assignment under
   the existing graph rules. Read the lead's effective settings from exposed
   runtime evidence, including the user's picker selection. Keep those
   settings fixed. Use the existing runtime-specific guidance from
   `delegation` or the caller's configured policy. If an opt-in
   requires a policy choice that cannot be resolved, report it in step 4.
2. Resolve required implementation settings field by field. Apply explicit
   implementation pins first. With automatic implementation routing enabled,
   require the applicable policy's effective choice for each unpinned field,
   accounting for eligible configured profiles and installed role pins. With
   a pin alone, only its specified fields constrain solo eligibility and
   the usual worker policy fills open fields if a worker is needed. Without
   either request, treat the policy recommendation as advisory for eligible
   solo work. Keep the existing worker policy for work already requiring
   delegation. A picker choice, installed worker pin or profile default
   alone does not opt the caller into automatic implementation routing.
3. Keep the lead when the work qualifies for solo and the lead is verified
   to meet all required fields. Otherwise, for a solo-eligible item or chain
   with required settings, select one authorized, isolated, resumable worker
   that meets them. Keep the worker for every item and repair, retaining
   per-item commit, acceptance, integration and affected-check gates. For
   parallel work, retain the existing frontier and worker ownership rules
   and match required settings for each assignment. Treat unavailable or
   unverified settings as a mismatch. Use actual runtime support and preserve
   installed role pins when testing whether a route is possible.
4. Record the owner, reason and exposed effective model and effort in the
   existing preflight or delivery record. If a compatible route is temporarily
   busy, retain it and wait under the calling workflow's capacity rules.
   Treat a route that cannot fit the configured limits as unavailable.
   If no authorized route can satisfy the request, pause affected work before
   edits. Record the required model and effort where resolved, the mismatch
   or missing evidence, and the supported resume action, such as selecting
   matching lead settings or authorizing a compatible worker. Ask for explicit
   acceptance before using different settings. Continue unrelated ready work
   where supported. On resume, reconcile prior work and keep the repair owner
   under the existing recovery rules. Use the reviewer's existing policy
   independently of implementation routing.

## Handoff brief

Fill every field, by value or by an accessible pointer to an existing record;
mark a non-applicable field `n/a`. Do not create a new plan, packet, or other
document solely to avoid a short inline detail when no suitable record exists.

- Objective or question. Specify the concrete method, primary evidence source,
  and checks to run; do not use persona roleplay in place of methods.
- **Workspace.** Exact checkout path and state, including branch and base
  SHA when applicable. In an editing brief, include “Preserve others' edits,
  including concurrent changes in your owned files.” In every brief, include
  “Create scratch files, logs and backups with `mktemp`, or restore from Git
  (`HEAD` or a WIP commit); never use a fixed name in a shared temp directory,
  because parallel agents share `/tmp` when the sandbox is off.”
- Relevant instructions and evidence.
- Allowed actions and forbidden actions.
- Acceptance criteria and expected result.
- Blocker to report if it cannot proceed.
- **Remote writes.** Include “Remote writes are reserved to the root task
  and require user authorization.” State the current grant separately.
- **Further delegation.** State the lead's explicit grant or include
  “Further delegation is forbidden.”
- Implementation only: owned files, focused validation, and escalation
  triggers. When the diagnosis depends on how an earlier release behaved, mark
  that premise unverified and have the worker prove it at that release's tag
  before coding. Stop and return to the lead, keeping ownership, when the plan or
  requirements are ambiguous, an unowned file needs changing, an interface
  outside the task must change, or an approved test seam does not fit.
- Review only: approved source, fixed base and exact candidate head, standards,
  and verdict format: `ship`, `fix-first`, or `rethink` with a coverage account.

## Return

- Each validation or check command: command, exit code, tested SHA, short
  output tail, and path to a log holding the complete output. A read-only agent
  may cite an existing log or mark the log path `n/a`.
- Blockers.
- Decisions returned to the lead.
- Implementation only: commit SHA, base SHA, files changed, and whether the
  worktree is clean.
- Review only: verdict, findings with evidence, and coverage account.

The complete log, not the tail, is the evidence the caller inspects when
acceptance needs it. When a governing skill or wrapper forbids reading raw
output, such as `gradle-run`, report its bounded summary and run identifier
instead of a log path; that summary is the evidence, and no one reopens the raw
log.

## Claude Code

- Resume an owner with `SendMessage` to its agent ID.
- Nesting is on by default: forbid the Agent tool in the brief unless the
  caller grants further delegation.
- Only when this `delegation` playbook is not active and there is no user
  model-selection policy, leave `model` unset so it is inherited and set
  effort only when the user asks. When the playbook is active, pass `model`
  and `effort` explicitly for unpinned fields per
  [Claude Code delegation](claude-code.md).
- A top-level session runs workers in the background and waits for the
  completion notification; do not poll or sleep.
- Check the session's completion behavior before launching nested work.
  Interactive nested calls normally wait for results. In headless `-p` or SDK
  sessions with fork mode off, nested agents can default to background and
  report to the main agent after the parent returns. When the parent needs a
  result before returning, use the runtime's foreground/wait mechanism
  (`run_in_background: false` where exposed); put independent launches in one
  message to keep them parallel.
- Before dispatching background writers, establish permission for the commit
  and validation commands they will run, reusing existing authorization. A
  worker denied permission reports a blocker and does not seek a workaround.
- `Explore` and `Plan` are one-shot; do not use them for owners that may need
  repair or follow-up.

Verify runtime mechanics against [Claude Code subagent
documentation](https://code.claude.com/docs/en/sub-agents); session mode and
exposed tool capabilities govern result delivery.

## Antigravity

- Resume an owner with `send_message` using its returned `conversationId`;
  inspect or stop subagents with `manage_subagents`.
- Subagents (`invoke_subagent`) and background commands (`run_command`) deliver
  completions via reactive wakeup: end the turn with no tool calls to wait; do
  not poll, sleep, or call a nonexistent `wait_agent`.
- `invoke_subagent` exposes abstract `Model` tiers (`inherit`, `flash_lite`,
  `flash`, `pro`) and no per-call effort parameter. Use built-in `research`
  (read-only, no network access) or a custom type created with `define_subagent`
  (`EnableWriteTools: false`, `EnableSubagentTools: false`) for fresh
  independent read-only reviews. Built-in `self` inherits full parent write and
  subagent tools, so forbid further delegation in the brief unless the caller
  explicitly grants it.
- `invoke_subagent` and `swarm` support `workspace: "inherit"`, `"share"`, and
  `"branch"`. Killing a subagent (`manage_subagents`) or swarm worker (`swarm`
  `kill`) permanently deletes its `share` or `branch` workspace. Prefer `share`
  (shared repository metadata) over `branch` (isolated clone) when task branch
  refs must remain in the parent repository, and land or verify required commits
  and branch refs before killing the worker.
- On host/ACP orchestration surfaces (`model` + `thought_level`) and `swarm` or
  CLI (`agy`) surfaces (`agy models` or `swarm` `models`, `--model` +
  `--effort`), apply concrete Gemini model and effort selections directly rather
  than translating Codex or Claude names. Keep single bounded workers on direct
  models instead of Orchestrator variants (`gemini-pro-orchestrator*`) unless
  the caller explicitly asks for an orchestrator route.

Verify runtime mechanics against [Antigravity CLI
documentation](https://antigravity.google/docs/cli/features); exposed tool
capabilities govern model selection, workspace isolation, and result delivery.
