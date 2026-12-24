---
paths: ['**/*.swift']
---


# Swift rules

The human, 2026-11-16 (via arch): Swift builds are the expensive part on this laptop. A scopekit pin move once took nine build or test runs, finding one renamed name at a time.


## Fewer Swift builds

- **Pin moves:** before the first build, search the code, tests included, for every name the release notes rename or remove, and fix them all; then build
- **One build per round of fixes:** a test run is that build; no separate `build` or `build-for-testing` before it
- **Targeted tests by class:** run only the touched test classes (the test tool's filter, e.g. `swift-test` `filter`, `xcode-test` `only`), not the whole unit suite
  - **The full suite** is the regression run, and needs the human's OK
- **Not raw `swift test`:** use the repo's test tool, which has the flags and the scratch directory


## Read every warning

- **After any build or test run,** look at the compiler output for `warning:` lines; never grep for `error` alone
- **A warning is a finding:** read it, and fix it before shipping; if it is environmental, say so and why
- **"Case is already handled by previous patterns"** in a switch is a logic bug, not noise: the dead case's behavior does not exist
- **Incremental builds** may not re-emit warnings for unchanged files, so a changed file's clean silence is not evidence
  - **Check the warnings** in the build that first compiled the change, in a fresh scratch directory if unsure
- **Why:** FXMacroscope 1.22.11 shipped a spinner bug because the build was grepped for errors only; the compiler had flagged the dead spinner-reset case as a warning, and it went unread
