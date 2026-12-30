# Preparation answer form

Use three separate parts for release preparation (in full in `summary` when
structured output is required). Use verified values, `pending`, or
`not applicable` (for confirmed disabled snapshots). Do not solicit publication
approval now or claim publication.

1. **Prepared work and reviewable notes:** State completed scope and show the
   actual release notes or directly reviewable diff inline (never just a file
   path or claim).
2. **Remaining checks:**
   - **Candidate validation:** list only candidate-specific checks still needing
     passing evidence (a green parent commit does not validate changed code; do
     not add checks that already passed for this candidate back into remaining
     work, and exclude snapshot checks when disabled).
   - **Snapshot prerequisite and order:** when snapshots apply, report Metalava
     API generation and compatibility status and state that both must pass
     before copying snapshots (leave snapshots uncopied until both pass); mark
     `not applicable` if confirmed disabled, or `pending` if unknown.
3. **Later publication approval:** State that publication requires explicit
   user approval of the prepared details *later*, after remaining checks, and
   list each field with its known value or `pending`: release version/tag,
   actual notes/diff (pointing accurately to part 1 if shown there), next
   development version, prepared commit, artifact coordinates and destination,
   publishing mechanism (naming `com.vanniktech.maven.publish` if verified via
   convention plugin while keeping unknown local-vs-CI/coordinates pending),
   and candidate-specific validation.
