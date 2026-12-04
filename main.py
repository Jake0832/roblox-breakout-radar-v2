#!/usr/bin/env python3
"""Undervisited Radar: rank the next Roblox breakout.

Reads one snapshot JSON from MAKEFUN_INPUT_DIR/<id>.in and writes
{"ranked": [...]} (at most 10 eligible game ids) to
MAKEFUN_OUTPUT_DIR/<id>.out. Standard library only, deterministic.
"""

import json
import math
import os
import statistics
import sys

INPUT_DIR = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
OUTPUT_DIR = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")

ELIGIBLE_MAX_VISITS = 25000
BREAKOUT_VISITS = 100000
HORIZON_DAYS = 30

# Week-kind detection from the platform-wide median of each game's
# (mean of last 3 daily visits) / (mean of earlier daily visits).
EMPTY_RATIO = 0.91    # below this: a week where nothing breaks out
QUIET_RATIO = 1.00    # below this: quiet week
NORMAL_RATIO = 1.10   # below this: normal week; above: viral week
PICKS = {"quiet": 3, "normal": 6, "viral": 10}

# Growth model.
SHRINK_K = 3.0        # slope weight n / (n + K): young games shrink harder
SLOPE_MIN = -0.02     # per-day log-growth clip
SLOPE_MAX = 0.12
YOUNG_DAYS = 4        # <= this many days of history: hold level flat
SPIKE_FACTOR = 3.0    # a day >3x both neighbours (and >50) is a spike: drop it


def theil_sen(xs, ys):
    """Median of pairwise slopes; robust to a few noisy days."""
    slopes = []
    for i in range(len(xs)):
        for j in range(i + 1, len(xs)):
            dx = xs[j] - xs[i]
            if dx:
                slopes.append((ys[j] - ys[i]) / dx)
    if not slopes:
        return None
    return statistics.median(slopes)


def despike(days):
    """Drop interior one-day spikes that fade within days."""
    kept = []
    for i, v in enumerate(days):
        if 0 < i < len(days) - 1 and v > 50:
            if v > SPIKE_FACTOR * max(days[i - 1], days[i + 1]):
                continue
        kept.append(v)
    return kept


def week_ratio(games):
    """Median last-3-days / earlier-days ratio across the platform."""
    ratios = []
    for game in games:
        daily = game["daily_visits"]
        if len(daily) <= 3:
            continue
        earlier = sum(daily[:-3]) / (len(daily) - 3)
        if earlier > 0:
            ratios.append((sum(daily[-3:]) / 3.0) / earlier)
    return statistics.median(ratios) if ratios else 1.0


def post_release_days(game):
    """Daily visits since release only; pre-release days are zeros."""
    daily = game["daily_visits"]
    start = max(0, len(daily) - game["days_since_release"])
    return despike(daily[start:])


def project(slope, level):
    """Visits over the next HORIZON_DAYS at the fitted level and slope."""
    if level <= 0:
        return 0.0
    if slope == 0.0:
        return level * HORIZON_DAYS
    return level * sum(math.exp(slope * t) for t in range(1, HORIZON_DAYS + 1))


def rank_games(games):
    ratio = week_ratio(games)
    if ratio < EMPTY_RATIO:
        return []  # a week where nothing breaks out
    if ratio < QUIET_RATIO:
        n_picks = PICKS["quiet"]
    elif ratio < NORMAL_RATIO:
        n_picks = PICKS["normal"]
    else:
        n_picks = PICKS["viral"]

    eligible = [g for g in games if g["visits"] < ELIGIBLE_MAX_VISITS]
    if not eligible:
        return []

    # Fit each game's log-growth slope on its post-release history.
    fits = {}
    slopes = []
    for game in eligible:
        hist = post_release_days(game)
        n = len(hist)
        slope = None
        if n >= 2:
            slope = theil_sen(list(range(n)), [math.log(v + 1) for v in hist])
        fits[game["id"]] = (slope, n, hist)
        if slope is not None:
            slopes.append(slope)
    median_slope = statistics.median(slopes) if slopes else 0.0

    # Platform medians for the staying-power weight.
    fav_shares = [g["favorites"] / g["visits"] for g in eligible if g["visits"] > 0]
    median_fav = statistics.median(fav_shares) if fav_shares else 0.05
    median_session = statistics.median([g["avg_session_min"] for g in eligible])

    scored = []
    for game in eligible:
        slope, n, hist = fits[game["id"]]
        if slope is None or n <= YOUNG_DAYS:
            # Too little history to trust a slope: hold the level flat.
            level = float(hist[-1]) if hist else 0.0
            future = level * HORIZON_DAYS
        else:
            # Shrink the slope toward the platform median; young games
            # shrink hardest. Clip to a plausible daily growth band.
            weight = n / (n + SHRINK_K)
            shrunk = weight * slope + (1.0 - weight) * median_slope
            eff = max(SLOPE_MIN, min(SLOPE_MAX, shrunk))
            ys = [math.log(v + 1) for v in hist]
            intercept = statistics.median(
                [y - slope * x for x, y in zip(range(n), ys)]
            )
            level = max(math.exp(intercept + slope * (n - 1)) - 1.0, 0.0)
            future = project(eff, level)
        if game["visits"] + future < BREAKOUT_VISITS:
            continue
        # Staying power: favorites share and session length, each
        # relative to the platform median, tempered by a square root.
        fav = game["favorites"] / game["visits"] if game["visits"] > 0 else 0.0
        stay = math.sqrt((fav + 0.005) / (median_fav + 0.005))
        stay *= math.sqrt(max(game["avg_session_min"], 0.5) / median_session)
        scored.append((future * stay, game["id"]))

    scored.sort(key=lambda item: (-item[0], item[1]))
    return [gid for _, gid in scored[:n_picks]]


def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    names = sorted(f for f in os.listdir(INPUT_DIR) if f.endswith(".in"))
    if not names:
        return 0  # nothing mounted: nothing to answer
    for name in names:
        case_id = name[: -len(".in")]
        with open(os.path.join(INPUT_DIR, name), "r", encoding="utf-8") as fh:
            snapshot = json.load(fh)
        ranked = rank_games(snapshot["games"])
        out_path = os.path.join(OUTPUT_DIR, case_id + ".out")
        with open(out_path, "w", encoding="utf-8") as fh:
            json.dump({"ranked": ranked}, fh)
            fh.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
