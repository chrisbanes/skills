# GitHub board operations

Apply [board workflow](workflow/board.md) before writes. Prefer the connector
when complete; fall back to `gh` CLI/GraphQL.

## Resolve the Project and items

1. **Project scope:** resolve the Project via
   `gh project view "$project_number" --owner "$project_owner" --format json`
   (matching URL, owner, number, and node ID), then paginate its `fields` and
   `items` below. **Parent scope:** skip Project resolution and resolve the
   issue tree via [GitHub scope](github-delivery.md#direct-issue-scope).
2. **Project scope only:** paginate Project `fields` and `items` (preserving
   item order), resolving exact `Status` (`Todo`, `In Progress`, `Done` or
   configured overrides) and optional `Priority` option order. Hold on legacy
   5-column Status (`Backlog`, `Todo`, `Ready to implement`, `In progress`,
   `Done`) or committed `docs/agents/run-github-project.md`. (Parent scope
   skips this step and uses native sub-issue order.)
3. Paginate repo labels (exact name/ID pairs), resolve bot login via
   `gh api user --jq .login`, and read the user's configured GitHub login from
   committed repo facts.

## Read label authority

Paginate GraphQL `timelineItems` (`LABELED_EVENT`, `UNLABELED_EVENT`, and
Project V2 add/remove/status events filtered to `project.id == bound project`):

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

Match GraphQL event ID to REST `node_id` via
`gh api --paginate "repos/$owner/$repo/issues/$number/timeline?per_page=100"`
and require `performed_via_github_app == null`. For
[who filed an issue](workflow/repository-defaults.md#who-filed-an-issue), read
`user.login`, `created_at`, `performed_via_github_app`, and `body` from
`gh api "repos/$owner/$repo/issues/$number"`.

## Write and verify a claim or Status

- **Project scope:** add missing tracked issues with `gh project item-add`;
  claim via `gh issue edit "$number" --repo "$owner/$repo" --add-assignee "$bot_login"`
  and `gh project item-edit --id "$item_id" --project-id "$project_id" --field-id "$status_field_id" --single-select-option-id "$option_id"`;
  release via `--remove-assignee "$bot_login"` + Status update. Refetch and
  verify after every write.
- **Parent scope:** add/remove the configured claim label via `gh issue edit`
  and refetch label IDs. Reconcile unknown outcomes before retrying.

## Record CI parking

Keep legacy `run-github-project:` markers for compatibility. Publish a
bot-authored comment via [delivery operations](github-delivery.md#delivery-operations)
with `<!-- run-github-project:parked-implementation:v1 -->` (issue/PR/head/base,
claim, required checks, 3 round heads, check-run IDs, sanitized fingerprint—no
paths/secrets/raw logs) and read back. On resume, post
`<!-- run-github-project:resume-parked-implementation:v1 -->` referencing the
prior permalink/digest and verified recovery evidence.
