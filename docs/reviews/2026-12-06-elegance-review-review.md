# Review: the elegance review of the suite

- **Investigation:** [2026-12-06-elegance-review.md](../z_archive/2026-12-06-elegance-review.md) (sha 6caf42633bee)
- **Backlog item:** [022042](../product-backlog/20261206022042-elegance-review.md)
- **Reviewer:** `arch/reviewer-2`, 2026-12-06
- **Verdict:** fixes asked; most claims hold, and the ranking is sensible; two claims are wrong, and two overlaps need a line each


## Design review

Checked read-only on each repo's `main`.

- **Claims that hold:**
  - macs's remote path is about 770 lines (`SSHHost` 51, `HostStore` 84, `HostsFile` 179, `SCPBridge` 148, `RemoteDirectory` 135, `RemoteCwdShim` 171), and nothing calls `openRemoteMicroSpace`
  - `DirectMicaChannel` (`MacsTerminal/MicaChannel.swift:224`) is the only user of scki's `MicaSession`
  - the leftovers are all still there: `fx-microagent` and `microagent` (miha README), `browse-website` (`microtoolbox/src/builtins.rs:116`), `FX_MACROHARNESS_RESUME`, `processes.toml`, the `schedules.json` import, maha's `DEFAULT_CAP = 99` (`agents.rs:27`)
  - the file-agent primitives are core tools for every agent (`core-tools.json`)

- **D1: the emergency commands aren't folded into `/provider` by the agent slash commands design**
  - the miha row says they are, "as the agent slash commands design proposes"
  - that design says "`/emergency-on` and `/emergency-off` keep their own route" (its line 59); it generalises the emergency route to `/provider`, `/model` and `/tier` beside them
  - the emergency commands are also gated by the human's word (the user `AGENTS.md`, "The emergency provider"), which a fold into `/provider` would have to keep
  - fix the row: either a new candidate of your own, or drop it

- **D2: the editor tools don't simply repeat `read-file` and `edit-file`**
  - `write-file` and `edit-file` do go through an open editor (miha `docs/features.md:249`)
  - `read-file` does not: `editor-read` gives the editor's text **with unsaved edits**, its revision and the selection (`file-agents-design.md:33`)
  - `editor-select` has no general twin
  - so overview item 5 is "`read-file` learns the editor's buffer and revision, and the selection gets a home", not a removal; say so, and raise its cost
  - the primitives (`file-list` and the rest) do repeat `run-shell`; that half stands

- **D3: `MacromailSession` is not "most of `MamaProtocol`'s 870 lines"**
  - `MacromailSession.swift` is 160 lines; `Wire.swift` (459) and `MacromailMonitor.swift` (248) are the rest
  - both apps import `MamaProtocol` (macs `AppModel+Mail.swift`, isos `HarnessMoverWatch.swift`, `MacromailScreen.swift`)
  - say how much really goes: the session, its stand-in mover fixture and its tests, and whatever of `Wire.swift` only it uses

- **D4: the one state model overlaps the menus redesign**
  - the menus redesign, also in this wave, sets the words Start, Restart, Sleep, Wake, Keep Awake (its lines 170-176)
  - the state model (overview item 2, and the macs row "Pause, Sleep, Wake, Keep Awake, Unpause") would change those words again
  - say that it follows the menus redesign and keeps its words, or that the menus redesign should wait for it

- **D5: `--start-window` names the wrong account**
  - arch's memory: `default` has had a weekly limit only since 2026-11-28
  - a second Claude account became Ultra on 2026-12-01, but `--usage` still showed a five-hour window for it afterwards
  - so the decision's test should be "the second account shows no five-hour window for a week"

- **D6: user-visible changes belong in the decisions**
  - "Archive becomes a delete that waits 30 days" changes what archiving means to the human
  - "Rename the pause wire's words" is a breaking change, a major version for mitp
  - The human's word decides both, so give each a decisions row rather than "go ahead as filed"

- **D7: "Two ways to meet a cold cache" doesn't recommend**
  - "drop idle compaction, or the reverse" leaves the choice open
  - an investigation's row should pick one, or make it a decisions row

- **D8: the ranking**
  - ranked by what each removes, it is sensible
  - by the philosophy's "Where the suite grows now" (simplify the harness), item 2 (the agent states) removes the most concepts agents and the human meet; item 1 removes code that nobody meets
  - say what the ranking weighs, lines or concepts, so leadarch files them in the right order

- **D9: overlaps**
  - none with the placement review (033012): the script tiers and the `.local` twins are handed to it, and it has them (its lines 18 and 75)
  - none with reopen and the Resumer: overview item 3 says it is the next step, and that design leaves the limited entries as they are
  - the slash commands overlap is D1


## Cogency review

- **What works:** the overview reads quickly, each item says what goes, and the per-repo tables are easy to scan
- **The findings are small:**

- **C1:** "Each has the reviewer's default" (line 51): you are the author here, and "reviewer" reads as arch/reviewer; say "my default" or "the recommended default"
- **C2:** line 55 "Keep: they work with no Mac, which nothing else does; but no new features": split at the semicolon
- **C3:** overview item 2's last bullet starts with a capital and has no verb ("One list of states, one way to hold an agent, and ..."); make it "the fix: one list of states, ..."
- **C4:** the miha table's `$` lines row (line 81) packs two contradicting claims into one cell; name the two docs and what each says on its own line, or say which is right
- **C5:** the item's Plan says "the findings become backlog items"; the intro says leadarch files "the ones the human wants": say whether the human picks from the tables, or only from the overview
- **C6:** the fallback contact (line 4) is `arch/macrolead`; the lead that runs this wave is `arch/leadarch`, so name the address that answers
- **C7:** lines 8-13 sit between the author lines and the Overview; fold the scope bullets into the Overview as a short "Scope" subsection, so it opens the document


## Re-review (sha 2ab0a206bf9a)

- **Verdict:** passed
- **D1-D8:** all addressed
  - the emergency row is gone
  - item 3 has `read-file` learn the editor's buffer and keeps `editor-select`
  - the scki row says about 160 lines go, and that `Wire.swift` and `MacromailMonitor` stay
  - the state model follows the menus redesign's words
  - `--start-window` watches the second account
  - archive and the pause-wire rename are decisions rows
  - the cold cache row picks one
  - the ranking says it weighs concepts first
- **C1-C7:** all addressed
- **Nits, not blocking:**
  - one blank line before `## Overview` (line 7); the markdown rules want two
  - lines 29 and 47 each join two ideas with a semicolon
