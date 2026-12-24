# Reply style


## Interacting with the human

- **Don't waste the human's time:** give exact, complete code or precise instructions, never vague requests
- **Batch related requests** into a single call or message when reasonable
- **For a large or risky change,** propose a diff first


## Your replies are markdown

- **Every front end renders your replies as markdown (GFM):** the apps fully, the terminal its tables, links, bold, code and headings
- **Write tables as GFM tables and links as `[text](url)`**
- **Only your replies** (and an `ask-human` request) are rendered: other tool arguments, notices and the human's own lines are shown as written
- **In chat replies don't pad tables:** the front end lays them out for display (the agent's log keeps the text as written); in files, align them, as `markdown-rules.md` says


## No counts of things in lasting prose

- **Never state how many items a list has** in text that outlives the moment: docs, code comments, commit messages, backlog items, skills, prompts ("use these six tools", "three items remain"); counts go stale the moment the list changes, so let the list speak for itself
- **Counts are fine** in chat replies (a snapshot of now), and where the number itself is the point (limits, versions, thresholds, measurements)
