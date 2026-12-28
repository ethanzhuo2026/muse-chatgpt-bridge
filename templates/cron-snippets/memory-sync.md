<!-- muse-chatgpt-bridge:cron-begin type=memory-sync -->
## Shared-memory sync (Experimental; Full preset only)

Run one batched sync round (default schedule 4×/day, configurable;
manual syncs do not shift this schedule):

1. Require explicit setup and enabled shared memory. For every manual
   or scheduled sync run `quota_manager.py check --caller memory-sync`.
   On a mock result, error or denial retain pending work for the next cycle. Never
   spend Credits on sync. Keep writes supervised unless the user has
   authorized them and guarded conflict rejection has passed testing.
2. Pull the configured Space topic pages (page IDs from local config
   only). If tools are unavailable or IDs mismatch, stop, keep the
   queue, and report the failure — never switch storage services.
3. Compare baseline / local pending / remote, key by key. Push
   pending changes with guarded edits (`block_id` + `expected_hash`);
   skip values that are already identical (idempotent); read back
   every write and verify neighbor fields.
4. Refresh local cache snapshots, manifest, and last-sync timestamp;
   clear only pending items that were verified.
5. Unresolvable conflicts: keep both versions, report them. Partial
   success: retry only uncommitted items; unknown submission result
   → read back before any retry.
6. Success is silent. Failures and conflicts are reported with what
   remains queued. Sensitive pages are touched only if opted in.
   `--approve-for-me` only under the consent terms in
   docs/SECURITY.md, from the isolated working directory.

Example shape (fictional): pending holds
`prefs.units.temperature = Celsius`; sync pushes it, reads it back,
clears the queue entry, and sends no message.
<!-- muse-chatgpt-bridge:cron-end type=memory-sync -->
