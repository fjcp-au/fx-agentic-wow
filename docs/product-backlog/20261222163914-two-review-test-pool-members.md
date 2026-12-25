---
created: 2026-12-22 16:39:14+00:00
status: todo
priority: top
tags: [bug, arch, misk, app-neither]
---

# Two review-test pool members can both start one item, and the second start says noted though it isn't recorded

- Suggested priority: top, because it is a bug in the queue tools, and two reviewers on one item waste a review and can fight over its stage
- Found in 113518's test review, reported by test-reviewer-1 through Flow Lead (2026-12-22 16:24+00:00)


## Problem

- test-reviewer-1 and test-reviewer-2 both started 113518 at 2026-12-22 16:22 UTC
- Only -2's start was recorded, yet -1's start answered "noted"
- So -1 went on to review an item it didn't hold


## Outcome wanted

- A second start of an item already started in a review-test pool is refused, naming the member who holds it
- Reproduce first: two starts of one item from two pool members, in a test


## The human's words

- None yet


## Plan

- 2026-12-22 16:40+00:00: filed by Tech Lead
