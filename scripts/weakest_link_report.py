#!/usr/bin/env python3
"""weakest_link_report.py: which weak link holds back the most ancestors?

`evidence_tier` grades each entry on its own records. It says nothing about the
people BETWEEN that entry and the anchor. A well documented ancestor therefore
reads `strong_signal` even when the only line down to the anchor crosses a parent
link nobody has proven. This report measures that second thing.

THE RULE. An ancestor's place in the tree is no stronger than the weakest step
below them. Two things weaken a step:

  a PERSON on the line graded `moderate_signal` or `speculative`
  a parent LINK marked `?`, which holds everyone above it at moderate

Where several lines reach the same ancestor (pedigree collapse), the BEST line
counts, because one sound line is enough.

WHAT DOES NOT WEAKEN A LINE, and why:

  `?` with `adjudicated_why: fs-gap` alone   the link was judged right and only
                                             FamilySearch lacks it
  no `evidence_tier`                         unassessed is not weak; counted apart
  living or unknown people, and the anchors  never graded by a research run

Every other `?` caps, `tree-only` included: a matching tree is not a record.

COLUMNS

  FREES  how many ancestors would reach their own grade if this ONE step were
         settled and nothing else changed. This is the number to rank work by.
  HOLDS  how many are graded above what this step allows, and meet it first on
         the way up. HOLDS well above FREES means more weak steps lie beyond it.

WHAT IT IS NOT. It is not a defect list and it never writes. Stored tiers stay as
they are: they grade the person's own records, and an entry must not be lowered by
hand because of a link below it. A `?` can also be a scholarly doubt that no record
will settle, so read the entry before treating a row as work.

See also keystone_report.py, which asks who is load-bearing and NOT WRITTEN UP. A
long, careful entry with an unproven parent scores zero there and can top the list
here.

usage: weakest_link_report.py [--vault PATH] [--limit N] [--summary]
"""
import argparse
import heapq
import os
import sys
from collections import Counter, namedtuple

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import person_store as PS  # noqa: E402
import vault_config  # noqa: E402

RANK = {"speculative": 1, "moderate_signal": 2, "strong_signal": 3}
LABEL = {1: "speculative", 2: "moderate", 3: "strong"}
TOP = 3
UNPROVEN_LINK = 2

# A step that can weaken a line. `parent` is None when the step is the person.
Step = namedtuple("Step", "person parent")


def own_rank(rec):
    """The entry's own grade, or None when it has none or must not be judged."""
    if rec.life_status in ("living", "unknown"):
        return None
    return RANK.get(rec.evidence_tier)


def link_is_unproven(rec, token):
    """True for a `?` parent token, unless it was judged a FamilySearch gap only."""
    if not token.endswith("?"):
        return False
    judged = {str(a).rstrip("?") for a in (rec.adjudicated or [])}
    if token.rstrip("?") not in judged:
        return True
    # A parent-absence value beside it describes the OTHER parent, not this link.
    why = set(PS.adjudicated_why_values(rec)) - set(PS.PARENT_ABSENCE_WHY)
    return why != {"fs-gap"}


def walk(people, anchors, settled=None):
    """id -> (cap, step): the best grade a place in the tree allows, and the first
    step that lowered it (None when nothing did).

    Widest path: the queue yields the highest cap first, so the first visit to a
    person is by their best line. `settled` is one Step to treat as proven.
    """
    found, n = {}, 0
    queue = [(-TOP, 0, i, a, None) for i, a in enumerate(anchors)]
    heapq.heapify(queue)
    n = len(queue)
    anchor_ids = set(anchors)
    while queue:
        neg, depth, _, pid, step = heapq.heappop(queue)
        if pid in found or pid not in people:
            continue
        cap = -neg
        found[pid] = (cap, step)
        rec = people[pid]
        rank = None if pid in anchor_ids else own_rank(rec)
        if rank is not None and rank < cap and settled != Step(pid, None):
            cap, step = rank, Step(pid, None)
        for token in rec.parents:
            parent = token.rstrip("?")
            up, why = cap, step
            here = Step(pid, parent)
            if up > UNPROVEN_LINK and settled != here and link_is_unproven(rec, token):
                up, why = UNPROVEN_LINK, here
            n += 1
            heapq.heappush(queue, (-up, depth + 1, n, parent, why))
    return found


