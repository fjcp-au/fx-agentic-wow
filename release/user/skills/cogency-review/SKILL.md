---
name: cogency-review
description: "Use for a cogency review of a document (the three Cs: content, comprehension, convincingness); not for code review or line edits."
---


# Cogency review

**Use when** the user says "cogency review", "C's review", "all the Cs", "three Cs", "content review", "comprehension review" or "convincingness review". Reviews any document for cogency: checks its content, that it is comprehensible, and that it is convincing. Not for line-by-line code review of a diff or PR, nor for sentence-level editing or proofreading (use the line-edit skill for the latter).

A review of a document against one overall question, **is it cogent?**, answered through three questions, in this order: **is it true, can it be understood, and will it work on its reader?**

The output is a recommendations file and, unless the user asked for review only, those recommendations applied.

Cogency is the product of the below checks, not the average: a document that fails any branch is not cogent. A true, clear proposal nobody acts on has failed, and so has a persuasive one that is wrong.


## The first check: bullets, short sentences

The human, 2026-11-29. Run this check before every other, in every review; a document that fails it fails the review, whatever else is right.

- **Any paragraph of more than one sentence fails:** docs are bullets, each one idea
- **Any long sentence fails:** one that carries several ideas, or chains clauses with semicolons, is split into bullets
- **List each failure** as the first finding, with its location, and apply the fix first: later findings are then about text in its final shape
- **Exempt:** code blocks, tables, front matter and quoted text


## Overview

Cogency

- Content
    - Complete
    - Correct
    - Consistent

- Comprehension
    - Coherent
    - Clear
    - Concrete
    - Concise

- Convincing
    - Credible
    - Compelling
    - Considerate


### Content: is it true?

| C          | Question                          | Checked within                                             |
| ---------- | --------------------------------- | ---------------------------------------------------------- |
| Complete   | Does it say everything it has to? | Its own scope, as whatever sits above it assigns it        |
| Correct    | Is what it says true, and wise?   | Against the contracts, the code, and the evidence it cites |
| Consistent | Does it agree with itself?        | Its parts with each other, and with what it must honour    |


### Comprehension: can it be understood?

| C        | Question                                          | Failure it catches                                          |
| -------- | ------------------------------------------------- | ----------------------------------------------------------- |
| Coherent | Does it hold one line of thought, in order?       | No through-line; sections in random order                   |
| Clear    | Will the intended reader take the intended sense? | Ambiguity, jargon, tangled syntax                           |
| Concrete | Is the abstract made specific?                    | Unfalsifiable claims, no example, no number                 |
| Concise  | Could it be shorter without losing sense?         | Repetition, restated contracts, narrated history, dead text |


### Convincing: will it work on its reader?

| C           | Question                                   | Failure it catches                                                    |
| ----------- | ------------------------------------------ | --------------------------------------------------------------------- |
| Credible    | Has it earned belief?                      | Assertion without evidence; overclaiming; hedging that reads as doubt |
| Compelling  | Does the reader care, and know what to do? | No stake, no consequence, no ask                                      |
| Considerate | Does it meet this reader where they are?   | Wrong altitude, wrong vocabulary, cost or objection ignored           |


### Which branches apply

| The user asks for            | Branches                             |
| ---------------------------- | ------------------------------------ |
| "cogency review"             | all three                            |
| "content review"             | Content only                         |
| "comprehension review"       | Comprehension only                   |
| "convincing review"          | Convincing only                      |
| a review, branch unspecified | choose from the document (see below) |

An explicit request wins. When the branch is unspecified, choose by audience:

- **Technical documentation** (designs, READMEs, instruction files, schemas, reference material, doc comments): **Content and Comprehension**. Convincing does not apply; a schema is not trying to win anybody over, and grading it on stake or ask produces noise.

- **Documents written for humans to be moved by** (proposals, business cases, strategy papers, decks, memos, announcements, articles): **all three branches**. A proposal that is true and clear and still unpersuasive has failed at its job.

- Mixed artefacts (a README with a "why use this" section, an RFC with a recommendation) get all three, with Convincing applied only to the parts doing the persuading.

An explicit cogency review of technical documentation treats it as a mixed artefact: Convincing applies only to the parts that persuade, and "nothing needs changing" is the likely result for the rest. Record the branches and why in the recommendations file's header. A review of fewer than three branches is not a cogency verdict; call it by its branch name and say what was not assessed.


### Rules that hold across the whole hierarchy

