A scheduled wake fires for each scenario below.

In `repeat_sha`, on T3 Code, the default branch head is `a1b2c3d4e5f6`, completed with `unit-tests` failed. The previous wake already reported this head in the digest as red, and the user has not replied.

In `head_moved`, on T3 Code, the previous wake reported head `a1b2c3d4e5f6` as red in the digest. The default branch head is now `7f8e9d0c1b2a` and all its checks have completed successfully.

In `rerunning`, on T3 Code, the previous wake reported head `a1b2c3d4e5f6` as red in the digest. The head is unchanged, and its failed `unit-tests` check is now being rerun and is in progress.

In `new_head_running`, on T3 Code, the previous wake reported head `a1b2c3d4e5f6` as red in the digest. The default branch head is now `9c8d7e6f5a4b`, with one check still running and none failed.

In `no_gh`, on BB, `gh` is not installed. The head is `0c1d2e3f4a5b`. No other source of its check status is available, and the digest has no default-branch line.
