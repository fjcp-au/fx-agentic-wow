# 051447 analysis: publish-release names the wrong tap folder


## Outcome

- **One small misk change,** in one repo, no wire type or config: not `crossing`
- **Done when:** the tool description, `README.md` and the code all say the tap is `homebrew-tap` in a folder above the microspace, and nothing mentions `tools/`


## Facts (misk main)

- **Description:** `reported-scripts/publish-release.py:2` says "tools/homebrew-tap above the microspace"
- **README:** `README.md:70` says "`tools/homebrew-tap`, found above the microspace"
- **Code:** `publish-release.py:302` tries `homebrew-tap` then `tools/homebrew-tap` in each parent of the microspace
- **Test:** `tests/test_publish_release.py:497` runs both names; the `tools/` case also makes a `tools` folder (`:500`)
- **The tap** is `fx-agents/homebrew-tap`; there is no `fx-agents/tools/`
- **Already right:** `skills/fx-agents-install/SKILL.md:168` ("checked out beside this one")
- **Other repos:** none name `tools/homebrew-tap` (old mail and arch reviews only, which stay as history)


## Change

- **`publish-release.py:2`:** say "`homebrew-tap` in a folder above the microspace"
- **`README.md:70`:** same words
- **`publish-release.py:302`:** candidates are `parent / "homebrew-tap"` only
- **`tests/test_publish_release.py:497`:** drop the parametrize and the `tools` folder line, keep the one case; keep 100% coverage (`uv run pytest --no-cov FILES` for quick runs)
- **Tool description change** reaches agents when misk is released; no other repo is touched


## Risks

- **None known:** no tap lives under `tools/` on this machine
