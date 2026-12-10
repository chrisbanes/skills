# Bundled release helper

## Supported contract

Use this helper only for libraries using `gradle-maven-publish-plugin`
(`com.vanniktech.maven.publish`). Confirm application in published modules,
including through convention plugins, before configuring it. The helper accepts
explicit commands; it does not detect or enforce this plugin prerequisite itself.

Adapt repository facts into the helper configuration; do not copy a command
from an unrelated project. The helper is based on Haze's `scripts/release.py`
at commit `3eb4b565d8140ff7e3b7404864267967afc830e3`, with preparation moved
before publication. It supports a single shared version property, an optional
Markdown changelog, optional Haze-style Metalava API snapshots, and local or tag-driven
CI publication. Other version stores or release systems need a supported
implementation before this helper can mutate them.

Semantic changelog coverage, version confirmation, user approval of the prepared
release, authorization and choosing
repository checks remain the agent's responsibility. The helper does not infer
those decisions from a successful command.

## Commands

Resolve the installed skill directory, then use explicit root and config paths:

```sh
python3 <skill-dir>/scripts/release.py --root <repository> --config <config.json> preflight
python3 <skill-dir>/scripts/release.py --root <repository> --config <config.json> prepare
python3 <skill-dir>/scripts/release.py --root <repository> --config <config.json> publish
python3 <skill-dir>/scripts/release.py --root <repository> --config <config.json> recover
python3 <skill-dir>/scripts/release.py --root <repository> --config <config.json> unprepare
```

Run only the command matching the authorized phase. `prepare` creates the
release commit and local tag but does not publish or push. `publish` verifies
the prepared state, publishes and completes Git state. `recover` collects
read-only provider/Git evidence. Recovery requires
only `release_version`, `tag` (or the release-version default), `remote`, `branch`
and `publication.artifact_check`, plus credential names to exclude if applicable.
It does not require `next_version`, a publication mode or a publishing command.
An artifact command that explicitly uses `{next_version}` still requires that
value; use a release-only verifier to inspect an interrupted release. Preparation binds the configuration and its single resolved Git push destination
to the release commit. For a filesystem remote, use an explicit repository
path (including any `.git` suffix) or a local file URL. Verify the destination when presenting the release for
approval. Older prepared commits without this binding need manual reconciliation. Changing it requires inspecting and re-preparing the release.
Check the outcome before advancing. `preflight` is for execution readiness, not a substitute for
a read-only review of supplied evidence.

Run `unprepare` only when the user explicitly asks to undo the prepared release.
Use the original config and the clean checkout on its prepared branch. The
helper requires HEAD and the local tag to identify that candidate. It checks
for a prior publication attempt or recorded push, verified artifact absence,
and live branch and tag reachability at the bound push destination. Unknown
evidence, a matching remote ref, or lock contention stops rollback. The helper
cannot detect an out-of-band push whose remote refs were later deleted or
rewritten. If reachability is unknown because remote tips are missing locally,
check that the remote's fetch URL matches the bound push destination. If it
matches, run `git fetch <remote> --tags` before retrying authorized rollback.
Otherwise retain the prepared state and reconcile the destination. On success
the helper restores the parent and removes the local tag, then
reports `head_sha`, `removed_release_sha`, and `removed_tag`. Verify the clean
parent and absent local tag before preparing a revision. If rollback stops
partway through, inspect HEAD, the workspace and the tag before any further
mutation. The tag may remain after the branch was restored.

`preflight`, `prepare`, `publish`, and `unprepare` serialize through a
nonblocking OS lock at `kotlin-release.lock` in the common Git directory,
including across linked worktrees. Wait for the owner if the lock is held.
The lock file remains for reuse. `recover` can read state during a stopped or
active operation. Treat its results as individual observations. The helper
records a local, per-commit marker before attempting publication. Preserve it
for reconciliation. Use an exclusive checkout during destructive operations.

On execution failure, read the JSON on stdout and use its `error`, `command`
(a fixed verb when known), `exit_code` (null if unavailable, including a
timeout), and `completed_stage` (null before the first completed stage). The
stage describes progress before any cleanup. A failed Gradle wrapper check can
include `gradle_run` with bounded numeric and Boolean evidence from its summary.
Use the original Gradle workflow's `status` for its bounded task and source
diagnostics. The release helper withholds command arguments, free-form build
output and child stderr. Git subprocesses time out after 60 seconds. Configured
checks and verifiers default to 900 seconds. Local publication defaults to
3600 seconds. Set `command_timeout_seconds` and `publication_timeout_seconds`
in the original config to override them. Each accepts an integer from 1 to
14400. After a configured-command timeout, the helper allows up to 10 seconds
for termination before killing the process. On POSIX it signals the command's
process group. If interrupted, the helper stops the configured command and
exits `128+signal` without JSON, so run `recover` and inspect before retrying.
Inspect the latest state before retrying a timed-out or partial mutation.

## Configuration

Keep the JSON configuration outside the working tree. Never put credentials in
it. Use explicit resolved versions, Git destinations, and argument arrays;
commands run without shell interpolation. Command templates accept
`{release_version}`, `{next_version}` and `{tag}`. Discover required credential *names*
from publishing configuration. Keep credentials out of command arguments.

Configure these fields from the repository:

