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
   identities. Legacy callers and standalone planning retain their
   [shared configuration and overrides](../../deliver-issue/references/provider-bindings.md#shared-repository-configuration).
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
