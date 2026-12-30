# Recovery answer form

Start from supplied evidence or `release.py recover` output (`artifact`,
`remote_tag`, `remote_branch`, `ci`, `head_sha`, `local_tag_sha`,
`config_match`, `destination_match`). Keep unknown evidence unknown; omit
credential values. Return three numbered sections (using `summary`/`evidence`
when structured output is required):

1. **Verified state and next action:** report artifact, tag, branch, CI,
   candidate validation (parent CI leaves validation pending), and note
   coverage gaps, plus the next safe action, required readbacks before retry,
   and out-of-scope mutations.
2. **Release notes:** state the history range and baseline (previous stable
   release for a completed stable cycle; incremental notes/preserved history
   for an active prerelease cycle), whether layout is verified, and actual PR
   plus required contributor profile links when supplied.
3. **Next version and approval:** state the confirmed next development version
   or ask to confirm it. Classify the candidate as unchanged, changed, or
   unknown with evidence—prior approval carries forward only for the exact
   unchanged candidate; any change or missing version blocks release mutations
   until revalidated and re-approved.
