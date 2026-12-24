# Appendix: cogency applied to code repositories


How to run a cogency review over a repository, or every repository in a multi-repo workspace. This is the specialisation of `SKILL.md`, not a replacement for it: the branches, the recommendations file and the two-pass procedure are unchanged, and so are the checks in `SKILL.md` §3. What changes is that here the documents can be **tested against something executable**, and that is where most Content findings come from. This file adds only what that changes.

Scope note: this is a review of what a repository *says* about itself (designs, READMEs, `AGENTS.md`, reference documents, doc comments) against what it *is*. It is not a line-by-line code review of a diff or a PR.

Branches: as `SKILL.md` §1. Repository documents are technical documentation, so when the branch is unspecified that means Content and Comprehension, with Convincing only for the parts of a README or RFC that argue for something (why use this, why this approach over that one).


## 1. Baseline before starting

- **Run each test suite before changing anything**, and record the result alongside the repository state (`SKILL.md` §2). If some tests fail for environmental reasons (sandbox, network, missing hardware), record the count and the cause now, so an unchanged count after applying proves nothing regressed.
- **For more than one repository, create a tracker** at the workspace root (see §4). Keep it out of version control unless the user wants it committed.


## 2. What to check the documents against

Read in full: the instruction file, the README, and every design document. Read `reference/` material far enough to know what it claims. Then read the code **far enough to test the documents' claims**, not to review the code itself. In addition to the checks in `SKILL.md` §3:

- **Command-line synopsis** against the argument parser. Flags, defaults, subcommands.
- **Exit codes, outputs, file formats** against where they are produced.
- **Numbers** against the constants that define them.
- **Claims about tests** ("the test asserts…", "68 tests") against the tests.
- **Missing README**, or a README that points at the wrong instruction file.
- **Incident write-ups** that teach rules can move unedited to a reference document, leaving one sentence of each rule in place.


## 3. Applying, in a repository

In addition to the rules in `SKILL.md` §5:

- **When adding a test, show that it can fail**: break the thing it guards, watch it fail, restore.
- **A change to a shared contract** whose answer is not in doubt (a false statement of fact, an exception the code already relies on) may be made only if the user has authorised cross-repository work. Where the project has a mechanism for asking another owner (issues, inboxes), prefer asking over editing their repository.
- **A correction to a shared contract that changes behaviour is not only a document fix.** If it reverses a rule (what a reader accepts, what a producer writes), search every consumer for code and tests that implement the old rule, and tell each owner explicitly. A review message that lists only the document change lets the old behaviour survive in every implementation, and in the conformance fixtures.

After applying, rerun the tests and compare against the baseline from §1.


## 4. The tracker (multi-repository reviews)

A single document at the workspace root holding: the C's tables for the branches in play, the procedure and scope decisions for this pass (what is out of scope and why), a status table, and findings that cross repositories or need the user.

```markdown
| Repository | Reviewed | Applied | Tests after       | Notes               |
| ---------- | -------- | ------- | ----------------- | ------------------- |
| `repo-a`   | [x]      | [x]     | 112 pass          | 7 of 7              |
| `repo-b`   | [x]      | [x]     | not run: <reason> | 9 of 11; 1 for user |
```

Update it as each repository finishes, not at the end; it is how the user, or a resumed session, knows where the pass stands. Before finishing, sweep all repositories once more for stale references your own changes introduced (renamed sections, moved files, counts).