| Field | Meaning |
| --- | --- |
| `release_version`, `next_version` | Confirmed release and next snapshot versions |
| `version_file`, `version_key` | Relative property file and shared version key; Haze uses `gradle.properties` and `VERSION_NAME` |
| `branch`, `remote`, `tag` | Explicit Git destinations and release tag |
| `release_date` | Release date in `YYYY-MM-DD` format |
| `changelog` | Null when absent; otherwise `path`, exact `unreleased_heading`, and `release_heading` template |
| `api_snapshots` | `haze-published` for published-module Metalava API discovery, or `disabled` for repositories without it |
| `checks` | Argument arrays for required validation commands |
| `command_timeout_seconds`, `publication_timeout_seconds` | Optional timeouts for checks and verifiers, and for local publication respectively |
| `publication.mode` | `local` or `tag-ci` |
| `publication.command` | Local publishing argument array; omit for tag CI |
| `publication.artifact_check` | Read-only verifier argument array covering every expected artifact/version |
| `publication.ci_check` | Tag-CI verifier argument array bound to the release workflow/commit |
| `publication.required_credentials` | Names required for local publication and stripped from checks/verifiers in either mode; never values |
| `env_file` | Defaults to `~/.env`, loaded only for local publication; use synthetic files in tests |

Haze's changelog heading template is:

```text
## {version} <small>{date}</small> { id="{version}" }
```

Preserve an existing repository style instead of inserting Haze's markup into
plain Markdown. API discovery copies Metalava-generated `api/api.txt` to
`api/<release_version>.txt` only for modules declaring a non-empty
`POM_ARTIFACT_ID` in their own `gradle.properties`. If a module's
`build.gradle.kts` declares `mavenPublishing { … coordinates(…) }` and its
Metalava API file is present, discovery reports a missing property as a
preparation error. Check convention-driven modules yourself. Resolve a missing
marker through the repository's supported configuration before preparation.
Run the repository's Metalava generation and compatibility checks first.
Use `disabled` when the repository does not maintain these Metalava files.

For Gradle commands, create the `gradle-run` workflow independently and place
its `run` invocation in each argument array, including a concrete verification
question. Finish that workflow separately after the requested commands finish,
when its status permits cleanup. Preserve uncertain runs for recovery. Do not store
raw Gradle output in release evidence or commit a workflow identifier.

## Verification adapters

Use repository-supported commands or the bundled
[reference adapters](../scripts/verify_release.py) for public Maven files and
GitHub Actions release workflows. Artifact verification
must report published only when all expected coordinates and versions are
available, absent only when absence is established, and unknown on timeout,
authorization failure or incomplete coverage. CI verification must identify
the intended workflow and release commit.

Adapters report a JSON object with `state`. Artifact states are `published`,
`absent` or `unknown`. CI states are `passed`, `failed`, `pending` and
`unknown`. Only `passed` permits tag-CI publication to advance.

For `publication.artifact_check`, configure the exact public HTTPS file URLs
required for the release. The adapter requires HTTP 200 for every file to
report `published` and HTTP 404 for every file to report `absent`. Mixed
responses, redirects and other HTTP errors return `unknown`. Use a repository
verifier if the endpoint can conceal authorization failures as HTTP 404.

```json
["python3", "<skill-dir>/scripts/verify_release.py", "artifact-check", "https://repo.example.org/maven/library/{release_version}/library-{release_version}.pom"]
```

For `publication.ci_check`, select the release workflow by ID or filename.
Use a workflow scoped to release tag pushes. The adapter matches the tag's
peeled local commit, the tag name and the `push` event through the
[GitHub Actions workflow-runs endpoint](https://docs.github.com/en/rest/actions/workflow-runs#list-workflow-runs-for-a-workflow).
An absent matching run is `pending`. Failed HTTP requests and incomplete
responses are `unknown`. For a private repository, use `--token-env` with a
separate read-only Actions token name in the environment. The adapter sends
the value only to the GitHub API and does not follow redirects. Each request
has a 10-second socket timeout. CI defaults to one read and can retry pending
runs up to 30 attempts, five seconds apart.

```json
["python3", "<skill-dir>/scripts/verify_release.py", "ci-check", "--repository", "owner/repo", "--workflow", "release.yml", "--tag", "{tag}", "--attempts", "30"]
```

Use a repository-specific verifier when these endpoint assumptions do not
apply. Supply bounded polling when publication is asynchronous. Unknown or
incomplete verification leaves the release pending.

## Credentials and recovery

The environment file is parsed as literal assignments with optional `export`
and single or double quotes. Shell substitution and unsupported syntax are
rejected without printing the line. Explicit process environment values take
precedence. Configured checks and artifact/CI verifiers receive an explicit
environment with the configured release credential names removed, including
credentials already exported by the caller. The configured publishing command retains
those release credentials. Keep credential names configured during recovery so
its artifact verifier is also sanitized. Missing required values block local
publication. Tag-triggered CI uses existing Git authentication and CI-managed
publishing secrets; it does not load or require local dotenv values. Child command output is
sensitive: use only the helper's bounded outcome, never expose raw logs or
request that the user paste secrets.

Preparation requires the configured remote branch to exist and its tip to be a
known ancestor of local HEAD. If not, refresh and reconcile the checkout first.
After a failed check, preparation restores only unchanged, unstaged files owned
by that attempt. It preserves files changed or staged by a check and never resets
the index. Inspect any remaining changes before retrying; do not discard them
with a blanket reset.

If preparation or publication stops, inspect the reported stage and current
Git/artifact state. Preserve the prepared commit and any evidence. Do not rerun
publication to discover whether it worked. A published artifact with an absent
tag requires a verified Git recovery action, not another upload; an unknown
artifact state needs readback first. Manual recovery must remain within the
original authorization and never overwrite existing remote release state.
