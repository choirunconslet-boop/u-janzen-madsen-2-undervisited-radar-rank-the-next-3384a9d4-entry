# Undervisited Radar

[![make.fun](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4.svg)](https://make.fun/competitions/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
[![rank](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/choirunconslet-boop/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4-entry/rank.svg)](https://make.fun/competitions/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
[![reward](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/choirunconslet-boop/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4-entry/reward.svg)](https://make.fun/competitions/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)

Entry for the make.fun bounty **"Undervisited Radar: Rank the Next Roblox
Breakout"** (`u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4`).

A single offline Python program (`main.py`, stdlib only) that reads one
snapshot of Roblox game records from `/input/<id>.in` and writes a ranked
shortlist of at most 10 eligible game ids (under 25,000 visits) to
`/output/<id>.out` — the games most likely to pass 100,000 visits within
the 30 days after the snapshot.

## How it forecasts

- **Spike-proofing:** each game's 14 daily counts are winsorized at 3x
  their median, because the snapshots contain one-day spikes that fade
  within days.
- **Persistent growth:** a game's growth rate is the weaker of its
  log-linear slopes over the first and second halves of the window.
  Steady growers keep growing; fads surge only late. A negative
  recent slope is kept, so fading games project down.
- **Projection:** grow at that rate for 12 days, then flat, for 30 days;
  the gain is scaled by a staying-power factor from the favorites
  share and the average session length.
- **New launches** (4 or fewer days of history) get a discounted level
  and a capped growth rate — their first days are launch-inflated.
- **Week type:** the platform-wide median last-7/first-7 ratio tells a
  no-breakout week (median under 0.915) from a quiet one, and the
  answer is an empty list there — any pick scores 0, an empty list
  scores 1.
- Only games whose projected total reaches 55,000 are listed: extra
  picks past the true breakouts only dilute the score.

## Local verification

Against the kit's 12 practice snapshots plus the brief example, scored
with the kit's own checker, this entry passes all 13 cases (100/100
dev points) at the 0.4 bar, each run in ~50–75 ms — far inside the
2-second cap:

| case | score | case | score |
| ---- | ----- | ---- | ----- |
| ex1  | 1.000 | p07  | 0.631 |
| p01  | 0.613 | p08  | 0.870 |
| p02  | 0.613 | p09  | 0.605 |
| p03  | 0.637 | p10  | 1.000 |
| p04  | 0.485 | p11  | 1.000 |
| p05  | 0.494 | p12  | 1.000 |
| p06  | 0.544 |      |       |

## Layout

- `main.py` — the entry: reads `/input/<id>.in`, writes
  `/output/<id>.out`. Also accepts explicit paths:
  `python3 main.py <input> <output>`.
- `.makefun/owner.json` — claim file naming the payout wallet.
