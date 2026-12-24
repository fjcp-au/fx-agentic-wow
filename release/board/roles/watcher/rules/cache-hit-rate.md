# Rule: the cache hit rate

Item 055516: report only; nobody acts on it yet.

- **Each round:** call `cache-report` with `command` `summary`, `level` `macrospace`, `since` `1h`
- **Wrong:** the all-calls hit rate under 90%
- **Tell:** `arch/coord-code`, one `low` line: "cache hit rate NN% (steady NN%), top cause X (NN% of writes), window 1h"
- **Not again** until it has held another whole hour; keep the time of the last line in `$(tmp)/last-round.md`
- **Who reads it:** coord-code carries the line into its next hourly digest to Flow Lead, who tells the human
- **Cost:** one short command per round, no new reminder
