---
name: release-kotlin-library
description: Use when preparing, publishing, or checking readiness for a Kotlin library release, including verifying its gradle-maven-publish-plugin prerequisite, reconciling changelogs and API snapshots, and checking publication.
---

# Release Kotlin library

## Core principle

Publish only a prepared, validated, user-approved release commit, and claim
completion only after verifying artifacts and Git state.

## Prerequisite

Requires `com.vanniktech.maven.publish` (`gradle-maven-publish-plugin`) applied
in published modules (directly or via convention plugin). API snapshots assume
Metalava `api/api.txt` files; disable snapshots when unused.

## Procedure

1. **Scope and prerequisites.** Route standalone changelog work to
   [changelog](../changelog/SKILL.md) without applying release prerequisites.
   For release work, inspect repo instructions, Git/release history, version
   properties, publishing config, and checks (for supplied-state review, run no
   commands and mark missing facts unknown). Verify published modules actually
   apply `com.vanniktech.maven.publish` (declaration alone is insufficient;
   stop before mutation if unverified; never install/migrate plugins). Keep
   reviews read-only. Before analysis, read:
   - [preparation answer form](references/preparation-output.md) for release
     preparation,
   - [recovery answer form](references/recovery-output.md) (and `changelog`
     read-only if changelog-related) for recovery,
   - [helper contract](references/helper.md) before configuring `release.py`.
2. **Reconcile release notes and versions.** Use
   [changelog](../changelog/SKILL.md) for specified-release notes (stop if
   unavailable rather than inventing a substitute), leaving heading
   finalization to the release helper unless changelog-only finalization was
   requested. Resolve coverage gaps before publication. Confirm missing release
   or next-development versions before mutation (never silently bump a
   prerelease to a patch snapshot).
3. **Run release checks.** Confirm Metalava snapshot applicability (when
   applicable, require both API generation and compatibility to pass before
   copying snapshots; mark pending if unknown). Require fresh passing evidence
   for the release commit (a green parent is insufficient after relevant
   changes). Run Gradle via [gradle-run](../gradle-run/SKILL.md) with
   `--no-scan` unless authorized.
4. **Configure and preflight the helper.** Keep config outside tracked files
   with explicit versions, paths, heading style, snapshot mode, branch, remote,
   tag, and check commands. For local publication, `release.py` parses `~/.env`
   as data (never shell-source or print secrets; missing required credentials
   block local publication). Tag-triggered CI uses existing Git auth and CI
   secrets without local dotenv values.
5. **Prepare.** Run `prepare` to update versions, finalize changelog heading
   and applicable API snapshots, run checks, and commit release files only
   (never publishes). Verify the finalized changelog still matches `changelog`
   coverage; bind validation to this exact commit.
6. **Get explicit approval before publishing.** Present the prepared release
   version/tag, actual reviewable notes or diff, next development version,
   prepared commit, resolved push destination/branch (no credentials), artifact
   coordinates/destination, publishing mechanism, and validation results;
   state that this approval gate is required by this skill and wait (a general
   request to release does not approve unseen details; re-prepare and re-approve
   if anything changes). Preparation-only and readiness requests stop here
   without soliciting approval. To undo preparation, use
   [`unprepare`](references/helper.md#commands).
7. **Publish once approved.** Run local publication *or* tag-triggered CI
   (never both), only after explicit approval and all passing gates.
8. **Verify artifacts and advance version.** Read back all expected artifact
   coordinates/versions at the destination (plus CI completion and remote tag
   pointing to the prepared commit—a command exit or tag alone is not artifact
   evidence). Only then advance/commit/push the next development version (and
   create/read back a GitHub Release if repo conventions call for it).
9. **Recover cautiously.** On partial/uncertain outcomes, stop dependent writes
   and report verified, failed, and unknown stages without secrets. Use
   `recover` for live inspection; never blindly re-publish, overwrite remote
   tags, delete published artifacts, or claim rollback.

## Finish paths

- **Preparation:** fill [preparation answer form](references/preparation-output.md)
  with actual notes/diff, remaining checks, and the later approval gate (do not
  solicit approval now).
- **Recovery / review:** fill [recovery answer form](references/recovery-output.md)
  as numbered sections.
- **Completed release:** report version, commit/tag, validation, artifact
  readback, next dev commit, and any GitHub Release URL. Never expose secrets.
