# Analysis: agent packages use the .fx-agent extension (015648)

- **Author:** `arch/analyst-3` (revised 2026-12-06; first written by `arch/analyst`, who has ended)
- **Fallback contact:** `arch/leadarch`, if the author is unresponsive
- **Don't edit this analysis yourself:** ask the author, or the fallback contact, by macromail
- **Backlog item:** [015648](../product-backlog/20261201015648-agent-packages-fx-agent-extension.md)
- **Checked:** 2026-12-06, against the [design philosophy](../design-philosophy.md) and the [layering principles](../layering-principles.md)


## Overview

- **The change:** `<slug>.agent/` becomes `<slug>.fx-agent/`, everywhere, archived packages included
- **The design is done and reviewed:** [2026-12-02-fx-agent-extension-design.md](../z_archive/2026-12-02-fx-agent-extension-design.md) (`arch/reviewer-2`, third check passed)
- **The item gives no reason;** this analysis supplies the likely ones, for the human to confirm


## Desired outcomes (why)

- **A name no one else uses:** `.agent` is generic; other tools may make folders of that name, and the scan, the sandbox and FXMacroscope would treat them as ours
  - Finder already shows a `.agent` folder as one item: macs's `type.plist` declares `com.example.fx-agent` for the extension `agent`, conforming to `com.apple.package`
  - so the rename doesn't add that
  - the Finder point is the clash: that declaration claims every `.agent` folder on the Mac, other tools' included, as an FXMacroscope agent
  - "clash" and "Finder" are one reason, seen two ways
- **No agent lost** and no step by hand on the way


## Desired functionality (what)

- **As the design says:**
  - readers first, in one release; the rename in the next
  - the harness renames at first launch, holding each package's lock; a live agent's package waits for its next open
  - the scan and the sandbox know both names
  - `.gitignore` gets the new conversation line before the first rename
- **Two decisions in the design** keep their defaults unless the human overrules:
  - D1: read `.agent` names for good
    - this keeps the clash: the design's readers section has `type.plist` list both extensions
    - so if the clash is the human's reason, D1's default never removes it
  - D2: each repo's engineer commits its renamed `agent.json`s in its next request
- **Scope is wide:** tagged `all`; mitp holds the name, macs and isos keep copies, every repo commits renames


## Fit with the design philosophy

- **No new concept:** a rename of one, matching a type that exists
- **Cost against gain:** two releases across the suite and a migration, for a clearer name; worth it only if the clash matters to the human


## Questions for the human

- **Why the change?** Most likely the clash with other `.agent` folders (Finder already shows packages as one item)
  - default: the clash
- **If the clash matters,** should `type.plist` drop `agent` once the rename has run, even if the scan still reads old names?
  - default: yes, drop it after the rename, so other tools' `.agent` folders are no longer claimed
- **Still worth two releases** across every repo, now that the design shows the cost?
  - default: yes, if the clash is real; otherwise leave the name as it is


## Next step

- **`needs-human` at `review-analysis-done`,** for the questions
- **On his yes:** straight to code; the design needs no more work
