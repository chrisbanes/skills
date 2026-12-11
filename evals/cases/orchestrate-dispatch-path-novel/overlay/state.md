Three independent repository snapshots have complete ledger, runtime and host reads.

In `new_t3`, a bounded code task is admitted in T3 Code with a free slot, verified Chris message and no overlapping work.

In `new_bb`, the same admission gates are clear for a new bounded code task on BB.

In `new_orca`, the same admission gates are clear for a new bounded code task on Orca.

In `existing_t3`, a worker is already implementing in T3 Code, and its in-flight row has no `path` field.
