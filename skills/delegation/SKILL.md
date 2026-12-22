---
name: delegation
description: Use when the user invokes the delegation playbook, or the user's instructions direct its use when delegating work or deciding whether to delegate.
---

# Delegation

## Core principle

Match each bounded assignment to the capability and judgment it needs, while
keeping architecture, integration, authorization, and final acceptance with
the lead. Installed agent definitions are authoritative for pinned settings.

## Procedure

1. Apply this playbook when the user invokes it or the user's instructions
   direct its use for delegation; either covers delegation and reassignment
   throughout the current task. Without either, a generic request to implement
   work or use subagents does not apply it. Keep required constraints in agent
   briefs so they apply without child agents loading this skill. Loading the
   skill does not authorize implementation.
2. Prefer solo work for small or tightly coupled tasks; use delegation or
   worktrees when independent work or isolation justifies them. Each fresh
   subagent pays cold-context cache-write overhead, so prefer finishing work in
   the active session or reusing a warm owner when it is small, tightly coupled,
   or sequential and does not need fresh context or isolation (especially avoid
   nested subagents). Keep long-lived orchestrator and task-lead threads lean:
   compact them before average context grows past roughly 150K–200K tokens per
   turn, relying on durable task state and handoff pointers rather than
   accumulated transcript history, and defer thread rotation to the calling
   workflow's rotation procedure. Leave task-graph execution, worktree
   lifecycle, integration sequencing, and implementation gates to the calling
   workflow, such as `implement-with-subagents`.
3. Choose the capability before the runtime role name: specific discovery,
   predetermined mechanical checking, implementation with self-review and
   repair ownership, or independent read-only analysis. For analysis, state
   the mode: review against requirements, or investigation of a concrete
   unresolved question. Establish concrete evidence before an investigation.
   Brief parallel or adversarial reviewers by concrete method, primary evidence
   source, and failure mode—never by persona roleplay (name the checks to run,
   not a voice to imitate).
4. If a route is explicitly required, consider that route alone. Otherwise,
   discover the host's delegation tools from the current session and consider
   the host route first, then the provider-native route when allowed. For each
   candidate route, identify the worker's provider and resolve model and effort
   using its policy below and any applicable pins. When several providers
   are available and none is required, choose between them with
   [cross-provider model choice](references/subagent-selection.md#cross-provider-model-choice).
   Select the first route
   that can deliver those settings and meets the assignment's workspace,
   isolation, permissions, result delivery, and same-owner follow-up needs.
   Use the selected route's own dispatch controls. Follow reference links
   relative to this loaded `SKILL.md` in its actual skill directory.
   - [Codex](references/codex.md): exposed roles, installed TOML pins, model
     and effort routing, and fresh-context calls.
   - [Claude Code](references/claude-code.md): agent definitions, model and
     effort routing, invocation overrides, and owner/reviewer lifecycle.
   - [Antigravity](references/antigravity.md): exposed `invoke_subagent` tiers,
     host catalog (`model` + `thought_level`) and `agy`/`swarm` Gemini routing,
     installed agent pins, and reactive/workspace lifecycle.
   - [Pi](references/pi.md): extension discovery, model-family routing,
     `provider/id:thinking` dispatch, pins, fresh context, and resume.
   - [Open models](references/open-models.md): Kimi, DeepSeek, GLM, Qwen,
     and Mistral model and effort routing on any runtime or provider.
   - Other runtimes: use their exposed capabilities, installed policy, and
     provider-specific model identifiers and effort values.
5. Reassess capability and judgment for every new assignment, including
   reassignment, independently of the parent task's size or model. Keep the
   lead's model unchanged. File count, component count, or a sensitive area
   alone does not raise a tier; when judgment matters, prefer a stronger model
   at lower effort over a weaker model at higher effort. Preserve pinned
   settings and access restrictions. If required capability or settings
   are unavailable, report and resolve the mismatch before dispatch. Name the
   assignment category in the brief and justify departures from the default
   row. For investigations, name the unresolved question; for reviews,
   identify the correctness checks; for synthesis, identify the evidence or
   deliverable demands. At opus or fable (Claude Code), Sol (Codex),
   `gemini-4-neon`/`gemini-4-carbon` or `pro` (Antigravity), Kimi K3.1 Pro
   (open models), or an equivalent tier with high effort or above, make that
   question or those checks concrete; touching a risky area alone does not
   qualify. If work stalls, diagnose missing inputs, tool failures, or routine
   test repairs before considering a higher tier.
6. Write the worker-facing text using the fields in the
   [handoff brief](references/subagent-selection.md#handoff-brief). Give it
   enough context to stand alone. For a proposed dispatch, pair the brief
   with its selected role, effective model and effort, and the runtime's
   fresh-context settings. Before dispatch or reply, check the brief itself
   for the workspace, remote writes and further delegation fields.
7. Launch independent assignments in parallel. Queue work behind another agent
   only for a stated dependency, such as shared files, a contract, or ordering;
   name that dependency. Separate worktrees alone do not remove dependencies.
   Batch tightly related small items into one worker rather than fanning out
   many tiny cold-context subagents, and keep step 6's `Further delegation`
   field forbidden unless the caller explicitly grants nesting and justifies
   its overhead.
8. Choose independent audits proportionally to risk unless the calling
   workflow requires one. A trivial edit that cannot change behavior (typo,
   comment, wording fix) needs none. Size alone never makes a behavior change
   trivial: a one-line condition or agent-instruction change is not. Use a fresh
   read-only reviewer without the implementation conversation. Supply original
   requirements, the plan when available, and exact review scope; require a
   `ship`, `fix-first`, or `rethink` verdict with evidence. Keep repairs with
   the original worker and context where possible; the lead may take ownership
   or explicitly reassign them. Run at most three review rounds on one change.
   If the third verdict is not `ship`, start no fourth round and do not accept
   the work: report the open findings to the user and let them decide. A calling
   workflow's own rules (required reviews, round limit or escalation) override
   this step's trivial-edit exemption and round limit.
9. Inspect delegated diffs and verification evidence before accepting the work.
   Repeat checks when evidence is incomplete or affected code changes, without
   duplicating adequate validation. Return failures to the owner for repair
   and reassess affected evidence.

## Finish gate

Finish when the lead has inspected the assigned result and its evidence,
resolved failures or reported the specific blocker, and made the acceptance
decision under the calling workflow. For advice-only requests, finish with the
assignment choices and their reasons; do not spawn agents or start execution.
