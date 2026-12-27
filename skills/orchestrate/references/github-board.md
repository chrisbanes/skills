# GitHub board operations

Apply the [board workflow](workflow/board.md) before using a write operation.
Use the authenticated repository and exact issue, Project and item identities
throughout. Prefer a connector when it supplies complete evidence. These CLI
examples use verified values for the shell variables.

## Resolve the Project and items

1. Read the owner and Project number from trusted repository facts. With
   `gh project view "$project_number" --owner "$project_owner" --format json`,
   match the exact URL, owner, number and node ID. A board title alone is
   insufficient. For parent scope resolve the exact issue and native child
   graph through [GitHub scope](github-delivery.md#direct-issue-scope).
2. Paginate the Project's `fields` and `items` connections. Include item IDs,
   issue and repository IDs, archive state and field values. Keep the
   verified Project item order. On the configured Status field, resolve
   exactly one single-select field and all three distinct options by exact
   live name. Use the configured names or the conventional `Status`,
   `Todo`, `In Progress` and `Done`. Read the optional configured or conventional
   `Priority` field and its live option order. Verified absence means all
   priorities are unset. Hold on a missing configured fact, a duplicate,
   an ID/name mismatch or incomplete order.
3. Detect the legacy Status options `Backlog`, `Todo`, `Ready to implement`,
   `In progress` and `Done` by their live names or trusted legacy mappings.
   Check for the committed legacy facts file at the same trusted default
   revision. Either legacy signal holds board operations even if items have
   already moved. Other unsupported schemas also hold.
4. Paginate repository labels and resolve exact distinct name/ID pairs,
   including the readiness label and the configured claim label for parent
   scope. Resolve the authenticated bot's account with `gh api user --jq .login`
   or the equivalent authenticated identity operation. For parent scope
   skip the Project Status and Priority fields and use native issue order.
   Resolve the user's configured GitHub login from trusted repository facts.

## Read label authority

Read the issue's current label membership and paginate GraphQL
`timelineItems` with `LABELED_EVENT` and `UNLABELED_EVENT`. The same read gives
the issue's board history: keep only the project events whose `project.id` is the
bound Project's node ID, and treat a null `project` as unknown. For example:

```graphql
query($owner: String!, $repo: String!, $number: Int!, $after: String) {
  repository(owner: $owner, name: $repo) {
    issue(number: $number) {
      id
      timelineItems(first: 100, after: $after, itemTypes: [LABELED_EVENT, UNLABELED_EVENT, ADDED_TO_PROJECT_V2_EVENT,
        REMOVED_FROM_PROJECT_V2_EVENT, PROJECT_V2_ITEM_STATUS_CHANGED_EVENT]) {
        pageInfo { hasNextPage endCursor }
        nodes {
          __typename
          ... on LabeledEvent { id createdAt actor { login } label { id name } }
          ... on UnlabeledEvent { id createdAt actor { login } label { id name } }
          ... on AddedToProjectV2Event { id createdAt project { id } }
          ... on RemovedFromProjectV2Event { id createdAt project { id } }
          ... on ProjectV2ItemStatusChangedEvent { id createdAt previousStatus status project { id } }
        }
      }
    }
  }
}
```

Read `gh api --paginate "repos/$owner/$repo/issues/$number/timeline?per_page=100"`
for app attribution. Match the exact GraphQL event ID to REST `node_id` and
check the issue context, event type, label name, actor and timestamp agree.
A present and null `performed_via_github_app` supplies the no-app evidence.
A missing field, inaccessible actor or unprovable order is unknown. A
nonnull app identifies app-attributed activity. Refetch membership if reads
race. Check the latest addition and any later removal for the exact label.
For a recorded pointer require that same event ID and time. For
[who filed the issue](workflow/repository-defaults.md#who-filed-an-issue), read
`user.login`, `created_at`, `performed_via_github_app` and `body` from
`gh api "repos/$owner/$repo/issues/$number"`; a missing field is unknown. A newer
addition after removal requires a new admission. Consult the ledger write
windows before reporting the result.

## Write and verify a claim or Status

1. Read the exact item, exclusive owner, live Status, label and linked PRs.
   If missing board membership for an authorized tracked chat issue, add the
   exact issue with `gh project item-add` and verify its returned item ID
   against the Project and issue before using it.
2. For Project scope, add only the bot's own assignment with
   `gh issue edit "$number" --repo "$owner/$repo" --add-assignee "$bot_login"`.
   Refetch and verify exclusive ownership. Set the selected Status option
   with the resolved IDs:

   ```sh
   gh project item-edit --id "$item_id" --project-id "$project_id" \
     --field-id "$status_field_id" --single-select-option-id "$option_id"
   ```

   Refetch the exact item and verify the option, issue, membership, assignment
   and continued eligibility before dispatch. On release, remove only the
   verified bot assignment with `--remove-assignee "$bot_login"` and refetch.
3. For parent scope, add or remove only the configured claim label through
   `gh issue edit` with `--add-label` or `--remove-label` and the resolved
   label name. Refetch the exact issue after each write and match label IDs.
   For other authorized label changes use the same readback. If a write's
   outcome is unknown, refetch before retrying and record any partial sync.
4. Read back any verified host merge and current issue outcome before a
   completion sync. Reconcile changes by board item and claim identity.
   Preserve changes made by other owners and hold on conflicting evidence.

## Record CI parking

Keep the legacy `run-github-project:` marker names for compatibility with existing records.

Use the [issue comment operations](github-delivery.md#delivery-operations).
Publish a bot-authored comment with
`<!-- run-github-project:parked-implementation:v1 -->`, exact issue and
scope IDs, PR, branch, head and base, current claim, required checks and
the three round heads, check-run IDs and sanitized fingerprint. Omit paths,
credentials and raw logs. Read back the comment by ID or exact payload,
verify author and payload, and record the permalink and digest. Also
refetch the claim and host evidence before accepting the record.

On resume use `<!-- run-github-project:resume-parked-implementation:v1 -->`
with the prior permalink and digest and the verified current recovery
evidence. Read it back the same way. Reuse a verified matching marker on
retry. A comment is evidence only. Correlate the marker with the ledger,
current claim and host check facts before using it, and hold on ambiguity.
