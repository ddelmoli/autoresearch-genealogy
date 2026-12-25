#!/usr/bin/env python3
"""Pin bio_completeness.py: a birth or death counts only when it carries a year.

A header "(b. 1801; d. unknown)" must not earn the `died` facet: the word was once read as
a value, which overstated BIO_COMPLETE.
"""
import os
import sys
from types import SimpleNamespace

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bio_completeness as BC  # noqa: E402

FAILS = []


def check(ok, label):
    print(("ok   " if ok else "FAIL ") + label)
    if not ok:
        FAILS.append(label)


def got(key, value, phrase=None):
    rec = SimpleNamespace(born=None, died=None, born_phrase=None, died_phrase=None,
                          parents=[], spouse=[])
    setattr(rec, key, value)
    setattr(rec, key + "_phrase", phrase)
    return BC.facets(rec, "", False)[key]


for key in ("born", "died"):
    for value in ("unknown", "unknown, Exampleton", "Deceased", "?", "", None):
        check(not got(key, value), f"{key} {value!r} is not a known date")
    for value in ("1801", "EST 1801", "BEF 10 JUN 1238", "ABT 742", "BET 1816 AND 1823"):
        check(got(key, value), f"{key} {value!r} is a known date")
    check(got(key, None, "30 January 1648/49"), f"{key} known from its phrase")

if FAILS:
    print(f"\n{len(FAILS)} FAILED")
    sys.exit(1)
print("\nall passed")