def held(people, found, anchors):
    """id -> step, for ancestors whose own grade is above what their line allows."""
    out = {}
    for pid, (cap, step) in found.items():
        rank = own_rank(people[pid])
        if pid not in anchors and rank is not None and rank > cap:
            out[pid] = step
    return out


def build(people, anchors):
    """The whole report as data. `people` is id -> PersonRecord."""
    anchors = [a for a in anchors if a in people]
    found = walk(people, anchors)
    back = held(people, found, anchors)
    rows = []
    for step, holds in Counter(back.values()).items():
        after = held(people, walk(people, anchors, settled=step), anchors)
        rows.append({"step": step, "holds": holds, "frees": len(back) - len(after)})
    rows.sort(key=lambda r: (-r["frees"], -r["holds"], r["step"].person,
                             r["step"].parent or ""))
    ancestors = [p for p in found if p not in anchors]
    return {
        "ancestors": len(ancestors),
        "strong": sum(own_rank(people[p]) == TOP for p in ancestors),
        "strong_held": sum(own_rank(people[p]) == TOP for p in back),
        "held": len(back),
        "ungraded": sum(own_rank(people[p]) is None
                        and people[p].life_status not in ("living", "unknown")
                        for p in ancestors),
        "rows": rows,
    }


def anchor_ids(vault, people):
    """Generation 1, by vault id, then by FamilySearch id for an anchor without one."""
    out = []
    for a in vault_config.get_anchor(vault).get("people") or []:
        pid = a.get("id")
        if pid not in people and a.get("fs"):
            pid = next((i for i, r in people.items()
                        if (r.external_ids or {}).get("fs") == a["fs"]), None)
        if pid in people and pid not in out:
            out.append(pid)
    return out


def describe(people, step):
    rec = people[step.person]
    if step.parent is None:
        return f"graded {LABEL[own_rank(rec)]}"
    other = people.get(step.parent)
    text = f"parent link to {other.name if other else '?'} {step.parent} is unproven"
    judged = {str(a).rstrip("?") for a in (rec.adjudicated or [])}
    why = sorted(PS.adjudicated_why_values(rec)) if step.parent in judged else []
    return text + (f" [judged: {', '.join(why)}]" if why else "")


def main(argv=None):
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--vault")
    ap.add_argument("--limit", type=int, default=20, help="rows to print (default 20)")
    ap.add_argument("--summary", action="store_true", help="one line only")
    a = ap.parse_args(argv)

    vault = vault_config.resolve_vault(a.vault)
    people = {r.id: r for r in PS.iter_people(vault) if r.id}
    anchors = anchor_ids(vault, people)
    if not anchors:
        # Zero weak links and no starting point must never look the same.
        print("weakest_link_report: no anchor person found. Set `anchor.people` in "
              "the vault's .autoresearch.json.", file=sys.stderr)
        return 2

    rep = build(people, anchors)
    rows = rep["rows"]
    line = (f"WEAKEST_LINK: {rep['strong_held']} of {rep['strong']} strong direct "
            f"ancestors sit above a weaker step; {len(rows)} steps hold {rep['held']} "
            f"people; {rep['ungraded']} of {rep['ancestors']} ancestors ungraded")
    if a.summary:
        print(line)
        return 0

    print("=== WEAKEST LINKS: the steps holding back the most ancestors ===")
    print(f"    {line}")
    print("    FREES = would reach their own grade if this one step were settled")
    print("    HOLDS = graded above what this step allows, and meet it first")
    print()
    print(f"{'FREES':>5} {'HOLDS':>5}  {'GEN':>3}  {'ID':<9} {'NAME':<32} WHY")
    for r in rows[:a.limit]:
        rec = people[r["step"].person]
        gen = "" if rec.generation is None else rec.generation
        print(f"{r['frees']:>5} {r['holds']:>5}  {gen:>3}  {rec.id:<9} "
              f"{(rec.name or '?')[:32]:<32} {describe(people, r['step'])}")
    print()
    print(f"  {len(rows)} steps; showing {min(a.limit, len(rows))}. Read the entry "
          "first: a `?` may be a doubt no record will settle.")
    print("  Stored tiers are not changed by this report and should not be lowered "
          "to match it.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
