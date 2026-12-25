---
created: 2026-12-06 12:03:27+00:00
status: doing
priority: top
tags: [enh, ux, test-todo]
---

# Voice input and the apps should stay responsive when builds load every core (ways-of-working part)

- **This item:** the part of arch item 120327 whose files moved to fx-agentic-wow
- **How it was split** (005139 list): harness build scripts stay; macrospace AGENTS.md and build-queue moved
- **The original text follows unchanged;** the harness part stays in arch

## Description

- Voice is the human's main way of working; dictation must never turn janky, even with all eight cores busy and the Mac throttled
- Ideas to analyse:
  - run builds and test runs at background QoS (`taskpolicy -b` or `-c background`), so macOS favours the foreground apps and dictation
  - keep thermal headroom: the build queue's heat cap (113135)
  - cut the apps' own load (115118, 115119, 115727)
  - a measure of dictation latency under load, so a regression shows
- Relates to 081550 (FX Voice), and to 023034 (builds on GitHub's machines, paused), the longer-term answer
- The human's aim (20:04): FXMacroscope at the highest priority, builds lower, even if builds slow a little; the Mac becomes hard to use under heavy load, even when only slightly throttled

## The human's words

The human, 2026-12-06 12:03+00:00: "Like that's really really important because if voice is my main way of interacting with the computer, if that starts to become janky under high load, then that's gonna really, really break badly."

The human, 2026-12-06 12:04+00:00: "Ooh, I like that idea. 'Cause we do the the Mac does become pretty unusable when it's really heavily loaded, when it even starts to get just minimally thermally throttled. So actually kind of slowing down the builds a bit but keeping keeping macroscope usable would be that would be pretty cool, I agree. I mean I want to speed up the builds, but maybe that's like a GitHub thing to offload them to GitHub but in the short term while I'm doing everything on my Mac here, yeah, that'd be that'd be a pretty cool idea to play around with the priorities a bit to put macroscope at like a maximum priority in the builds at a maybe a lower a lower priority somewhat."


## Plan

- 2026-12-06 12:03+00:00: leadarch: filed at high (the human, 20:03)
- 2026-12-06 15:33+00:00: investigator-c started
- 2026-12-06 15:34+00:00: coord-analysis 23:35: handed to reviewer-3
- 2026-12-06 15:37+00:00: reviewer-3: analysis review at docs/reviews/2026-12-06-120327-analysis-review.md; F1 measurable outcome unrunnable (two size-2 claims; dictation vs keystroke measure), F2 weigh utility vs background QoS, F3 xcode-test is isos's; review: fixes asked
- 2026-12-06 15:37+00:00: coord-analysis: review asked fixes; author revising
- 2026-12-06 15:41+00:00: coord-analysis: revised; reviewer-3 re-checking
- 2026-12-06 15:42+00:00: analysis re-checked by arch/reviewer-3 at 44fb2de0bc96: F1-F3 fixed; review: passed
- 2026-12-06 15:43+00:00: coord-analysis: reviewer passed
- 2026-12-06 15:44+00:00: gate: passed to design; measure utility vs background first. Defaults taken: the lightest QoS level that meets the 20% target (accepting the slowdown it costs); hand-run builds covered by instruction first, harness enforcement later. For the design gate: the taskpolicy prefix changes the heavy build scripts, which run unsandboxed; if the design adds any new unsandboxed behaviour (or the harness enforcement), it is the human's to approve. Recommended priority: high (matches)
- 2026-12-06 15:44+00:00: high: to designer-trouble
- 2026-12-06 15:47+00:00: design written at docs/designs/2026-12-06-120327-voice-responsive-under-load-design.md: utility QoS prefix in build scripts, measure script in macs; D1 (unsandboxed prefix) is the human's; handed to reviewer
- 2026-12-06 15:48+00:00: design done; to reviewer-3
- 2026-12-06 15:49+00:00: design docs/designs/2026-12-06-120327-voice-responsive-under-load-design.md reviewed by arch/reviewer-3 (design + cogency; docs/reviews/2026-12-06-120327-design-review.md); review: fixes asked
- 2026-12-06 15:50+00:00: review asked fixes F1-F7; back to designer-trouble
- 2026-12-06 15:51+00:00: design revised for review F1-F7 (docs/reviews/2026-12-06-120327-design-review.md); back to reviewer
- 2026-12-06 15:51+00:00: revised F1-F7; re-check by reviewer-3
- 2026-12-06 15:53+00:00: design re-checked by arch/reviewer-3 (docs/reviews/2026-12-06-120327-design-review.md); review: passed, nits R1-R3; D1 is the human's
- 2026-12-06 15:53+00:00: re-check passes (reviewer-3)
- 2026-12-06 15:53+00:00: gate: for the human (D1, new unsandboxed behaviour): approve adding 'taskpolicy -c LEVEL' (priority only, no new access) to the unsandboxed build scripts of macs, scki and isos? D2 (lightest level meeting the 20% target) and D3 (no exception for builds you wait on) pass on defaults once D1 is approved
- 2026-12-06 15:56+00:00: the human 23:56: leaning yes on taskpolicy, unsure of the sandbox implications; paused for now
- 2026-12-17 14:29+00:00: the human 22:29 (via wow-lead): "120327, let's move that one forward. If we need to, we can have a discussion, but let's unblock that one." Unpaused; D1 (taskpolicy prefix in the unsandboxed build scripts, priority only) taken as approved; D2 and D3 on defaults. The design is from 12-06: check it against today's build scripts and build queue first
- Child (macs): [175814](20261217175814-voice-input-and-the-apps.md)
- Child (misk): [175815](z_archive/20261217175815-voice-input-and-the-apps.md)

- Split: the harness part is arch item 120327
