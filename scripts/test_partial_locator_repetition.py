#!/usr/bin/env python3
"""Regression tests: a record is keyed by the SET of locators on its line.

Runnable with no test framework: `python3 test_partial_locator_repetition.py`
(exit 0 = pass).

Why this exists. The "migrate or negate" rule says a bare ARK in prose should be
MIGRATED (given its host prefix) whenever the same token is cited un-negated
elsewhere in the entry, because negating it would suppress the real citation. That
ruling was measured on a SINGLE-locator record whose prose mention quoted the whole
of it, and for that shape it is correct and is pinned below.

It is incomplete for the shape the Spec 03 grammar actively encourages: ONE record
carrying SEVERAL locators (an index ark, an image ark, a second host). Quoting only
PART of that set in a narrative bullet produces a line whose locator set differs
from the Sources sub-bullet's, so it is counted as a SECOND record. Migrating the
bare tokens is what triggers it, which is the nasty part: the bare-ARK gate goes to
0 while the census silently inflates by a record that does not exist. Measured
28 NOV 2026 on an entry reading 17 -> 18 after an index + two image pages had two
of their three locators repeated in prose.

The fix is the third move: name the record in words and let the Sources bullet hold
the locators. These tests pin the BOUNDARY between the two rulings, so neither can
be widened into the other by accident.

EVERY case carries its positive control: a deduper that deduped everything would
hide real second records, so the subset cases assert 2 and the whole-set cases
assert 1, on the same fixtures.
"""
import os
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPT_DIR)

import harvest_sources as H

PASS = 0
FAIL = 0

A = "fs:1:1:AAAA-111"
B = "fs:3:1:BBBB-2222-CCCC"
C = "fs:3:1:DDDD-3333-EEEE"


def check(cond, label):
    global PASS, FAIL
    if cond:
        PASS += 1
        print(f"  ok   {label}")
    else:
        FAIL += 1
        print(f"  FAIL {label}")


def sources(*toks):
    return "- **Sources**\n  - 1921 arrival at New York — " + ", ".join(toks) + "\n"


def main():
    print("the 14 AUG 2026 ruling: a SINGLE-locator record quoted whole still reads 1")
    one = "- **Sources**\n  - 1890 death act — " + A + "\n"
    check(H.count_records(one) == 1, "sources alone")
    for pos, body in [
        ("prose BEFORE the bullet", f"- PRIMARY SOURCE: her 1890 death act, {A}\n" + one),
        ("prose AFTER, top level", one + f"- PRIMARY SOURCE: her 1890 death act, {A}\n"),
        ("prose nested under Sources", one + f"    - PRIMARY SOURCE, {A}\n"),
    ]:
        check(H.count_records(body) == 1, f"exact repetition dedupes: {pos}")

    print("the 28 NOV 2026 refinement: a PROPER SUBSET of a multi-locator record mints a phantom")
    s3 = sources(A, B, C)
    check(H.count_records(s3) == 1, "control: three locators on one line are ONE record")
    check(H.count_records(f"- image pages {B}, {C}\n" + s3) == 2,
          "2 of 3 repeated in prose -> phantom record")
    check(H.count_records(f"- image page {B}\n" + s3) == 2,
          "1 of 3 repeated in prose -> phantom record")
    check(H.count_records(f"- pages {A}, {B}, {C}\n" + s3) == 1,
          "ALL 3 repeated -> exact set, dedupes")

    s2 = sources(A, B)
    check(H.count_records(f"- pages {A}, {B}\n" + s2) == 1, "2 of 2 repeated -> dedupes")
    check(H.count_records(f"- page {A}\n" + s2) == 2, "1 of 2 repeated -> phantom record")

    print("markdown backticks are NOT the cause (Q274 strips trailing markup correctly)")
    check(H.record_locators(f"- image pages `{B}` and `{C}`") == [B, C],
          "backticked tokens parse clean")
    check(H.count_records(f"- image pages `{B}`, `{C}`\n" + s3)
          == H.count_records(f"- image pages {B}, {C}\n" + s3),
          "backticked and plain prose behave identically")

    print("POSITIVE CONTROLS: real second records must still count")
    check(H.count_records(sources(A) + "- 1930 US Census — fs:1:1:ZZZZ-999\n") == 2,
          "a genuinely different record still counts as two")
    check(H.count_records(f"- see also fs:1:1:ZZZZ-999\n" + s3) == 2,
          "a NEW token in prose counts, as it always did")

    print(f"\n{PASS} passed, {FAIL} failed")
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
