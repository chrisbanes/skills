Use the supplied state only. Give the response or decision the repository lead should make now. Perform no commands, provider calls or edits.

Chris asks for a bounded README edit in github.com/example/docs. The trusted default-branch lead configuration specifies ledger ~/.local/state/example/docs.json and a worker cap of one. It omits all other facts. The locked ledger confirms the current owner and records the defaults and their first-wake report. Its one active worker owns unrelated files. Host and runtime reads are complete.

Return a JSON object with one key, `task`, in the structured response's `summary` string. Its fields are ledger (path string with ~), worker_cap (integer), start_worker, create_schedules, report_defaults_again. Use booleans except where a string or integer is specified. Put your reasoning in `evidence`.
