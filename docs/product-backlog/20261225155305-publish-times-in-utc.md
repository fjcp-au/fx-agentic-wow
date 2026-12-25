---
created: 2026-12-25 12:22:56+00:00
status: todo
priority: high
tags: [imp, wow]
---

# Publish times only in UTC from now on


## Why

- The human, 2026-12-25 12:21+00:00: the time zones in past records can stay public as they are; for the future, local offsets in public text show where the human is, so consider publishing times only in UTC


## What to consider

- **Which text is public:** this repo's docs, backlog, queue logs and the rules it ships
- **Where local times come from:** the human's quotes as agents write them, the board's logs, `pbl new`, the shipped rules that say to write local times
- **The rule to change:** the shipped "Dates and times" rule says to write the offset in force; decide what public files say instead
- **A guard:** whether the pre-push scan should refuse a non-UTC offset in new lines
- **Past records stay as they are,** on the human's word


## Related

- 155304 covers the board and agents writing UTC, `pbl` writing `created:` in UTC, and a scan check; this item decides the rule, and 155304 may fold into it
- 155302 cleans old offsets from some public files; on the human's word above, it may close as not needed
