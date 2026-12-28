#!/usr/bin/env python3
"""test_link_sample.py: pins `link_sample`.

What is pinned:
  1. a link cited for anyone living or of unknown status is never drawn, nor is a `~` link
     or a link on another host;
  2. drawing twice gives the same links; a later sitting gives new ones; it stops at target;
  3. `refused` is not a reading: it does not count, and the link comes back;
  4. a link that was not drawn cannot be recorded, and a note is required;
  5. the close check fails until every drawn link is recorded, and is silent in a vault
     that did not ask for the sample;
  6. the 95% bound: 0 bad in 60 gives just under 5%;
  7. a damaged log line stops the tool.
"""
from __future__ import annotations

import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import link_sample as L  # noqa: E402

FAILS: list[str] = []


def check(cond, label):
    print(f"  {'ok  ' if cond else 'FAIL'}  {label}")
    if not cond:
        FAILS.append(label)


def refuses(call, label):
    try:
        call()
        check(False, label)
    except L.LinkSampleError:
        check(True, label)


def link(i):
    return f"fs:1:1:AAAA-A{i:02d}"


def entry(pid, status, lines):
    cites = "\n".join(f"  - 1900 census, Mill Town: {c}" for c in lines)
    return (f"**Person {pid[-1]}** (b. 1850; d. 1900)\n"
            f"- meta: {{id: {pid}, life_status: {status}, generation: 5}}\n- **Sources**\n{cites}\n\n")


def build(tmp, asked=True):
    with open(os.path.join(tmp, ".autoresearch.json"), "w") as fh:
        json.dump({"person_model": "narrative"}, fh)
    with open(os.path.join(tmp, ".maintenance.json"), "w") as fh:
        json.dump({"link_sample": {"per_session": 3, "target": 7}} if asked else {}, fh)
    with open(os.path.join(tmp, "Family_Tree.md"), "w") as fh:
        fh.write("# Tree\n\n### Generation 5\n\n"
                 + entry("P-TST00A", "deceased", [link(i) for i in range(1, 11)]
                         + ["~" + link(20), "antenati:ark:/12657/an_x1"])
                 + entry("P-TST00B", "living", [link(1), link(30)])
                 + entry("P-TST00C", "unknown", [link(2), link(31)]))


def main():
    with tempfile.TemporaryDirectory() as tmp:
        build(tmp)
        cfg = L.config(tmp)
        check(set(L.frame(tmp)) == {link(i) for i in range(3, 11)}, "only links of the deceased, not negated")
        check(L.url(link(3)) == "https://www.familysearch.org/ark:/61903/" + link(3)[3:], "the page address")
        check(L.check(tmp, 1)[0] == 1, "close fails before the draw")
        first = L.draw(tmp, 1, cfg)
        check(len(first) == 3 and L.draw(tmp, 1, cfg) == first, "drawing twice gives the same links")
        undrawn = next(x for x in L.frame(tmp) if x not in first)
        refuses(lambda: L.record(tmp, 1, undrawn, "works", "x"), "a link that was not drawn is refused")
        refuses(lambda: L.record(tmp, 1, first[0], "works", " "), "a note is required")
        L.record(tmp, 1, first[0], "works", "the census page")
        L.record(tmp, 1, first[1], "dead", "not found page")
        check(L.check(tmp, 1)[0] == 1, "close fails while one is unrecorded")
        L.record(tmp, 1, first[2], "refused", "human check")
        check(L.check(tmp, 1)[0] == 0, "close passes when all are recorded")
        check("2 of 7 read: 1 work, 1 dead" in L.report(L.load(tmp), cfg), "refused is not counted")
        second = L.draw(tmp, 2, cfg)
        check(first[2] in second and not set(second) & set(first[:2]), "a refused link comes back, read ones do not")
        for x in second:
            L.record(tmp, 2, x, "works", "ok")
        third = L.draw(tmp, 3, cfg)
        check(len(third) == 2, "the last draw stops at the target")
        for x in third:
            L.record(tmp, 3, x, "works", "ok")
        check("COMPLETE" in L.report(L.load(tmp), cfg) and L.draw(tmp, 4, cfg) == []
              and L.check(tmp, 4)[0] == 0, "complete: nothing drawn, nothing owed")
        L.record(tmp, 3, third[0], "different", "corrected")
        check("5 work, 1 dead, 1 show another" in L.report(L.load(tmp), cfg), "the last line for a link counts")
        with open(os.path.join(tmp, L.LOG_NAME), "a") as fh:
            fh.write('{"event": "read"}\n')
        refuses(lambda: L.load(tmp), "a damaged line stops the tool")
    with tempfile.TemporaryDirectory() as tmp:
        build(tmp, asked=False)
        check(L.check(tmp, 1)[0] is None, "a vault that did not ask owes nothing")
    check(abs(L.upper_bound(0, 60) - 0.0487) < 0.0005, "0 bad in 60: at most 4.9%")
    check(abs(L.upper_bound(3, 60) - 0.1240) < 0.002, "3 bad in 60: at most 12.4%")
    print("FAILED" if FAILS else "all passed")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
