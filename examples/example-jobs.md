# Example scheduled jobs (all fictional)

These illustrate classification and snippet composition. Names, pools,
and thresholds are invented — adapt them in your own config. Nothing
here refers to a real user, account, or task. For deferrable B2 work,
configure a matching pool, set `deferrable` to true, choose an eligible
`task_type` and schedule a separate recovery worker. Any L3 event also
requires an allowlisted B2 job and an explicit event mapping.

## 1. Software version watch — B1

- **Schedule:** daily 09:00 local. **Class:** B1.
- **Job:** check whether ExampleDB published a new release; summarize
  changelog highlights. Silent when nothing changed.
- **Delegation:** only if a major release with breaking changes
  appears → medium-effort upgrade-impact assessment.
- **Snippets appended:** `delegation-b1` + `quota-guard`.

## 2. Price monitoring — B2, pool `deals`

- **Schedule:** every 6 hours. **Class:** B2, pool `deals`, cap 8/month.
- **Job:** watch a fictional wishlist item's price across two stores;
  alert below a threshold price.
- **Delegation:** threshold crossed → report the price first, then a
  high-effort "genuinely good deal vs. inflated list price" analysis.
  Routine price wiggles never delegate.
- **Snippets appended:** `delegation-b2` + `quota-guard` +
  `deferred-recovery` (analysis is deferrable; the alert is not).

## 3. Technology news digest — B1

- **Schedule:** daily 10:00 local. **Class:** B1.
- **Job:** compile a short digest from public feeds; omit sections
  with nothing substantive.
- **Delegation:** only when a story needs real judgment (e.g.
  contradictory reporting on a major outage) → medium analysis.
  Low quota → digest ships without analysis; B1 is not deferrable.
- **Snippets appended:** `delegation-b1` + `quota-guard`.

## 4. Travel planning research — B2, pool `travel`

- **Schedule:** twice daily. **Class:** B2, pool `travel`, cap 5/month.
- **Job:** watch for award-seat openings on a fictional route
  (Springfield → Riverton) for a planned trip window.
- **Delegation:** opening found → alert immediately, then high-effort
  routing trade-off analysis (layovers, positioning cost, points vs
  cash). xhigh reserved for a same-day expiring option.
- **Snippets appended:** `delegation-b2` + `quota-guard` +
  `deferred-recovery`.

## 5. Reminder / status poll — B0

- **Schedule:** weekly. **Class:** B0 (never delegates).
- **Job:** remind about a fictional subscription renewal; check a
  service status page. Pure check + notify.
- **Delegation:** none, ever. No snippet needed; classification alone
  is recorded in config so the budget engine can reject accidental
  delegation attempts.

## 6. Shared-memory sync — Full preset only

- **Schedule:** 4×/day (00/06/12/18 local, configurable).
- **Job:** one batched sync round per the shared-memory skill.
- **Snippets appended:** `memory-sync` with its own memory-sync quota check.
