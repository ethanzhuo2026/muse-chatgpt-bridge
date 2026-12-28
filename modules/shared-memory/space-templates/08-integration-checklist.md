<!-- Blank template. Work top to bottom; do not enable scheduled sync
     until every box above it passes. -->

# Integration Checklist

## Prerequisites

- [ ] Codex CLI installed standalone at a pinned version; `--version` verified
- [ ] Logged in via `codex login` (done by the user; no credential handling by tools)
- [ ] quota-manager installed and a quota status check succeeds
- [ ] codex-advisor installed; one trivial delegation round-trip works
- [ ] ChatGPT Space feature available on this account (verify, don't assume)

## Space setup

- [ ] Space created manually; index page created from template 01
- [ ] Protocol page created from template 02, bracketed decisions filled in
- [ ] Topic pages created from templates 03–05 and linked from the index
- [ ] Sensitive-topics page (06) created ONLY if explicitly opted in
- [ ] Test page (07) created with fictional values
- [ ] Page IDs recorded in local config only (never in a repository)

## Local state

- [ ] Cache directory created (snapshots, manifest, pending queue, last-sync)
- [ ] Cache/state directories git-ignored and excluded from any sharing
- [ ] Initial pull completed; manifest key inventory matches the pages

## Acceptance (in order)

- [ ] Discovery: root page links resolve to the configured page IDs
- [ ] Read: a known test value is read back correctly
- [ ] Write + read-back: a test value change is verified after writing
- [ ] Idempotency: re-sync with no changes performs no write
- [ ] Cross-session: the other assistant reads the same new test value
- [ ] Guarded-edit rejection verified before unattended writes (untested means supervised only)
- [ ] First real correction: key uniqueness checked; both assistants
      read the same new value — only then claim sync works end-to-end
- [ ] `--approve-for-me` consent given explicitly (see docs/SECURITY.md)
      before any unattended write is enabled
- [ ] Scheduled sync enabled last (default 4×/day), failure reporting on
