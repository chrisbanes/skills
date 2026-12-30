---
name: delegation
description: Use when the user invokes the delegation playbook, or the user's instructions direct its use when delegating work or deciding whether to delegate.
---

# Delegation

## Core principle

Match each bounded assignment to the capability and judgment it needs while
keeping architecture, integration, authorization, and final acceptance with the
lead. Installed agent definitions are authoritative for pinned settings.

## Procedure

1. **Confirm activation.** Apply this playbook when explicitly invoked or
   directed by user instructions (covering delegation and reassignment for the
   task). Put required constraints directly in worker briefs so children do not
   need to load this skill. Loading this skill does not authorize edits.
2. **Prefer solo work for small or coupled tasks.** Fresh subagents pay
   cold-context cache-write overhead—keep small, sequential, or tightly coupled
   work in the active session or reuse a warm owner. Keep long-lived lead
   threads lean by compacting before average context exceeds ~150K–200K tokens
   per turn (relying on durable state/pointers rather than transcript history;
   thread rotation belongs to the calling workflow).
3. **Choose capability before runtime role.** Match each assignment to bounded
   discovery, mechanical checking, implementation/repair ownership, or fresh
   independent read-only analysis (review against requirements, or concrete
   evidence-backed investigation). Brief parallel or adversarial reviewers by
   concrete method, primary evidence source, and failure mode—never by persona
   roleplay.
4. **Resolve route and provider.** Honor an explicitly required route alone;
   otherwise discover host delegation tools first, then provider-native routes.
   Resolve model and effort from the chosen provider's policy below (preserving
   installed pins); when multiple providers are available and none is required,
   apply [cross-provider model choice](references/subagent-selection.md#cross-provider-model-choice):
   - [Codex](references/codex.md)
   - [Claude Code](references/claude-code.md)
   - [Antigravity](references/antigravity.md)
   - [Pi](references/pi.md)
   - [Open models](references/open-models.md)
   - Other runtimes: use exposed capabilities, installed pins, and native
     model/effort controls.
5. **Reassess judgment per assignment.** Classify each assignment (and
   reassignment) independently of parent size or lead model (keep lead model
   unchanged). Prefer a stronger model at lower effort over a weaker model at
   higher effort when judgment matters. Name the assignment category and
   justify any departure from the default row. At high-effort top tiers
   (`opus`/`fable`, `Sol`, `gemini-4-neon`/`gemini-4-carbon`/`pro`,
   `Kimi K3.1 Pro`, or equivalent), name the concrete unresolved question,
   correctness checks, or synthesis demands—file count or risky area alone does
   not qualify. On stalls, diagnose missing inputs or tool failures before
   escalating tier; report unavailable required settings before dispatch.
6. **Write a stand-alone brief** using the
   [handoff brief](references/subagent-selection.md#handoff-brief) fields
   (pairing proposed dispatches with role, effective model/effort, and
   fresh-context settings; confirm workspace, remote-writes, and
   further-delegation fields before sending).
7. **Parallelize independent work only.** Queue behind another agent only for a
   named dependency (shared files, contract, or ordering—separate worktrees do
   not remove dependencies). Batch tightly related tiny items into one worker
   and keep `Further delegation` forbidden unless explicitly granted.
8. **Size independent audits to risk.** Skip audits for purely non-behavioral
   edits (typos, comments); size alone never makes a behavior change trivial
   (a one-line condition or agent-instruction edit is not). Use a fresh
   read-only reviewer without implementation context, requiring `ship`,
   `fix-first`, or `rethink` with evidence. Keep repairs with the original
   owner. Cap at 3 review rounds—if round 3 is not `ship`, stop and report open
   findings to the user (calling-workflow review/round rules override this step).
9. **Verify before accepting.** Inspect diffs and verification evidence
   yourself; return failures to the owner and rerun affected checks only when
   evidence is missing or code changed.

## Finish gate

Finish once the lead has inspected the assigned result/evidence and accepted it
or reported the blocker (for advice-only requests, return routing choices and
reasons without spawning agents).
