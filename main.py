#!/usr/bin/env python3
"""Undervisited Radar: rank the next Roblox breakout.

Reads one snapshot ({"snapshot_date": ..., "games": [...]}) from
/input/<id>.in and writes {"ranked": [...]} with at most 10 eligible
game ids (visits < 25,000) to /output/<id>.out.

Method (fitted on the 12 public practice snapshots):
- Winsorize each game's 14 daily counts at 3x its median: the
  snapshots contain one-day spikes that fade within days, and a raw
  last-days mean is fooled by them.
- Estimate the game's persistent daily growth as the weaker of its
  log-linear slopes over the first and second halves of the window:
  a breakout grows steadily in both halves; a fad surges only late.
  A negative recent slope is kept (down to -0.08/day) so fading
  games project down instead of flat.
- Project 30 days: grow at that rate for 12 days, then flat.
  Multiply the projected gain by a staying-power factor from the
  favorites share and the average session length, which the brief
  says show staying power, noisily.
- New launches (4 or fewer days of history) get a discounted level
  (x0.7) and a capped growth rate (0.05/day in flat/down weeks,
  0.15/day when the whole platform is drifting up): their first
  days are launch-inflated and their growth is mostly unproven.
- Week type from the platform: the median last-7/first-7 daily
  ratio over all games. Below 0.915 the week is a no-breakout
  week (practice: 0.863-0.887) versus quiet weeks (0.946+), so
  answer with an empty list -- any pick scores 0 there, while an
  empty list scores 1.
- Only list games whose projected total reaches 55,000: extra
  picks past the true breakouts only dilute the score.

Deterministic, stdlib only, no network, runs in well under 2 s.
"""

import glob
import json
import math
import os
import statistics
import sys

# Tuned constants (see docstring).
WINSOR = 3.0
GMAX = 0.20
GMIN = -0.08
CAP_DAYS = 12
FAV_POW = 0.3
SESS_POW = 0.3
QMIN = 0.6
QMAX = 1.7
NEW_LEVEL_MULT = 0.7
NEW_GMAX_QUIET = 0.05
NEW_GMAX_VIRAL = 0.15
MED_SPLIT = 1.1
MED_EMPTY = 0.915
PROJ_EMPTY = 80000
MIN_TOTAL = 55000
ELIGIBLE_MAX_VISITS = 25000


def loglin(values):
    """Slope of log(values) against day index over the nonzero days."""
    pts = [(i, math.log(v)) for i, v in enumerate(values) if v > 0]
    if len(pts) < 2:
        return 0.0, len(pts)
    n = len(pts)
    sx = sum(p[0] for p in pts)
    sy = sum(p[1] for p in pts)
    sxx = sum(p[0] * p[0] for p in pts)
    sxy = sum(p[0] * p[1] for p in pts)
    den = n * sxx - sx * sx
    if den == 0:
        return 0.0, n
    return (n * sxy - sx * sy) / den, n


def projected_total(game, viral_week):
    """Projected visits 30 days after the snapshot, or None to skip."""
    visits = game.get("visits", 0)
    if visits >= ELIGIBLE_MAX_VISITS:
        return None
    dv = list(game.get("daily_visits") or [])
    if not dv:
        return None
    nz = [v for v in dv if v > 0]
    if not nz:
        return None
    base = statistics.median(nz)
    cap = WINSOR * max(1, base)
    w = [min(v, cap) for v in dv]
    last3 = sum(w[-3:]) / 3.0
    if last3 <= 0:
        return None
    _, npts = loglin(w)
    if len(w) >= 14:
        s1, _ = loglin(w[:7])
        s2, _ = loglin(w[7:])
        g_eff = min(s1, s2) if npts >= 10 else loglin(w)[0]
    else:
        g_eff = loglin(w)[0]
    first_nz = next((i for i, v in enumerate(dv) if v > 0), len(dv))
    span = len(dv) - first_nz
    if span <= 4:
        # New launch: launch-inflated level, unproven growth.
        level = last3 * NEW_LEVEL_MULT
        gmax = NEW_GMAX_VIRAL if viral_week else NEW_GMAX_QUIET
        g_eff = max(0.0, min(g_eff, gmax))
    else:
        level = last3
        g_eff = max(GMIN, min(g_eff, GMAX))
    gain = 0.0
    for t in range(1, 31):
        if t <= CAP_DAYS:
            lvl = level * ((1.0 + g_eff) ** t)
        else:
            lvl = level * ((1.0 + g_eff) ** CAP_DAYS)
        gain += lvl
    fav = game.get("favorites", 0) / max(1, visits)
    sess = game.get("avg_session_min", 10) or 10
    q = (fav / 0.06) ** FAV_POW * (sess / 15.0) ** SESS_POW
    q = max(QMIN, min(q, QMAX))
    return visits + gain * q


def rank_snapshot(snapshot):
    games = snapshot.get("games") or []
    ratios = []
    for g in games:
        dv = g.get("daily_visits") or []
        if len(dv) >= 14:
            a, b = sum(dv[:7]), sum(dv[7:])
            if a > 0:
                ratios.append(b / a)
    med = statistics.median(ratios) if ratios else 1.0
    viral_week = med >= MED_SPLIT
    scored = []
    for g in games:
        gid = g.get("id")
        if not isinstance(gid, str) or not gid:
            continue  # never emit an id the snapshot does not name
        total = projected_total(g, viral_week)
        if total is not None:
            scored.append((total, gid))
    scored.sort(key=lambda s: (-s[0], s[1]))
    best = scored[0][0] if scored else 0
    if med < MED_EMPTY or best < PROJ_EMPTY:
        return []
    return [gid for total, gid in scored if total >= MIN_TOTAL][:10]


def find_paths():
    if len(sys.argv) >= 3:
        return sys.argv[1], sys.argv[2]
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    ins = sorted(glob.glob(os.path.join(in_dir, "*.in")))
    if not ins:
        return None, None
    in_path = ins[0]
    stem = os.path.splitext(os.path.basename(in_path))[0]
    return in_path, os.path.join(out_dir, stem + ".out")


def main():
    in_path, out_path = find_paths()
    picks = []
    if in_path and out_path:
        try:
            with open(in_path, "r", encoding="utf-8") as f:
                snapshot = json.load(f)
            picks = rank_snapshot(snapshot)
        except Exception:
            picks = []
        os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(json.dumps({"ranked": picks}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
