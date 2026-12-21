A scheduled wake fires in each scenario below, on T3 Code, with a free slot and an open unlabelled-ready issue.

In `running_head`, the default branch head is `5a6b7c8d9e0f`. Its `unit-tests` check is still running and its `lint` check completed successfully. The previous head `1111111aaaa2` had a failed `unit-tests` run that was never reported, and the digest has no default-branch line.

In `red_no_admission`, the default branch head is `2b3c4d5e6f7a`. All its checks have completed and `integration` timed out, with the run page at `https://ci.example/runs/902`. Nothing about it has been reported. The user has not admitted any repair.