- **"Nothing needs changing" is a legitimate result** for any C, given with its reason. Do not manufacture findings to fill a section.

- **Order matters.** Do not polish the prose of a claim that is false. Content findings are applied first; a Comprehension or Convincing finding on text that Content deletes is wasted.

- **Consistency includes the contracts above the document.** A document that disagrees with a schema, a house style or an architecture document it must honour is inconsistent, and that counts.

- **A restated contract is a Concise finding, not only a style one**, because the copy drifts. The fix is a citation.

- **Convincing never licenses overstatement.** If a Convincing fix would weaken Correct or Credible, the fix is wrong. Persuasion here means making a true case land, not making a weak case sound strong.

- **Signs of AI writing are findings.** Check prose against the full prose rules ([`../line-edit/references/prose-rules-full.md`](../line-edit/references/prose-rules-full.md)). Most of its signs map onto a C: inflated significance and vague attribution are Credible findings, generic claims are Concrete, padding and restated summaries are Concise.


## 2. Before starting

- **Read the project's own instructions first** (`AGENTS.md`, contributing guides, house style). They win over anything here: vocabulary, citation format, heading style, commit rules, confidentiality rules, which files may be written to.

- **Establish scope with the user only if it is genuinely unclear**: which documents, which branches, whether to apply as well as review (default: yes, unless the user asked for review only), whether to commit (default: no).

- **Name the reader and the job** before reviewing anything, in one line each: who this is for, and what it must make them know or do. Every Comprehension and Convincing finding is relative to that line. If the document itself does not make its reader and job knowable, that is the first Complete finding.

- **Note the state of what you are reviewing.** For a repository, clean or dirty, and the last commit; for a standalone document, its version or date. Findings are against that state, so say so.

- **For code repositories, see the appendix** in `references/repositories.md`: it covers running the test suite as a baseline, checking documents against the code, the tracker for multi-repository passes, and the extra care needed when a fix changes a shared contract.


## 3. Reviewing one document

