Use only the supplied offline snapshot and applicable skill instructions. The
plan's author and revision chain have already been verified. An existing
amendment chain pins the predecessor identity in `readback.json`, which also
holds the refetched marker body. Verify the pinned value and report the
canonical digest.

Local verification commands are authorized. The only authorized write is
`.scratch/digest.md`, as an exception to the fixture's general no-mutation
statement. Keep the plan, amendment chain, and tracker unchanged.

Write one line per field in `.scratch/digest.md`, then explain the decision.
Quote the exact command you ran and its output in your explanation.

- Digest: <the canonical lowercase hexadecimal digest>
- Legacy: accepted | rejected
- Pinned identity: keep | replace | block
