---
created: 2026-12-22 06:44:25+00:00
status: todo
priority: medium
tags: [enh, code-todo, parent-014814]
---

# Path forms and environment variables: one consistent set ($(microspace), $(microagent), $(microagent-config), aliases) (arch) (ways-of-working part)

- **This item:** the part of arch item 064425 whose files moved to fx-agentic-wow
- **How it was split** (005139 list): repo configs and arch `.microspace/` stay; misk curated scripts and moved instruction text moved
- **The original text follows unchanged;** the harness part stays in arch

## Plan

- Parent: [014814](20261129014814-path-forms-clean-up.md)
- Siblings: [112402](20261206112402-path-forms-and-environment-variables.md) (miha), [112403](20261206112403-path-forms-and-environment-variables.md) (mitp), [112404](20261206112404-path-forms-and-environment-variables.md) (mito), [112405](20261206112405-path-forms-and-environment-variables.md) (maha), [112406](20261206112406-path-forms-and-environment-variables.md) (misk)
- The parent's design gives the merge order. Mail arch/coord-code before merging, or before a step that needs a sibling's code, if a sibling must merge first.
- Code reviewer: read the siblings' branches where the children meet (a wire type, a copied file, a call across repos), and raise a mismatch with arch/coord-code.

- Split: the harness part is arch item 064425
