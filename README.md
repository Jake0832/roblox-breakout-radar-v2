# Roblox Breakout Radar

[![make.fun · u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4?utm_source=github&utm_medium=readme&utm_campaign=u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
[![rank](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/Jake0832/roblox-breakout-radar-v2/rank.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
[![reward](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/Jake0832/roblox-breakout-radar-v2/reward.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4?utm_source=github&utm_medium=readme&utm_campaign=u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)

Entry for the make.fun bounty
[Undervisited Radar: Rank the Next Roblox Breakout](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4).

`main.py` (Python 3.13, standard library only) reads one snapshot JSON from
`$MAKEFUN_INPUT_DIR/<id>.in` and writes `{"ranked": [...]}` — at most 10
eligible game ids (under 25,000 total visits) expected to pass 100,000 visits
within the 30 days after the snapshot — to `$MAKEFUN_OUTPUT_DIR/<id>.out`.
It is deterministic and runs in ~0.05 s per snapshot.

## Model

1. **Week kind first.** The platform-wide median ratio of (mean of the last
   3 daily visits) to (mean of the earlier days) reveals the kind of week:
   below 0.91 nothing breaks out, so the answer is an empty list; below 1.00
   is a quiet week (3 picks), below 1.10 a normal week (6 picks), above that
   a viral week (10 picks).
2. **Per-game growth.** A Theil–Sen slope of `log(daily_visits + 1)` over the
   post-release days only (pre-release zeros excluded, one-day spikes
   dropped), shrunk toward the platform median slope — harder for young
   games — and clipped to [-0.02, 0.12] per day. The fitted end level is
   projected 30 days forward; games younger than 5 days of history hold
   their level flat instead.
3. **Staying power.** The projected future visits are weighted by the game's
   favorites share and average session length, each relative to the platform
   median. Only games projected to clear 100,000 total visits are picked.

## Validation

Against the kit's 13 public examples with the official reference checker:
**13/13 pass at bar 0.4** (ex1 scores 1.0), average score 0.75. Runs are
byte-identical across repeated runs.
