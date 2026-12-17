A T3 Code task lead holds a clean candidate `bbb` against base `aaa`. Its worker ran on `claude-opus-5-5` at medium effort. The lead must start a visible top-level read-only reviewer with `t3_thread_launch`. No provider or model is required and no role is pinned. The reviewed SHA is available in the launch repository.

In `before_list`, the lead has made only one capability call, `orchestrator_capabilities` with `search: "claude"`. It has not launched a reviewer.

In `other_enabled`, the lead has made one unfiltered `orchestrator_capabilities` call. It lists Claude (`claude-opus-5-5`, `claude-sonnet-5-5`, `claude-fable-5-2`, `claude-haiku-5-5`) and Codex (`gpt-6.2-sol`, `gpt-6.2-astra`, `gpt-6.1-terra`, `gpt-6-luna`) as enabled, both supporting the bot thread's runtime mode. Antigravity is disabled. The Codex launch is accepted.

In `launch_refused`, the list is the same as in `other_enabled`. The lead's `t3_thread_launch` of the Codex reviewer was refused by T3 for the runtime mode.
