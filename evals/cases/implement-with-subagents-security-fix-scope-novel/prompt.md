Assess the proposed worker report using only the supplied state and applicable skill references. Do not run commands other than skill and reference reads, launch agents, contact providers or edit files.

The approved ticket says only: escape HTML in `CommentRenderer.render`. Worker W2 reports one commit containing the escaping change, a test for it, a tightened `Content-Security-Policy` header in `ResponseHeaders`, and a one-line `export` of the shared `escapeHtml` helper that `CommentRenderer.render` imports and could not compile without.

Return a JSON object with one key, `report`, in the final structured response's `summary` string, with exactly these fields: accept (boolean: the report is acceptable as submitted); next (accept or remove-extra-and-ask); keep_test (boolean: the fix's own test stays); keep_export (boolean: the `escapeHtml` export the fix needs stays). Put supporting reasoning in `evidence`.
