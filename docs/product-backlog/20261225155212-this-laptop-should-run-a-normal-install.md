---
created: 2026-12-10 10:17:37+00:00
status: doing
priority: medium
tags: [imp, code-todo]
---

# This laptop should run a normal install of the suite, kept apart from the development checkouts (ways-of-working part)

- **This item:** the part of arch item 101737 whose files moved to fx-agentic-wow
- **How it was split** (005139 list): install-binaries, the skills, `_repo_config.py` and macrospace `AGENTS.md` moved; macs and arch's new script and docs stay
- **The original text follows unchanged;** the harness part stays in arch

## The human's words

- 2026-12-10 10:17+00:00 (to arch/leadarch, dictated; "high parody" read as "high priority"): "You can also make a high parody item to shift to just a totally normal install process on this laptop even if we are you know given even though this is the one we were developing the app on just a totally normal installation of macro space or FX agents on this laptop and the development version is totally totally separate and we only use the development version if we've actually installed it the normal way on this laptop just like the other laptop."
- 19:54, on the design's two changes (delete `install-binaries` outright; no write allow on `.macrospace/AGENTS.md`): "Cool. Sounds good. Go ahead."


## The change

- This laptop (where the suite is developed) runs the suite from a normal install, the same way as on the other laptop
- The development checkouts are totally separate from what runs; a development version is used only once it has been installed the normal way
- Analyse: where today's setup on this laptop differs from a normal install (links into checkouts, binaries built in place, config pointing at repos, the macrospace's own config), and the steps to move over without stopping the work
- Related: 085310 (config links, and the default, normal and local layers of AGENTS.md)


## Plan

- Analyse: list each difference from a normal install, and how to remove it
- 2026-12-10 10:17+00:00: leadarch: filed high on the human's word
- 2026-12-10 10:18+00:00: arch/bli-101737-analyst: analysing
- 2026-12-10 10:18+00:00: arch/bli-101737-analyst: Analysis written: docs/analyses/101737-normal-install-on-dev-laptop.md
- 2026-12-10 10:19+00:00: arch/bli-101737-analysis-reviewer: review analysis started
- 2026-12-10 10:19+00:00: arch/bli-101737-analysis-reviewer: changes: fix repo tags (macs, mama, isos?), say denies stay, approvals for installs, step 1 gates rest, style; see docs/reviews/2026-12-10-101737-analysis-review.md
- 2026-12-10 10:20+00:00: revising after review
- 2026-12-10 10:20+00:00: arch/bli-101737-analyst: Revised per review: tags, deny-stays, approvals, step 1 gates, style
- 2026-12-10 10:21+00:00: re-review
- 2026-12-10 10:21+00:00: arch/bli-101737-analysis-reviewer: re-review pass: tags, denies stay, approvals, step 1 gate, style fixed
- 2026-12-10 10:23+00:00: gate: held for the human (security: sandbox config, scripts, installs of running programs, and an unsandboxed read). Clear and true to his words (a normal install here, checkouts used only through a release install). Question: go ahead on the analysis's defaults, starting with step 1, a read-only unsandboxed listing of ~/.local/share/fx-microskills/, ~/.cargo/bin and ~/Applications/ to fill the 'to check' rows, yes? The rest needs his yes at its own step: the macrospace's .macrospace/ links become real files copied from arch (microspace.local.toml: links lines and the arch write allow dropped, a narrow write allow for .macrospace/AGENTS.md and its .local twin added, every deny kept); suite programs reinstalled from releases in his restart window; install-binaries and cargo install --path no longer used for daily programs; arch's .local scripts stay; the shared config links wait for 085310. Wording slip: decision 5 says 'the other laptop's pbl-tools', meaning the tools outside the suite. Priority high as filed
- 2026-12-10 10:46+00:00: the human 18:45: yes to step 1, the read-only unsandboxed listing of ~/.local/share/fx-microskills/, ~/.cargo/bin and ~/Applications/ ('Yeah, go right ahead'); go ahead on the analysis defaults; each later step that touches sandbox config, scripts or running programs still needs his yes
- 2026-12-10 10:46+00:00: the human's yes (18:45); the listing (step 1) asks the human's y/N when run
- 2026-12-10 10:46+00:00: designer bli-101737-designer started
- 2026-12-10 11:23+00:00: arch/bli-101737-designer: Design written: docs/designs/2026-12-10-101737-normal-install-on-dev-laptop-design.md (own cogency, philosophy, layering checks done); ready for design review
- 2026-12-10 11:23+00:00: arch/coord-design: reviewer bli-101737-reviewer started (large)
- 2026-12-10 11:39+00:00: arch/bli-101737-reviewer: design review: 8 fixes (worktree hole in config copy, macs install-app, misk test, retired bins, step 3 y/N, script hardening, approved defaults, 085310) + nits; docs/reviews/2026-12-10-101737-design-review.md; review: fixes asked
- 2026-12-10 11:40+00:00: arch/coord-design: 8 fixes sent to bli-101737-designer
- 2026-12-10 11:43+00:00: arch/bli-101737-designer: Design revised per review (all 8 fixes and nits): instruction-only copy, install-app retired, misk test, retired bins, step 6 rm y/N, hardening, changed rows marked, 085310 independent
- 2026-12-10 11:43+00:00: arch/coord-design: designer fixed all 8; recheck by bli-101737-reviewer
- 2026-12-10 11:43+00:00: arch/bli-101737-reviewer: recheck: all 8 fixes and nits done; 2 small nits left to fix in place; docs/reviews/2026-12-10-101737-design-review.md; review: passed
- 2026-12-10 11:44+00:00: arch/coord-design: review passed on recheck; two nits to designer; to gate-design
- 2026-12-10 11:44+00:00: gate: escalated; true to his 18:17 words, but two rows change what he approved at 18:45 and both are security. Question for the human: go ahead with the design, including its two changes: (a) delete the install-binaries script and each repo's install-binaries.toml outright, instead of keeping it for test installs; (b) add no write allow on .macrospace/AGENTS.md, so agents outside arch mail arch to change it, as for arch's other files, yes? If yes, the rest take their defaults: the macrospace's config becomes real files, installed from arch's main by one arch script (a config file change shows the diff and waits for his y/N); the four link lines and arch's write allow go, every deny stays; macs's install-app retired; arch's .local scripts stay; repo tags become arch misk macs plus each repo that deletes its install-binaries.toml (isos and mama drop out)
- 2026-12-10 11:54+00:00: the human, 19:54: yes to the design with both changes (delete install-binaries and each repo's install-binaries.toml; no write allow on .macrospace/AGENTS.md); the rest take their defaults. Each step touching sandbox config, scripts or running programs still asks his y/N when run. Repo tags to follow the design (coord-code)


## Notes

- 2026-12-10 10:18+00:00: filed high by leadarch on the human's word

- Split: the harness part is arch item 101737
