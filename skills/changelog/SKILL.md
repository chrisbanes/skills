---
name: changelog
description: Use when updating or reviewing Unreleased changelog entries, reconciling a changelog against Git history and issue or PR evidence, or preparing changelog notes for a specified release.
---

# Changelog

## Core principle

Keep consumer-visible notes complete and grounded in verified changes while preserving curated wording and released history.

## Procedure

1. Establish scope, changelog path, and Git state: **Unreleased maintenance** or **specified-release notes** (keep reviews read-only). Under supplied-state limits, run no discovery commands and mark unsupplied facts unknown. This skill is language- and publisher-agnostic (no Kotlin plugin, credentials, API snapshots, or release approval needed). If no changelog exists and creation was not explicitly requested, report the skip and finish; for requested creation, resolve format and history scope first.
2. Establish the comparison range from repository tags and ancestry (or supplied evidence), resolving ambiguous tags rather than picking the lexically highest:
   - **Unreleased maintenance / specified prerelease:** keep the repository's incremental baseline from the latest applicable release and keep an active prerelease cycle expanded. Unreleased needs no next development version.
   - **Specified release:** resolve a missing or ambiguous target version before editing. A **final stable release** uses the previous stable release as baseline for the entire cycle (or repository start for a first stable release), not just the latest RC delta.
3. Reconcile existing notes against complete in-scope history, diffs, and issue/PR evidence. Preserve accurate curated wording; add missing consumer-visible changes, fix inaccuracies, include breaking changes and migration guidance, and omit internal-only changes. Attach each citation and credit only to an entry describing that change (give uncovered changes their own entry). Resolve uncertain coverage or report the specific gap rather than inventing claims or declaring completeness.
4. For a **final stable release**, reconcile the whole cycle before editing:
   - Build a temporary coverage ledger (outside tracked files) with one row per supplied or discoverable change since the previous stable release—including changes after the latest prerelease—recording its source and whether it survives as final consumer-visible behavior, was superseded, or is internal-only.
   - Draft the stable summary from every surviving row in final-behavior wording **outside** prerelease history, deduplicated with breaking changes and migration guidance; a preserved alpha/beta/RC note does not satisfy stable-summary coverage.
   - Group that cycle's original prerelease entries beneath the stable summary in a `<details>` block with `<summary>Prerelease history</summary>` when collapsible HTML is supported (otherwise retain them expanded). Move them as one block without reordering, preserving headings, anchors, dates, and full text with blank lines around the enclosed Markdown. Leave older stable releases outside the block, and never replace original prerelease notes with release-page links.
   - Cross-check the edited stable summary against every surviving ledger row and the grouped history against its original order and text; resolve misses or report the exact gap.
5. Verify links and attribution. Link PR-supported changes to canonical pull URLs (`[#123](https://github.com/OWNER/REPO/pull/123)`) and matching issues with explicit Markdown URLs (never bare numbers). For verified non-maintainer PR authors, link their verified name or username to their GitHub profile; maintainers need no credit. Establish authorship from the PR and maintainer status from repo evidence, querying a provider only when facts are missing and authorized. Report unverifiable URLs, authorship, maintainer status, or missing profile URLs rather than inventing them.
6. Apply only authorized changelog edits. Keep Unreleased under its existing heading. For specified releases, preserve heading, date, and anchor conventions and finalize the heading only when requested (when called by `release-kotlin-library`, leave heading finalization to its release helper unless changelog-only finalization is requested). Leave Git mutations, version files, snapshots, and publication to the caller.
7. Inspect the actual diff against reviewed changes, check citation placement and preserved history, and run `git diff --check` (plus any required repo doc validator) when permitted; report unavailable validation.

## Finish gate

Show the actual notes or reviewable diff, comparison baseline and reviewed scope, validation run, and unresolved gaps. For read-only reviews, show findings or proposed notes without claiming edits; for a missing changelog, report the skip; for a final release, verify every surviving ledger row appears in the stable summary and prerelease history remains intact. Hand results to the calling release workflow when applicable.
