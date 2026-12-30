# Bundled release helper

For libraries applying `com.vanniktech.maven.publish` with one shared version
property, optional Markdown changelog, optional Metalava `api/api.txt`
snapshots, and local or tag-CI publication. Semantic changelog coverage,
version confirmation, and user approval remain the agent's responsibility.

## Commands

```sh
python3 <skill-dir>/scripts/release.py --root <repo> --config <config.json> preflight
python3 <skill-dir>/scripts/release.py --root <repo> --config <config.json> prepare
python3 <skill-dir>/scripts/release.py --root <repo> --config <config.json> publish
python3 <skill-dir>/scripts/release.py --root <repo> --config <config.json> recover
python3 <skill-dir>/scripts/release.py --root <repo> --config <config.json> unprepare
```

- `prepare` commits release files and tags locally (binding config + resolved
  push destination) without publishing/pushing. `publish` verifies prepared
  state, publishes, and advances Git state. `recover` reads provider/Git state
  read-only (needs only `release_version`, `tag`, `remote`, `branch`,
  `publication.artifact_check`, and credential names to strip).
- `unprepare` (explicit user request only): verifies clean branch at prepared
  `HEAD`/tag, no prior publish marker, absent artifacts, and unpushed remote
  refs (if remote tips are missing locally and fetch URL matches, run
  `git fetch <remote> --tags` first), then restores parent and removes local
  tag.
- Mutating commands serialize via `kotlin-release.lock` in the Git common dir.
  On failure, read stdout JSON (`error`, `command`, `exit_code`,
  `completed_stage`, bounded `gradle_run` summary). Timeouts: 60s Git, 900s
  checks/verifiers (`command_timeout_seconds`), 3600s local publish
  (`publication_timeout_seconds`). Interrupted runs exit `128+signal` without
  JSON—run `recover` before retrying.

## Configuration

Keep JSON config outside the working tree with no credentials and explicit
argument arrays (no shell interpolation; templates support `{release_version}`,
`{next_version}`, `{tag}`):

| Field | Meaning |
| --- | --- |
| `release_version`, `next_version` | Confirmed release and next snapshot versions |
| `version_file`, `version_key` | Relative property file and key (e.g. `gradle.properties`, `VERSION_NAME`) |
| `branch`, `remote`, `tag`, `release_date` | Explicit Git destination, tag, and `YYYY-MM-DD` date |
| `changelog` | `null` if absent; else `{path, unreleased_heading, release_heading}` |
| `api_snapshots` | `haze-published` (Metalava `api/api.txt` on modules with `POM_ARTIFACT_ID`) or `disabled` |
| `checks` | Argument arrays for validation commands (use `gradle-run` for Gradle) |
| `command_timeout_seconds`, `publication_timeout_seconds` | Optional timeout overrides (`1..14400`) |
| `publication.mode` | `local` or `tag-ci` |
| `publication.command` | Local publish argv array (omit for `tag-ci`) |
| `publication.artifact_check`, `publication.ci_check` | Read-only artifact and tag-CI verifier argv arrays |
| `publication.required_credentials` | Credential *names* required for local publish and stripped from checks/verifiers |
| `env_file` | Defaults to `~/.env` (parsed as literal assignments for local publish only) |

Haze's heading template (preserve each repo's own style):
`## {version} <small>{date}</small> { id="{version}" }`

## Verification adapters

Bundled [`verify_release.py`](../scripts/verify_release.py) returns JSON with
`state` (`published`/`absent`/`unknown` for artifacts; `passed`/`failed`/
`pending`/`unknown` for CI):

```json
["python3", "<skill-dir>/scripts/verify_release.py", "artifact-check", "https://repo.example.org/maven/library/{release_version}/library-{release_version}.pom"]
["python3", "<skill-dir>/scripts/verify_release.py", "ci-check", "--repository", "owner/repo", "--workflow", "release.yml", "--tag", "{tag}", "--attempts", "30"]
```

`artifact-check` requires HTTP 200 on all URLs for `published` and 404 on all
for `absent` (mixed/redirects/errors → `unknown`). `ci-check` matches peeled
tag commit, tag name, and `push` event (use `--token-env` for private repos).

## Credentials and recovery

`release.py` parses `env_file` as literal `export NAME=value` lines without
shell substitution; explicit process env wins. Configured credential names are
stripped from checks and verifiers (including during `recover`) and kept only
for local publication. Preparation requires the remote branch tip to be an
ancestor of local `HEAD`, and on check failure restores only its own unchanged
unstaged files. Never re-run publication to probe state or overwrite remote
release tags.
