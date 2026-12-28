# Antigravity and Gemini delegation

Use this reference when Antigravity is the active runtime or when routing
Gemini models on any route. The table is the user's routing policy, not a claim
that Gemini, Claude, and Codex models are equivalent.

1. Inspect exposed delegation tools, installed agent definitions
   (`.agents/agents/*.md`, `~/.gemini/config/agents/*.md`), allowed tools,
   workspace mode, and model/effort controls. Antigravity and Gemini routing
   expose three model-selection surfaces:
   - **`invoke_subagent` (native subagents):** Accepts abstract `Model`
     tiers (`inherit`, `flash_lite`, `flash`, `pro`) and no per-call effort
     parameter. In the desktop app on personal Google Accounts, a Gemini agent
     can also run a subagent on a specific Gemini model from the model selector
     when the runtime exposes that option; other surfaces keep tiers only, and
     no per-call effort parameter is exposed. Use built-in `research`
     (read-only, no network access) for bounded discovery or read-only
     analysis, `define_subagent` for custom read-only or restricted roles, and
     `self` (or a write-enabled custom type) for resumable implementation and
     repairs.
   - **Host / ACP orchestration (e.g., `delegate_task`):** Uses the host
     catalog's base model ID (`gemini-helium`, `gemini-4-neon`,
     `gemini-4-carbon`) paired with its effort/thinking option (such as
     `thought_level`: `low`, `medium`, `high`, and `xhigh` where exposed;
     `gemini-4-carbon` caps at `high`). In the live host catalog, Helium uses
     the ID `gemini-helium` (not `gemini-4-helium`) alongside the legacy
     `gemini-4-hydrogen` entry in the same tier.
   - **Antigravity CLI and `swarm` (`agy` / `swarm`):** Expose concrete Gemini
     model slugs (`agy models` or `swarm` `models`, e.g.,
     `gemini-4-neon-medium`, `gemini-4-carbon-high`) and/or `--model` with
     `--effort` (`low`, `medium`, `high`, `xhigh`, `max`).
2. Preserve installed agent pins by omitting pinned fields on dispatch;
   installed definitions take precedence over this table. Keep single bounded
   workers on direct Gemini models; do not select Orchestrator variants
   (`gemini-pro-orchestrator*`) unless the caller explicitly asks for an
   orchestrator route. For unpinned fields on host/ACP or `agy`/`swarm`
   surfaces, map the table's `Model / effort` to the surface's exact model ID
   and effort control (or combined slug). On `invoke_subagent`, select the
   table's tier (`flash_lite`, `flash`, `pro`, or `inherit` when the lead's
   verified model matches the assignment), or a specific Gemini model from the
   model selector only when the desktop app on a personal Google Account
   exposes that option; if the caller requires a concrete model or effort level
   that the active `invoke_subagent` surface cannot enforce, return the
   capability mismatch to the lead before dispatch rather than silently
   substituting. Never pass Codex (`fork_turns`, `reasoning_effort`, GPT model
   IDs) or Claude (`haiku`, `sonnet`, `opus`, `fable`, `run_in_background`)
   fields or aliases.
3. Route by the assignment's remaining judgment, including on reassignment.
   Helium means `gemini-helium`, Neon means `gemini-4-neon`, and Carbon
   means `gemini-4-carbon` (or their effort-suffixed slugs on `agy`/`swarm`).
   Verify model and effort availability on the active surface (`agy models`,
   `swarm` `models`, or the host capability catalog) rather than assuming
   entitlement.

| Assignment | Model / effort | `invoke_subagent` tier |
|---|---|---|
| Purely mechanical: exact checks, simple extraction, no judgment | Helium / low | `flash_lite` |
| Computer use or visual interpretation with a defined outcome: navigating screens, matching images, interpreting screenshots or drawings | Helium / medium | `flash` |
| Concise drafting or editing from supplied material, with clear audience and factual requirements | Helium / medium | `flash` |
| Ordinary bounded implementation, fixes, refactoring, and UI fixes with settled requirements and interactions (default) | Neon / medium | `flash` (or `inherit` if lead is Neon) |
| Task lead: coordinate one admitted task (plan, launch, gate, hand back) | Neon / high | `pro` |
| Substantial synthesis across several sources, clear constraints | Neon / high | `pro` |
| Complex or ambiguous: judgment across interacting components | Neon / medium | `pro` |
| Difficult correctness investigations or independent correctness reviews: competing paths, ownership, ordering, cancellation, security, data integrity | Neon / high | `pro` |
| Conflicting evidence, or demanding deliverables needing cross-component polish | Carbon / high | `pro` |

4. `Carbon / high` (or `pro` on `invoke_subagent`) is the top routine row.
   Reserve `max` effort, and `Carbon` above `high` where a surface exposes it,
   for justified exceptions: explain why `Carbon / high` is insufficient and
   confirm availability. Repository size, elapsed time, missing inputs, or
   routine tool failures do not justify them. If `Carbon` is unavailable or not
   entitled on the active surface, use `Neon / xhigh` and report the
   substitution to the lead; never downgrade silently.
5. Follow the [Antigravity handoff rules](subagent-selection.md#antigravity)
   for resuming owners via `send_message` (`conversationId`), reactive wakeup
   without polling, forbidding nesting on `self`, fresh read-only independent
   audits (`research` or read-only `define_subagent` without the implementation
   conversation), and landing or verifying commits and branch refs before
   killing a `share` or `branch` workspace. Recheck a resumed owner's model,
   tools, and workspace state before giving it a new assignment; start a fresh
   suitable agent if the existing owner cannot meet the requirements. Keep
   independent audits separate from repair owners.
6. Finish selection when the effective agent capability, model or tier
   settings, workspace isolation, and reactive delivery satisfy the assignment.
   Return unavailable capabilities or unresolvable setting mismatches to the
   lead before dispatch.
