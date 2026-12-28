#!/usr/bin/env python3
"""test_watchlist_age.py: checking one watchlist tier never marks another as checked."""
from __future__ import annotations

import os
import sys
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import watchlist_age as W  # noqa: E402

FAILS: list[str] = []
TODAY = date(2026, 12, 28)


def check(cond, label):
    print(f"  {'ok  ' if cond else 'FAIL'}  {label}")
    if not cond:
        FAILS.append(label)


def due(*lines):
    return W.report("\n".join(lines), TODAY)[1]


T1, T2, T3 = ("last_checked_t1: 2026-12-27", "last_checked_t2: 2026-12-01", "last_checked_t3: 2026-12-01")

check(due(T1, T2, T3) == [], "three recent dates: nothing due")
check(due(T1, "last_checked_t2: 2026-06-16", "last_checked_t3: 2026-06-16") == ["T2", "T3"],
      "a recent Tier 1 check does not cover Tiers 2 and 3")
check(due("last_checked: 2026-12-27 (Tier 1 poll)") == ["T2", "T3"], "an old single date counts for Tier 1 only")
check(due("last_checked: 2026-12-27", "last_checked_t1: 2026-01-01", T2, T3) == ["T1"], "a tier's own date wins")
check(due("last_checked_t1: 2026-11-28", T2, T3) == ["T1"], "due on the day the interval is reached")
check(due("last_checked_t1: 2026-11-29", T2, T3) == [], "not due the day before")
check(due("last_checked_t1: never", T2, T3) == ["T1"], "never is due")
check(due("last_checked_t1: soon", T2, T3) == ["T1"] and due("last_checked_t1: 2026-13-45", T2, T3) == ["T1"],
      "an unreadable date is due, never OK")
check(due("last_checked_t1: 2027-12-27", T2, T3) == ["T1"], "a date in the future is not OK")
check(W.frontmatter("---\na: 1\n---\nlast_checked_t2: 2026-12-27\n") == "a: 1", "a date in the prose is not read")
check(W.unread_rows("NO BASELINE YET in prose\n| A | NO BASELINE YET: added |\n| B | FS 2026-12-01 |\n") == 1,
      "a new row is counted until it is read, prose is not")
check("2026-12-27" in W.report(T1, TODAY)[0] and W.report(T1, TODAY)[0].startswith("Watchlist: "), "the banner line")
print("FAILED" if FAILS else "all passed")
sys.exit(1 if FAILS else 0)
