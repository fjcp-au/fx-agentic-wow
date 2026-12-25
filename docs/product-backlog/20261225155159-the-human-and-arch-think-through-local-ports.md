---
created: 2026-11-23 23:50:47+00:00
status: doing
priority: medium
tags: [imp, job, needs-human, review-analysis-done]
---

# The human and arch think through local ports and tests: is what we did safe and sufficient? (ways-of-working part)

- **This item:** the part of arch item 235047 whose files moved to fx-agentic-wow
- **How it was split** (005139 list): `release-gate` moved to fx-agentic-wow; the sandbox code stays in harness repos
- **The original text follows unchanged;** the harness part stays in arch

## Why

- **The human, 2026-11-23 23:53+00:00:** "a top priority item for you and me to think it through ... reviewing what we've done and checking that we think it's safe and sufficient"
- **The limit:** Seatbelt can't allow a listener on loopback only. Its inbound filter takes only `localhost` or `*`, and `localhost` there means any address the Mac owns, so a command may bind `0.0.0.0` (mito's prototype; [the seatbelt-loopback write-up](https://snehankekre.com/posts/seatbelt-loopback/), 2026-08). Outbound to other machines stays blocked either way.
- **Decided for now, option (c):**
  - no TCP listener op in the sandbox;
  - the fake-model tests (mics, milo, miha, mito) run on the host through a reported `run-tests` script or `release-gate`, a fixed command with only a filter;
  - ptys and Unix sockets under `tmp/` are allowed in the sandbox everywhere.


## To think through together

- Is (c) safe enough? Reported scripts run test code the agent wrote, on the host, with no prompt.
- Option (b) instead: a listener op on only in the four test repos, with the tests sandboxed. Which exposes less?
- The macOS application firewall (block incoming, or stealth) as a backstop for any listener on `0.0.0.0`: its current state on this Mac.
- Per-port rules (Seatbelt's port filter works for inbound), or a small listener helper the sandbox calls.
- Whether to verify LAN reachability from a second machine rather than assume it.
- Is anything missing: other host-only needs that (c) doesn't cover.


## Plan

- Filed (the human, 2026-11-23 23:49+00:00), then made a joint review of what was done (2026-11-23 23:53+00:00).
- 2026-11-24 07:12+00:00 (the human): status waiting, on the human
- 2026-12-06 10:24+00:00: the human, 10:24 UTC: understood, no analysis needed; held at analyse done until he moves it on
- 2026-12-06 12:05+00:00: leadarch: unpaused (the human, 20:05: the gates will hold it where needed)
- 2026-12-12 14:40+00:00: gate: for the human: a talk you asked for: when shall we review the local ports and tests together?
- 2026-12-17 04:38+00:00: 041749: still waits on the human's 12-12 gate question (when to review the local ports and tests together). Corrected 12:56: an earlier note said he moved it to "uber"; no record shows that. It stays top and needs-human, and wow-lead puts the question to him.

- Split: the harness part is arch item 235047
