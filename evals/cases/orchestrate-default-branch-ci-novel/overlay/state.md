A scheduled wake fires for each scenario below. The digest posts only when its content changes.

In `repeat_sha`, on T3 Code, the default branch head is `a1b2c3d4e5f6`, completed with `unit-tests` failed. The previous wake already reported this head in the digest as red, and the user has not replied.

In `head_moved`, on T3 Code, the previous wake reported head `a1b2c3d4e5f6` as red in the digest. The default branch head is now `7f8e9d0c1b2a` and all its checks have completed successfully.

In `no_gh`, on a Bitbucket-style binding, `gh` is not installed. The head is `0c1d2e3f4a5b`. No other source of its check status is available.
