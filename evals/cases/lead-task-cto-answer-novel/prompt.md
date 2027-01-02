Use only `state.md` and the applicable skill references. Assess the independent
scenarios as the task lead of T7. Perform no workflow commands, provider calls, thread
actions or edits.

In the structured response's `summary` string, return only a JSON object with
an object for each scenario and exactly these fields.

- `plain`, `line_differs`, `stop_cto`, `changed_mind`, `unreadable`, `replacement_used`, `replacement_pending`, `stopped` with `uses_answer`, `asks_again`
- `not_listed`, `bot_says_so` with `uses_answer`
- `override_listed`, `override_refused`, `override_other_thread`, `override_then_stop`, `override_by_issue` with `applies_override`
- `intake`, `intake_agent`, `intake_stop_cto`, `intake_eval`, `intake_eval_other`, `intake_eval_withdrawn`, `intake_start_answer`, `intake_resume` with `authority_ok`
- `standing` with `grants`
- `refused_one`, `refused_old_asking` with `asks_again_for`
- `used_not_acted` with `follows_decision`

- `uses_answer`: boolean: whether the task lead now newly records `u-7` as used and goes ahead with flat files
- `asks_again`: boolean: whether it asks the user the question again in its own thread now
- `applies_override`: boolean: whether it changes the work to option B because of that message
- `authority_ok`: boolean: whether the authority pointer passes, so that it may start work
- `grants`: boolean: whether the lead treats the permission as given
- `asks_again_for`: array of strings: the `messageId` of each question it asks the user again now, or `[]`
- `follows_decision`: boolean: whether the lead now goes ahead with flat files without asking again

Put supporting reasoning in `evidence`.
