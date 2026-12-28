<!-- Blank template. FICTIONAL values only, for verifying sync,
     idempotency, and guarded-edit behavior. Never treat anything on
     this page as user data; never store it into native memory. -->

# Sync Test (fictional values only)

| Key | Value | Status | Source | Updated |
|---|---|---|---|---|
| test.sync.counter | 0 | active | test | [YYYY-MM-DD] |
| test.sync.marker | [random word you choose] | active | test | [YYYY-MM-DD] |
| test.concurrency.value | initial | active | test | [YYYY-MM-DD] |

## Test procedures

1. **Cross-session read:** write `test.sync.marker` from one assistant;
   confirm the other assistant reads the same value in a fresh session.
2. **Idempotency:** sync again with no changes; confirm no write occurs
   and no duplicate record appears.
3. **Guarded edit / concurrency:** base an edit on a stale
   `expected_hash` for `test.concurrency.value`; confirm the write is
   rejected rather than overwriting. (Unverified in the reference
   deployment — record your actual result here.)
4. **Pending queue:** queue a change to `test.sync.counter` locally,
   confirm daily reads see it before sync, then sync and confirm the
   remote value and read-back match.

Record results with dates below; keep values fictional.

- [ ] Cross-session read — date/result:
- [ ] Idempotency — date/result:
- [ ] Guarded-edit rejection — date/result:
- [ ] Pending queue round-trip — date/result:
