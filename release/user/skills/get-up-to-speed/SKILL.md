---
name: get-up-to-speed
description: "Use when asked to get up to speed, onboard or give an overview of a codebase."
---


# 'Get up to speed' skill

**Use when** the user says "get up to speed", "onboard me" or "give me an overview of this codebase". A comprehensive onboarding process for understanding a codebase.


## When to use

- User explicitly says "get up to speed"
- User says "onboard me" or "give me an overview of this codebase"
- Not for every session start in a repository: use it only when asked


## Procedure

Follow these steps in order:

1. **Review the agent instructions**
   - The instruction files (user-level and microspace `AGENTS.md`, `rules/*.md`) and `MEMORY.md` are already in the system prompt; reread them with this codebase in mind
   - Read `$(microspace-config)/config.toml` (the sandbox rules) and any curated scripts in `$(microspace-config)/safe-scripts/`, `unsafe-scripts/` and `reported-scripts/`
   - Note the coding standards and conventions they set

2. **Read all designs in this project**
   - Start with `$/README.md`, then the design documents in `$/docs/` (often `functional-design.md` and `technical-design.md`)
   - If the project has a backlog (`backlog/`, `product-backlog/` or `pbl/`), skim its index for work in flight
   - Understand system components and their relationships

3. **Read the code**
   - List every tracked file (`git ls-files`), and skim `git log --oneline -20` for recent direction
   - Read the entry points and key modules with `read-file`; use `rg` (ripgrep) via `run-shell` to trace usages and data flow across files
   - Find how the tests run, and read the last results you can find (CI logs, a release gate's report); run no full suite (the macrospace's rules on heavy runs apply)

4. **Briefly confirm your understanding**
   - Give a concise summary of:
     - Project purpose
     - Key architectural decisions
     - Main components and their roles
     - Coding conventions in use
     - How the tests run and their last known result, and anything that looked stale or inconsistent between docs and code
