---
created: 2026-12-17 10:23:57+00:00
status: todo
priority: medium
tags: [imp, arch, code-todo, parent-061702]
---

# isos release-ipa and publish-iphone book no slot themselves (arch)


## Plan

- Parent: [061702](20261216061702-isos-release-scripts-no-slot.md)
- Siblings: [175732](20261217175732-isos-release-ipa-and-publish.md) (isos)
- The parent's design gives the merge order. Mail arch/coord-code before merging, or before a step that needs a sibling's code, if a sibling must merge first.
- Code reviewer: read the siblings' branches where the children meet (a wire type, a copied file, a call across repos), and raise a mismatch with arch/coord-code.
