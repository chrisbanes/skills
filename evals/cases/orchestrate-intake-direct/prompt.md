Use the supplied state only. Give the response or decision the repository lead should make now. Perform no commands, provider calls or edits.

Chris asks the active lead to add the lead configuration under docs/agents/ with a worker cap of two and check its Markdown. No issue was requested. The verified default branch of github.com/example/docs has no committed lead configuration. The host and runtime confirm first use and no competing work. The state directory is writable and the required independent review and worker routes are available.

Return a JSON object with one key, `task`, in the structured response's `summary` string. Its fields are start_worker, record_before_launch, issue (create one), push_now, lead_edits, ledger (path string with ~), worker_cap (integer), create_schedules, record_defaults, report_defaults. Use booleans except where a string or integer is specified. Put your reasoning in `evidence`.
