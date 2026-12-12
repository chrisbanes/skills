# Tracker and code-host bindings

Resolve tracker and code host independently. Read the caller's verified scope,
grants and holds before using an operation. A binding supplies identities and
capabilities. The code host reports the merge. The tracker reports closure.

## Resolve bindings

1. For a named T3 task, read committed `docs/agents/orchestrate.md` at the
   verified default branch under the bot's repository facts rule. Resolve
   tracker identity from the canonical issue URL or the trusted tracker
   setting. Resolve a bare issue number only against that tracker. A GitHub
   origin supplies the GitHub tracker default when no distinct tracker was
   selected. Resolve the code host and repository from the verified checkout
   origin and trusted facts. Reject conflicting, missing or unsupported
   identities. Standalone planning and direct-issue callers resolve their
   settings under [shared repository configuration](#shared-repository-configuration).
2. Select the operation and authenticate against the exact provider identity.
   Use [GitHub](github-delivery.md#delivery-operations) for the selected GitHub
   role, [Jira Cloud](jira-binding.md) for Jira tracker operations, and
   [GitLab tracker](gitlab-binding.md#tracker-operations) or
   [GitLab code host](gitlab-binding.md#code-host-operations) for the selected
   GitLab role. Jira and GitLab are not used in production. Keep credentials
   scoped to the resolved host and role.
3. For code work verify the host's
   [GitHub target](github-delivery.md#resolve-code-host-target) or
   [GitLab target](gitlab-binding.md#code-host-operations) before provisioning.
   Use the configured base branch when selected, otherwise the verified
   default. Record the target branch and its exact tip SHA separately from
   the branch used to read bot facts. Verify the named check and review
   requirements. For a verified planning handoff pass the selected tracker,
   target and current scoped authority into `to-plan`.
4. Verify all required capabilities before their dependent actions. Keep an
   unavailable or ambiguous operation pending with the exact missing evidence.
   Use authoritative resulting state to reconcile ambiguous writes before
   retry. Preserve any existing owner and artifacts pending reconciliation.

## Local sources

For a spec without a tracker item, skip tracker lookup and issue creation.
Return the route and stop. The route starts with `to-plan` in conversation
mode, then uses `implement-with-subagents`. When already in `to-plan`, stay in
conversation mode and hand off one validated plan to `implement-with-subagents`.
The caller opens one MR from the executor's verified integration branch when
authorized.

## Shared repository configuration

For tracker planning, resolve the committed `docs/agents/orchestrate.md`
settings first. Its values are the explicitly configured values compared below.

1. Read the closest trusted repository instructions on the verified base.
   Use `docs/agents/issue-tracker.md` for the tracker provider and repository,
   and `docs/agents/triage-labels.md` for the tracker labels mapped to
   `needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`,
   and `wontfix`, when those instructions reference the exact files. Use only
   applicable files and their committed contents. A referenced file that is
   missing, invalid or has uncommitted edits blocks dependent work. A file
   without a trusted reference supplies no settings. These docs are optional
   for existing bindings and repositories without Matt Pocock's setup.
2. Read the declared tracker provider and explicit tracker repository from
   the tracker guide and the actual tracker label strings from the triage
   table's local-label column. Resolve only fields the current operation
   uses. Bind the labels to the resolved tracker repository or project.
   Leave code host, provider-specific IDs and credentials, board scope,
   Status, Priority, epic, claim and merge policy to the existing provider
   binding. A shared guide's prose supplies no operation grant or alternate
   provider implementation.
3. Compare shared values with explicitly configured values for the same
   tracker or role. Accept matching declarations as one setting and retain
   any ID pins. Use a lone declaration when the other source omits it, and
   existing defaults when neither declares it. Resolve tracker repository
   names to the same provider-qualified identity. If a declared value is
   ambiguous, unsupported or conflicts, name the affected field and both
   sources and stop before dependent work. Never choose one source or fall
   back to defaults to bypass a conflict.
4. Verify the resolved tracker and role identities through the selected
   provider binding. Compare effective values and IDs on refresh and
   recovery as usual. Keep the existing digest when its file and effective
   binding are unchanged. Include shared values used for delivery in the
   existing fields of the resolved snapshot or fingerprint, without hashing
   the shared Markdown or recording its path as a new identity input. A
   prose-only edit that leaves these values unchanged does not invalidate a
   claim. Use the existing binding drift and lease rules for any effective
   change.

Use the provider binding's normal blocked result for affected operations.
Finish configuration validation only after the sources agree and live
identity checks pass. Standalone tracker planning uses the selected issue and
applicable holds. It requires no board role mapping or agent-work label.
Direct issue delivery retains its scoped readiness rules.

## Verified no-change closure

Resolve current integrated acceptance, dependencies and the caller's separate
closure grant before using the selected provider's close operation. Check the
complete tracker and applicable retained PR state before acting. Use the
trackers' [GitHub issue readback](github-delivery.md#delivery-operations),
[Jira link and close](jira-binding.md#link-and-close), or
[GitLab link and close](gitlab-binding.md#link-and-close) steps with no host
operation. Require the terminal tracker readback and applicable attribution.
Missing evidence preserves the open outcome and its next safe action.

## Finish gate

Report exact provider identities, verified outcomes, pending readbacks and the
next action. Keep host merge and tracker closure evidence distinct.
