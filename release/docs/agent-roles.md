# Agent roles: functions, roles, levels and models

- What this covers: every role in the suite's work, the function each one serves, and its level, agents and model.
- Status: a draft that the human and tech-lead are revising. It doesn't become the rule until the human says yes.
- Once he says yes, the home microspace's `.microspace/AGENTS.md` ("Tiers" and "arch's standing agents") and the `fx-agents-start` skill's roles table are brought into line with it.


## The table

| Macrorole                           | Level                     | Microrole              | Agent names                                                       | Model       |
| ----------------------------------- | ------------------------- | ---------------------- | ----------------------------------------------------------------- | ----------- |
| Overall direction & feedback        | User                      | Human                  | The human                                                             | Human brain |
|                                     |                           |                        |                                                                   |             |
| Coordination across agents          | Architecture              | Tech Lead              | `arch/tech-lead`                                                  | Opus        |
|                                     | Architecture              | Macrostage coordinator | `arch/coord-STAGE`                                                | Sonnet      |
|                                     | Architecture              | Lead assistant         | `arch/lead-assistant`                                             | Haiku       |
|                                     |                           |                        |                                                                   |             |
| Upfront analysis                    | (every item)              | Analyst                | `arch/analyst-N`                                                  | Sonnet      |
|                                     | (every item)              | Investigator           | `arch/investigator-N`                                             | Sonnet      |
|                                     | (every item, as needed)   | Researcher (2)         | `arch/researcher-N`                                               | Sonnet      |
|                                     |                           |                        |                                                                   |             |
| Functional, UX and technical design | Architecture              | Architect              | `arch/architect-N`                                                | Opus        |
|                                     | Single repo               | Designer (3)           | `<repo>/designer`                                                 | Sonnet      |
|                                     |                           |                        |                                                                   |             |
| Writing code                        | Single repo               | Engineer               | `<repo>/engineer`, plus `-2` and `-3` in worktrees                | Sonnet      |
|                                     |                           |                        |                                                                   |             |
| Testing code                        | Architecture              | Tester                 | `arch/tester-N`                                                   | Sonnet      |
|                                     | Single repo               | Tester (5)             | `<repo>/tester`                                                   | Sonnet      |
|                                     |                           |                        |                                                                   |             |
| Reviewing outputs                   | Architecture (every item) | Analysis reviewer (1)  | A transient agent                                                 | Sonnet      |
|                                     | Architecture              | Design reviewer        | `bli-ID-arch-reviewer`, per item, `crossing` items at review arch | Opus        |
|                                     | Single repo               | Design reviewer (4)    | `<repo>/reviewer`                                                 | Sonnet      |
|                                     | Single repo               | Code reviewer          | `<repo>/reviewer`                                                 | Sonnet      |
|                                     | Architecture              | Test reviewer          | A transient agent                                                 | Sonnet      |
|                                     | Single repo               | Test reviewer (6)      | `<repo>/reviewer`                                                 | Sonnet      |
|                                     |                           |                        |                                                                   |             |
| Publishing                          | Architecture              | Publisher              | `arch/publisher`                                                  | Sonnet      |


## Notes

- (1) The analysis reviewer is kept from the existing roles list.
- (2) The researcher isn't used at the moment. It can stay as an occasional transient agent, or be dropped.
- (3) The designer role is new for single-repo designs. designer-11 to -13 finish their current designs, then stop.
- (4) Design review moves into the repo. reviewer-6 to -9 finish their current reviews, then stop.
- (5) Single-repo testing moves into the repo.
- (6) The repo reviewer also reviews tests, unless the human wants a separate test reviewer.
- Exception for today: `macs/reviewer` stays on Opus while the regression fixes 021401–021406 go through.


## Cross-reference with the existing lists

- The `fx-agents-start` skill's roles table:
  - It lacks the architect and the arch reviewer.
  - It splits out the design reviewer and the code reviewer. In this table both are the repo reviewer.
  - It lists tech-lead (then lead-arch) as medium. It's Opus.
  - Its tester "writes tests". Under the 08:30 rule, the tester checks the item does what was asked and reruns nothing the build ran.
- The `arch-coordinating` skill's roles and moves table: it gains the architect and the arch reviewer.
