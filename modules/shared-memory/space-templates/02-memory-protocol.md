<!-- Blank template for the protocol page stored inside the Space.
     This page is the authoritative protocol once instantiated; fill in
     the bracketed decisions for your deployment and keep it current. -->

# Memory Protocol

Protocol version: [e.g. 1.0] · Last updated: [YYYY-MM-DD]

## Records

- Each record: fixed key (e.g. `prefs.language.primary`), current value,
  status ([active / superseded / tombstone]), source, update timestamp
  (with timezone).
- One current record per key. Search before adding a new key; check for
  duplicates after writing.
- Key naming: [your convention, e.g. dot-separated, lowercase,
  topic-first]. Never reuse a retired key for a different meaning.

## Writing

- Re-read the target block immediately before writing. Apply a guarded
  edit: conditional update with the latest `block_id` + `expected_hash`
  so concurrent changes reject instead of being overwritten.
- Idempotent: if the value is already identical, skip the write.
- Change only the target fields. Never rewrite a whole page.
- Read back after every write; confirm the new value and that neighbor
  fields are intact.
- Multi-block changes: verify each receipt; retry only uncommitted
  items. Unknown submission result → read back first, never blind-retry.

## Conflicts and recency

- Explicit current correction from the user wins over any stored value.
- Confirmed record > assistant memory summary. Judge newness by the
  date the fact occurred, not copy time. Old snapshots never overwrite
  newer facts.
- Unresolvable conflict: preserve both, report, do not guess.

## Sync model

- Daily conversation uses native memory + local cache + pending queue;
  no remote call just to query or update memory.
- New facts queue locally (base version, key, source, time, deletion
  flag) and push at sync: scheduled [default 4×/day, times: ___] or on
  explicit request. Manual sync does not shift the schedule.
- One sync at a time, batched. Failed sync keeps the queue. Scheduled
  sync silent on success; failures/conflicts reported.

## Boundaries

- Sensitive topics: [off / opted-in topics listed here]. Read sensitive
  pages only for tasks that need them.
- Never store: passwords, tokens, cookies; full card numbers/expiry/
  security codes; document or receipt numbers; scans.
- Health: label self-reported vs clinically confirmed.
  Income: label currency, period, tax basis.
- Forget request: remove content, leave a tombstone with none of the
  original value; state separately what happens to other copies.
- Pause writes if permissions changed, page IDs mismatch local config,
  or links point outside this Space.
