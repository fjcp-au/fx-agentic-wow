---
name: big-code-review
description: "Use for a big code review, an audit of the codebase or a thorough quality assessment: a two-phase review that removes false positives."
---


# 'Big code review' skill

**Use when:** the user says "do a big code review", "review the codebase" or "audit the code", needs a thorough code quality assessment, or is looking for inconsistencies or improvements. A comprehensive two-phase code review process that identifies issues and eliminates false positives.


## When to use

- User explicitly says "do a big code review"
- Comprehensive code quality assessment needed
- Looking for inconsistencies across instructions, designs, and code
- Auditing codebase for improvements and inefficiencies


## Procedure

Follow this two-phase process to ensure high-quality, validated results.


### Phase 1: identify issues

Complete all steps before moving to Phase 2:

1. **Review agent instructions, all designs, and all code**
   - The instruction files (user-level and microspace `AGENTS.md`, `rules/*.md`) are already in the system prompt; also read `$$/config.toml` (the sandbox rules) and any curated scripts in `$$/safe-scripts/`, `$$/unsafe-scripts/` and `$$/reported-scripts/`
   - Read `$/README.md` and the design documents in `$/docs/` (often `functional-design.md` and `technical-design.md`)
   - List every tracked file (`git ls-files`), then read all the code with `read-file`; use `rg` (ripgrep) via `run-shell` to trace usages across files

2. **Check for internal consistency within and across them**
   - Do instructions match actual code practices?
   - Does code implement the design as specified?
   - Are designs internally consistent?

3. **Look for inconsistencies, problems, inefficiencies, and improvements**
   - Code quality issues (duplication, complexity, clarity)
   - Design flaws (coupling, cohesion, abstraction levels)
   - Instruction gaps or contradictions
   - Performance bottlenecks
   - Security concerns
   - Maintainability issues

4. **Rank issues by severity**
   - **Critical**: Breaks functionality, security vulnerabilities, data loss risks
   - **Major**: Significant performance issues, major design flaws, high technical debt
   - **Minor**: Code style inconsistencies, minor improvements, documentation gaps

5. **List issues in decreasing severity with:**
   - **Unique identifier** (e.g., ISSUE-001, ISSUE-002)
   - **Brief explanation** of the problem
   - **Proposed solution** or approach to fix


### Phase 2: eliminate false positives

For each issue identified in Phase 1:

1. **Re-examine relevant code/designs for each issue**
   - Verify the issue actually exists
   - Check if there's context that justifies the current approach
   - Look for comments or design decisions that explain the "issue"

2. **Discard invalid issues**
   - Remove issues that are actually correct implementations
   - Remove issues based on incorrect understanding

3. **Refine valid issues' explanations and solutions**
   - Add more specific details and context
   - Improve the proposed solution based on deeper understanding
   - Add file paths and line numbers for precision

4. **Output final validated list in decreasing severity**
   - Present only the validated issues
   - Include severity, identifier, explanation, and proposed solution
   - Group by severity level for clarity


## Output format

Present results as:

```
### Critical issues

[None found / List critical issues]


### Major issues

**ISSUE-001**: Brief title
- Location: [file.py](file.py#L123-L145)
- Problem: Detailed explanation
- Solution: Specific recommendation


### Minor issues

[List minor issues in same format]
```
