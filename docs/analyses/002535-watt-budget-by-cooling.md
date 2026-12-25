# 002535: the watt budget and heat cap should depend on cooling


- Analysis of [002535](../product-backlog/20261213002535-the-build-queue-s-watt.md)
- Covers how the queue learns the cooling state, the budget and heat cap in each state, and the smallest change
- Leaves to [001619](z_archive/001619-build-queue-watt-budget.md) the fixed 32 W (now on misk `main`) and the first throttle evidence, and to [004847](z_archive/004847-watt-check-one-minute-average.md) the window


## Answer

- **What 002535 adds:** a watt budget and a heat cap for each of two states, picked by one setting the human flips
  - **cooling on:** 32 W, and the heat cap as now (moderate allows 1 slot, heavy 0)
  - **cooling off:** 16 W, and a stricter cap (moderate allows 0 slots, heavy 0)
- **Setting:** `cooling = true` or `false`, read from `build-queue.toml`, flipped by `set cooling on|off`
- **Evidence:** the data splits at the cooler (2026-12-10 10:35+00:00)
  - first throttle at a 10-minute mean of 14.9 W (25th percentile) before it, 26.3 W after
  - 47% of throttles went on to heavy before it, 9% after
- **No learning, no sensor:** nothing the Mac reports says a fan or air con is on, and a learned split needs the label this setting gives
- **Joins the one misk edit** with 004847's window change, both on `main`
- **Priority:** keep `high`, which is the human's to change


## Evidence: the thermal log

- **Source:** `~/.local/state/fx-agents/thermal/*.jsonl`, one reading a minute, 2026-12-06 to 2026-12-13
- **Method:** a first throttle is a reading at moderate or above after a reading at nominal
  - the figure is the mean of the readings in the 10 minutes before the throttle reading, with at least 3 readings
  - a percentile is the lower of the two nearest sorted values
  - the figures move by about 0.5 W with where the window ends
- **First throttle watts:**

  | Group                | Events | 25th percentile | Median | Highest |
  | -------------------- | ------ | --------------- | ------ | ------- |
  | before the cooler    | 97     | 14.9 W          | 17.4 W | 28.7 W  |
  | after the cooler     | 22     | 26.3 W          | 27.6 W | 29.7 W  |

- **Time at nominal:** 78.3% of readings before, 95.8% after
  - the median draw is the same, 12.1 W against 12.0 W, so the load did not fall
- **"Before the cooler" is not "uncooled":** improvised cooling held off throttling for a while before it (memory note, 2026-12-06)
  - so the true uncooled figure may be lower than 14.9 W
  - the log has no field for the room or the fan, so the spells cannot be split
- **Other limits:** one setup, 2.5 days after the cooler, and the fan alone is unmeasured


## Evidence: why the two states differ in rule

- **Throttles that reached heavy:** 46 of 98 episodes before the cooler (47%), 2 of 22 after (9%)
  - an episode runs from the first throttle until the Mac is nominal again
- **Heavy readings:** 13.2% before, 0.8% after
- **Moderate readings:** 8.5% before, 3.5% after
- **Time throttled:** median 4 minutes an episode in both groups, 1,122 minutes in all before, 140 after
- **What it means for the cooled Mac:** the heat cap at moderate (1 slot) catches the throttle in time
  - so 32 W may sit above the highest first throttle (29.7 W), as 001619 sets, and the cap guards
- **What it means for the uncooled Mac:** half the throttles go on to heavy, so the cap acts too late
  - so the budget must guard first: use the 25th percentile, 14.9 W, and round to 16 W
  - a 30 W budget by the cooled rule would sit above all but one of the 97 first throttles, and guard nothing
- **What 16 W means in builds:** the median draw is 12 W, and a granted slot adds 8 W, so it allows about one build at a time
- **A stricter cap without cooling:** moderate allows 0 slots instead of 1
  - it costs little: a running build carries on, and a throttle lasts a median 4 minutes
  - it removes the one new slot a half-heavy Mac would be given
  - for the cooled Mac the cap stays, since only 9% of its throttles reach heavy


## How the queue could know

- **A setting the human flips:** recommended
  - deterministic, free, and the human knows when he sits down at the laptop without active cooling
  - it is wrong only when he forgets to flip it
- **A thermal reading:** rejected
  - `mac-temperature` gives the core temperature, the clock speed and the thermal pressure
  - none of them says why the Mac is cool, since a quiet Mac and a cooled Mac read the same
