---
created: 2026-12-26 03:05:58+00:00
status: done
priority: none
tags: [job, wow]
---

# Move the tool repos into the fx-agentic macrospace


## Why

- The move of the ways of working into their own macrospace (arch's 094500) planned it: "The tools that let the human work agentically move into fx-agentic too, each in its own folder"
- 094500 closed on 2026-12-25 with this part not done
- The human, 2026-12-26 03:04+00:00: yes to filing it and carrying it out


## What

- **The repos:**
  - `fx-pbl-tools`, `fx-rss-tools`, from `~/Development/fx-apps/`
  - `fx-dictate`, `homebrew-public`, from `~/Development/fx-gui/`
  - `fx-html-tools`, `fx-image-tools`, `fx-markdown-tools`, from `~/Development/fx-cli/`
  - `fx-lib-grid`, `fx-lib-svg`, from `~/Development/fx-visuals/`, which is then empty and archived
- **On GitHub:** each private `fjcp-dev` repo is transferred to `fjcp-au`, still private; `homebrew-public` is there already
- **On disk:** each folder moves to `~/Development/fx-agentic/<name>/`, with its `.microspace/`, agents and uncommitted work, and its `origin` is set to the new URL
- **fx-lib-grid's** dependency URL for `fx-lib-svg` changes to `fjcp-au`
- **Their backlogs** stay where they are: each repo keeps its own (the human, 2026-12-26 03:09+00:00)


## Plan

- 2026-12-26 03:05+00:00: filed by wow/lead; checked first: no agent or process runs in any of them, the installed tools are copies (uv), and the human's account is admin on both organisations
- 2026-12-26 03:20+00:00: done by wow/lead: the 8 `fjcp-dev` repos transferred to `fjcp-au`, still private; the 9 folders moved, each `origin` set to the new URL; fx-lib-grid's `fx-lib-svg` URL changed and pushed; `homebrew-public` fast-forwarded; `fx-visuals` archived empty; the macrospace's AGENTS.md now says each microspace keeps its own backlog
