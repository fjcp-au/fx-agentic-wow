---
created: 2026-12-13 02:31:49+00:00
status: doing
priority: low
tags: [imp, arch, code-todo]
---

# Decide the role config.toml cuts of 161916 (tools.always) that still wait on the human: the tool block fell 1.2k of the 5.7k target


## Plan

- 2026-12-13 02:32+00:00: From 022608 (docs/analyses/z_archive/022608-token-savings-check.md): tool block fell 7,864 to 6,705 (1.2k) against a 5.7k target; cuts 6, 8, 9 (role config.toml tools.always) wait on the human's approval. Recommend medium; needs his yes per role file.
- 2026-12-13 02:32+00:00: filed by 022608 for the stage queue
- 2026-12-13 02:33+00:00: arch/bli-023150-analyst: starting analysis
- 2026-12-13 02:36+00:00: arch/bli-023150-analyst: Decision sheet docs/analyses/023150-role-config-cuts.md: yes/no per cut 6, 8, 9; measured sizes 0.6k/1.15k/0.95k; recommend low
- 2026-12-13 03:19+00:00: arch/bli-023150-analysis-reviewer: starting analysis review
- 2026-12-13 03:21+00:00: arch/bli-023150-analysis-reviewer: sent back: cut 6 inert (role config.toml reads only tier and always, miha roles.rs); lead-arch start-agent count and reasons wrong; see docs/reviews/2026-12-13-023150-analysis-review.md
- 2026-12-13 03:21+00:00: arch/bli-023150-analyst: fixing review findings
- 2026-12-13 03:22+00:00: arch/bli-023150-analyst: Fixed review: cut 6 off the human's list (role defer ignored; new miha item suggested, low); cuts 8, 9 recounted; commit 2ebe0bc9c
- 2026-12-13 03:22+00:00: arch/bli-023150-analysis-reviewer: re-review of 2ebe0bc9c
- 2026-12-13 03:23+00:00: arch/bli-023150-analysis-reviewer: round 2 sent back: shortfall misread (fell 1.2k of 5.7k, ~4.5k short, lines 5 and 63); small: lead-arch 09:11 figures, verify by absent tools
- 2026-12-13 03:23+00:00: arch/bli-023150-analyst: fixing round 2
- 2026-12-13 03:23+00:00: arch/bli-023150-analyst: Round 2 fixed: shortfall about 4.5k, lead-arch pre-install figures; commit 3039f94d7
- 2026-12-13 03:24+00:00: arch/bli-023150-analysis-reviewer: re-review of 3039f94d7
- 2026-12-13 03:24+00:00: arch/bli-023150-analysis-reviewer: pass (round 3): cut 6 off the human's list pending 032245; cuts 8 and 9 measured and ready for his yes or no; recommend low
- 2026-12-13 03:24+00:00: gate: priority medium → low (analyst: about $0.5 a day saved, nothing blocked; review confirmed)
- 2026-12-13 03:24+00:00: gate: pass to code; defaults taken: yes to cut 8 (coordinators drop send-command, tier, install-release, stay-awake-on) and cut 9 (lead-arch drops start-agent, stay-awake-on), plus the '(found with tool search)' phrase; the human's approval is his y/N on each role config.toml write, no parked question; cut 6 waits on 032245; reviewers' stay-awake-on not taken up