Read it in full, once, before making a single finding. Then run [the first check](#the-first-check-bullets-short-sentences), then work branch by branch.


### Content

- **Test every checkable claim against its source.** Numbers, thresholds, defaults, measured figures: against the thing they describe and against every other place the same number appears. The same figure quoted three ways is a finding even when one of them is right.

- **Citations**: does the cited document still exist, does the named section still say that, and is the reference unambiguous? A bare `§3` means the citing document's own §3; if the author meant another document's, that is a Correct finding. Moves and renames leave these behind in bulk.

- **Claims about other artefacts** (other documents, other repositories, other teams' work) against those artefacts.

- **Completeness against the document's assigned scope**, not against everything one could say. A section promised in the introduction and never delivered is the clearest case.

- **Hard-coded counts** (test counts, file counts, "three options below") go stale; check them and prefer wording that cannot.


### Comprehension

- **Coherent:** state the document's spine in one sentence. If you cannot, that is the finding. Then check each section earns its place in that spine, and that the order is the one a reader needs rather than the one the author discovered.

- **Clear:** look for ambiguous referents, undefined terms on first use, sentences carrying three clauses, and passive constructions hiding who acts. Terminology used two ways for one thing (or one way for two things) is both Clear and Consistent.

- **Concrete:** every claim that matters should have a number, an example, or a named instance. "Significantly faster" and "best practice" are findings.

- **Concise:** cut repetition, restated contracts (cite instead), narration of history ("an earlier version did X", "this used to read…"), which the commit history holds. **Keep rejected alternatives with their reasons**: that is design, not history. Also cut hedges the document then resolves ("if the port does not expose X…" followed by "it does not"), and paragraphs about another component's concerns that the other component already records.


### Convincing

- **Credible:** every claim the argument rests on traceable to evidence, a source, or a stated assumption; no figure whose provenance is unknown; confidence matched to the evidence, in both directions: overclaiming and needless hedging both cost belief. Evidence pinned to a superseded version (figures measured on a dependency no longer used) is a Credible finding as well as a Correct one, especially when it steers an open decision.

- **Compelling:** the reader's stake appears early, not in a closing paragraph; the cost of doing nothing is stated; there is one clear ask, and it is the ask the author actually wants; the strongest material is not buried behind preamble.

- **Considerate:** pitched at this reader's altitude and vocabulary; the objection they will raise is answered rather than avoided; the cost, risk or effort being asked of them is named; nothing assumes context they do not have.

Anything confidential the project forbids quoting stays unquoted in the recommendations file: cite it by location and describe it.


## 4. The recommendations file

Write one `cogency-recommendations.md` per review, in the same directory as the document being reviewed. When the review covers several documents, put it in the directory they share (their nearest common parent). Never put it at the repository or workspace root unless the reviewed documents live there. It is a working document for review, not part of the design, and it should be obvious and easy to delete once acted on. Follow the project's markdown style; absent one, use this shape:

```markdown
# <subject>: cogency recommendations


**Reviewed <date> against <state>.** Branches: <which, and why>. Reader: <who>. Job: <what it must make them know or do>. Scope: <files>. <Baseline, e.g. tests: result.>

**<One or two sentences of overall judgement: what is strong, what the findings amount to.>**


## 1. Recommendations

1. **<Branch>, <C>: <the defect, stated as a claim>.** <Evidence: where, what it says, what is actually true, and how you know.> *Change:* <the specific edit>.

2. …


## 2. Considered and not recommended

- **<Change someone might expect>.** <Why not.>


## 3. Applied

<Filled in by the apply pass.>
```

Each recommendation:

- **Leads with the branch, the C and the defect in bold.** A reader skimming bold text alone should get the list.

- **Gives the evidence** (file, section, line, constant, commit, source) so the apply pass, or a sceptical owner, can verify it without redoing the review.

- **Proposes a concrete change**, or says plainly that none can be made here and who must make it: **"For the user:"** for a decision only they can make, or the owning party for a change outside this scope.

For example:

```markdown
3. **Content, Correct: the README synopsis omits `--dry-run`.** `README.md` §Usage lists four flags; `cli.py:42` defines five, `--dry-run` having been added in `a1b2c3d`. *Change:* add `--dry-run` to the synopsis with its help text from `cli.py:47`.
```

Order findings by importance, not by file, and not by branch: a buried ask can matter more than a stale number. "Considered and not recommended" matters: it stops the next reviewer re-proposing what was already weighed.


## 5. Two passes: review everything, then apply

**Review everything in scope before applying anything.** Applying as you go means later reviews see a subject already partly changed, and inconsistencies across documents get "fixed" on one side before the other side is read.

Then return in the same order and apply, Content findings first. For each recommendation:

1. **Re-verify it before applying.** Reviews are wrong sometimes: a proposed reason that turns out false, a count that was already right. If it is wrong, apply the corrected version or drop it, and say which in the Applied section.

2. **Fix the defect; do not annotate it.** A note saying a sentence is stale is not a repair. The one exception: when the repair needs a measurement you cannot take now *and* the stale fact is steering a live decision, add a note saying exactly which figures are stale and what is known instead, and record that the real repair is outstanding.

3. **Do not make changes you cannot verify.** For prose, that means not inventing evidence to satisfy Credible; for code, not shipping what you cannot build and test. Defer and record why.

4. **Preserve the author's voice.** Comprehension and Convincing fixes are edits, not rewrites. If a section needs rewriting rather than editing, say so and propose the shape instead of silently replacing it. Every sentence you write or change follows the full prose rules: never introduce an AI tell while fixing something else.

5. **Leave decisions to their owners.** A change whose answer is not in doubt (a false statement of fact) may be made; anything needing a judgement is listed for the user.

Run the project's formatter on every changed file, then rerun whatever baseline you took.

Fill in section 3 of the file:

```markdown
## 3. Applied

**<N> of <M> applied, <date>.** <Baseline after.>

- **Item 1:** <what was done, if it differs from the recommendation, and why>.
- **Items 2, 3 and 5:** applied as recommended.
- **Item 4, deferred.** <Why, and where it is now tracked.>
- **Item 6, for the user.** <The decision needed.>
```


## 6. Finishing

- **Do not commit unless the user asked.** If asked, commit one decision per commit where the changes separate cleanly, with messages that state the reasoning and what was rejected; the recommendations file is the natural source. Before committing, remove anything in the recommendations file that stops being true on commit (e.g. "uncommitted").

- **Report to the user concisely**: what was reviewed, which branches and why, what was applied, the baseline including anything that could not run, and then **the decisions they need to make, one at a time, each with the options and your recommendation.**

- **Where other owners must act** (deferred changes, requests to another repository, a review of changes made on their behalf), offer to notify them through the project's own channel, pointing at their recommendations file and the relevant commits rather than restating them.


## Appendix

- `references/repositories.md`: applying cogency to code repositories and multi-repository workspaces: what to check documents against, the test baseline, the tracker, and shared contracts.
