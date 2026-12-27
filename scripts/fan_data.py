#!/usr/bin/env python3
"""fan_data.py: the tree behind a live fan chart, as one JSON file.

The live events (`scripts/visualizer_events.py`) say who is being worked. A fan chart
also needs the tree they sit in. This writes it, from the vault, read-only:

  centre    the children of the anchors, or nobody for a vault with none recorded
  anchors   Generation 1
  people    every direct ancestor and anchor: parents (with `confirmed`), steps from
            the nearest anchor, sex, evidence tier, and the date they were added
  nearest   for everyone else, the direct ancestor closest to them by parent, child
            and marriage links, so work on a cousin still has a place on the chart
  unlinked  ids of deceased people no such link reaches. A reader needs the list: an id
            in none of these three is private or newer than the file, and must not be named

DATES ADDED come from the vault's own git history: the first commit whose person
record carries the id. Nothing is stored on the entry. An id can be younger than the
entry it names, because ids were once assigned in bulk to people already recorded.
So a commit that REPLACES a record line, and the first commit of all, only prove the
person was there BY that date: those carry `added_exact: false`. Draw them as already
present, never as arriving that day. A re-minted id keeps the date of the id it
replaced. With no git history, `added` is null.

PRIVACY. A person who is not `deceased` is a slot on the chart and nothing else: id,
parents, steps and `private: true`, with no name, date, sex or tier. They are left out
of `nearest`. The file still describes a private tree: by default it goes beside the
event stream, which git ignores. Never publish it as it is.

Usage (AUTORESEARCH_VAULT set, or --vault):
    fan_data.py                 write .claude/visualizer/fan.json and print a summary
    fan_data.py --out FILE      write somewhere else
"""
import argparse
import datetime as dt
import json
import pathlib
import re
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import person_store as PS  # noqa: E402
import vault_config  # noqa: E402
import visualizer_events as ve  # noqa: E402

ID_IN_META = re.compile(r"[{,]\s*id:\s*['\"]?(P-[0-9A-Za-z]+)")
ID_IN_FRONTMATTER = re.compile(r"^id:\s*['\"]?(P-[0-9A-Za-z]+)")


def _record_line(text):
    """(is a person's record line, its id or None)"""
    if re.match(r"\s*-\s*meta:", text):
        m = ID_IN_META.search(text)
        return True, m and m.group(1)
    m = ID_IN_FRONTMATTER.match(text)
    return bool(m), m and m.group(1)


def dates_from_log(lines):
    """id -> (ISO date, exact). `lines` is `git log --reverse -p --unified=0` with
    each commit headed `commit-date YYYY-MM-DD`."""
    first, date, commits = {}, None, 0
    removed, added = [], []

    def flush():
        # Within one hunk the nth new record line replaces the nth old one.
        for n, new in enumerate(added):
            if not new or new in first:
                continue
            if n < len(removed):
                first[new] = first.get(removed[n]) or (date, False)
            else:
                first[new] = (date, commits > 1)
        removed.clear()
        added.clear()

    for line in lines:
        if line.startswith("commit-date "):
            flush()
            date, commits = line.split(" ", 1)[1].strip(), commits + 1
        elif line.startswith(("@@", "diff --git ")):
            flush()
        elif line[:1] in "+-" and not line.startswith(("+++", "---")):
            is_record, pid = _record_line(line[1:])
            if is_record:
                (added if line[0] == "+" else removed).append(pid)
    flush()
    return first


def dates_added(vault):
    vault = pathlib.Path(vault).resolve()
    try:
        top = subprocess.run(["git", "-C", str(vault), "rev-parse", "--show-toplevel"],
                             capture_output=True, text=True, check=True).stdout.strip()
        if pathlib.Path(top).resolve() != vault:
            return {}                # another repository's history is not the vault's
        out = subprocess.run(
            ["git", "-C", str(vault), "log", "--reverse", "--no-ext-diff", "--no-color",
             "--no-renames", "--format=commit-date %ad", "--date=short", "-p", "--unified=0", "--", "*.md"],
            capture_output=True, text=True, errors="replace", check=True).stdout
    except (OSError, subprocess.CalledProcessError):
        return {}
    return dates_from_log(out.splitlines())


def _ids(tokens):
    return [str(t).rstrip("?") for t in tokens or []]


def build(people, anchors, added):
    """The file as data. `people` is id -> PersonRecord."""
    anchors = [a for a in anchors if a in people]
    steps, order = {a: 0 for a in anchors}, list(anchors)
    for pid in order:                # breadth first, so the first visit is the shortest
        for p in _ids(people[pid].parents):
            if p in people and p not in steps:
                steps[p] = steps[pid] + 1
                order.append(p)

    links = {pid: set() for pid in people}
    for pid, r in people.items():
        for other in _ids(r.parents) + _ids(r.spouse):
            if other in people:
                links[pid].add(other)
                links[other].add(pid)
    near, queue = {pid: pid for pid in order}, list(order)
    for pid in queue:
        for other in sorted(links[pid]):
            if other not in near:
                near[other] = near[pid]
                queue.append(other)

    def is_private(pid):
        return people[pid].life_status != "deceased"

    rows = {}
    for pid in order:
        r = people[pid]
        row = {"steps": steps[pid],
               "parents": [{"id": t.rstrip("?"), "confirmed": not t.endswith("?")}
                           for t in map(str, r.parents or []) if t.rstrip("?") in people]}
        if is_private(pid):
            row["private"] = True
        else:
            date, exact = added.get(pid, (None, False))
            row.update(name=(r.name or pid).split(" [", 1)[0].strip(), generation=r.generation,
                       sex=PS.sex(r), tier=r.evidence_tier, added=date, added_exact=exact)
        rows[pid] = row
    centre = [pid for pid, r in people.items() if set(_ids(r.parents)) & set(anchors)]
    return {"generated": dt.datetime.now().isoformat(timespec="seconds"),
            "centre": [{"id": c, "private": True} if is_private(c) else
                       {"id": c, "name": people[c].name} for c in centre],
            "anchors": anchors, "people": rows,
            "nearest": {p: d for p, d in near.items() if p not in steps and not is_private(p)},
            "unlinked": sorted(p for p in people if p not in near and not is_private(p))}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--vault")
    ap.add_argument("--out", type=pathlib.Path, default=ve.VIS_DIR / "fan.json")
    a = ap.parse_args(argv)
    vault = vault_config.resolve_vault(a.vault)
    people = {r.id: r for r in PS.iter_people(vault) if r.id}
    anchors = [p.get("id") for p in (vault_config.get_anchor(vault) or {}).get("people") or []]
    data = build(people, anchors, dates_added(vault))
    if not data["anchors"]:
        print("fan_data: no anchor person found. Set `anchor.people` in the vault's "
              ".autoresearch.json.", file=sys.stderr)
        return 2
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    rows = data["people"].values()
    placed = len(data["nearest"])
    others = sum(1 for i, r in people.items() if i not in data["people"] and r.life_status == "deceased")
    print(f"fan_data: {len(rows)} people on the fan ({sum('private' in r for r in rows)} private slots), "
          f"{len(data['centre'])} at the centre")
    print(f"  added: {sum(bool(r.get('added_exact')) for r in rows)} dated, "
          f"{sum(bool(r.get('added')) and not r['added_exact'] for r in rows)} known only as already there, "
          f"{sum('added' in r and not r['added'] for r in rows)} undated")
    print(f"  others: {placed} of {others} deceased people have a nearest direct ancestor")
    print(f"  wrote {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