- **Heat rise at a given draw:** rejected
  - the item allows a learned rule only if it is deterministic
  - the room, the load shape and the lid state all move the rise, so a rule from it is a heuristic
- **A learned split of the throttle data by cooling state:** rejected for now
  - it needs the cooling state as a label, which is the setting itself
  - with the setting, a 25th percentile per state is a later step, once each state has 10 or more events
- **A fan current sensor or smart plug:** nothing exists on this Mac, so it is out of scope


## Recommended rule

- **Two sets of constants:** `BUDGET_COOLED` 32 W and `BUDGET_UNCOOLED` 16 W, and a moderate cap of 1 slot cooled and 0 uncooled
- **Where the key is read:** `Controls.from_path` takes keys from the `[heavy]` table of `queues.toml` when it has one, else `build-queue.toml`
  - `cooling` follows `enforce`: `data.get("cooling", old.get("cooling", False))`
  - so it works whichever file holds the controls
- **Absent means false:** the gentle budget is the safe default
- **A wrong type refuses:** `cooling` that is not a boolean is an error and exit, as a bad `enforce` is (lines 182-192)
- **Flipping it:** `set cooling on|off`, beside `limit` and `enforce`, rather than hand edits of a config file
  - about 6 lines and a test, and `to_path` already rewrites the file
  - `set` runs on the human's word only, as now
  - an agent cannot then flip the state to get more builds, and the human flips it when he moves
- **One budget per state, not a factor:** the two figures come from two measured groups, and half of 32 W is a coincidence
- **`show` prints the state:** `budget 32.0 W (cooling on)` or `budget 16.0 W (cooling off)`
- **The slot guess:** unchanged (8 W per slot)
- **The window:** 004847's choice, separate from this change


## Edge cases

- **No data:** a thin or stale thermal log still gives no watt check, whatever the setting
- **A cooler change:** the setting flips at once for the next claim
  - claims already granted carry on, as with any limit change
  - the mean still holds the old load, so the first claims after a flip to off may wait
- **The human forgets to flip it off:** the budget is 32 W on a hot Mac, and the cap at moderate (1 slot) is the guard
- **A fan with no air con:** unmeasured, and the setting has two states only
  - use `true` only if the Mac stays nominal at that load, or add a third state later from data


## Size

- **`build-queue.py`** (misk), about 35 lines
  - line 88 `BUDGET_WATTS` becomes the two constants
  - line 142 in `Draw.from_path` takes the setting and picks the budget
  - line 144 `describe` prints the state
  - `Controls.from_path` and `to_path` (lines 164-207) read the key, refuse a wrong type and keep it on rewrite
  - the heat cap (`heat_limit`, line 227, and its cap source) takes the setting for the moderate level
  - `set` takes `cooling` (line 112 of `RULES`, and its handler)
  - the `RULES` text (lines 100-130) names the setting, both budgets and both caps
- **`tests/test_build_queue.py`,** about 50 lines
  - a case per state: 16 W holds a claim at a 20 W mean with the setting false, and grants at 32 W with it true
  - moderate allows 1 slot cooled and 0 uncooled
  - absent key means false, a non-boolean exits, and `to_path` keeps the key
  - `set cooling on|off` changes the file and logs who set it
  - the existing tests that grant near 32 W set `cooling = true` in their controls
  - `show` prints the state
- **The design doc** `docs/designs/z_archive/2026-12-06-121140-watt-budget-design.md` (arch), about 8 lines
- **Config:** `queues/build-queue.toml` gains `cooling = true`, which needs the human's y/N (or `set cooling on` after the install)


## One misk edit

- **Yes, one edit and one install,** with 004847's window change: both touch `Draw.from_path`, `describe` and the tests
  - 001619's fixed 32 W is already on misk `main`, so this edit starts from it
- **Order inside the edit:** 004847's window as the human chooses (180 s, or maha logging every 15 s), then this setting
- **Parked:** the install needs the human's y/N
  - question in the item's Plan: may the code stage install the misk edit, and run `set cooling on` after it?


## Priority

- **Recommend `high`,** as now, which needs nothing applied
- **The risk it removes:** an uncooled Mac in a build run with a 32 W budget throttles at about 15 W, and half the throttles reach heavy
- **Today the cooler is on,** so nothing is lost while the item waits
