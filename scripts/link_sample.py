#!/usr/bin/env python3
"""link_sample.py: how many of the vault's FamilySearch links no longer work?

WHY IT EXISTS. A vault can cite thousands of FamilySearch records, and a link can die or
come to show another record. Checking them all is not allowed (they are read on their own
pages, one at a time: CLAUDE.method.md, integrity rule 8) and would cost more than it is
worth if few are dead. So a few links chosen at random are read each sitting until a fixed
number has been read. The operator then decides what to do (operator, 28 DEC 2026).

THIS SCRIPT NEVER CONTACTS FAMILYSEARCH. It chooses links and keeps the results. Each page
is opened as a normal page in the operator's signed-in browser.

THE SAMPLE
  who      links cited for deceased people. A link that is also cited for anyone living or
           of unknown status is left out, and so is a link marked `~`.
  order    fixed by a hash of the link, so nobody picks and the order cannot drift. A drawn
           link stays drawn until it is recorded.
  count    `works`, `dead` and `different` are readings and count toward the target.
           `refused` (sign-in, human check, error, restricted) is not a reading: the link
           comes back at the next sitting. A refused page is never a dead link.

  works      the page opens and shows the record the vault cites. A redirect to the same
             record works; give the new address in the note.
  dead       FamilySearch's own page says the record cannot be found
  different  the page opens on a record that is not the one cited

The estimate is about the links in the sample frame, not about FamilySearch profiles, which
are a separate risk (liveness_sweep.py). The log is `link_sample.jsonl` in the vault,
append-only: a correction is another line for the same link, and the last line counts.

It runs only in a vault that asks for it, in .maintenance.json:
    "link_sample": {"per_session": 5, "target": 60}

Usage (AUTORESEARCH_VAULT set, or --vault):
    link_sample.py --session N --draw
    link_sample.py --session N --record fs:1:1:XXXX-XXX --outcome works --note "what it shows"
    link_sample.py --session N --check      0 done or not due, 1 not drawn or not recorded
    link_sample.py --report
"""
from __future__ import annotations

import argparse
import fcntl
import hashlib
import json
import os
import re
import sys
from datetime import date

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPT_DIR)

import harvest_sources as H  # noqa: E402
import person_store  # noqa: E402
import vault_config  # noqa: E402

LOG_NAME = "link_sample.jsonl"
READINGS = ("works", "dead", "different")
OUTCOMES = READINGS + ("refused",)
LINK_RE = re.compile(r"fs:(?:ark:/61903/)?([13]:1:[A-Z0-9-]+)\Z")


class LinkSampleError(Exception):
    pass


def config(vault: str) -> dict | None:
    """The vault's settings, or None when it has not asked for the sample."""
    path = os.path.join(vault, ".maintenance.json")
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as fh:
        cfg = json.load(fh).get("link_sample")
    if not cfg:
        return None
    out = {"per_session": cfg.get("per_session", 5), "target": cfg.get("target", 60)}
    if not all(type(v) is int and v > 0 for v in out.values()):
        raise LinkSampleError("link_sample: per_session and target must be whole numbers above 0")
    return out


def frame(vault: str) -> dict[str, dict]:
    """link -> who cites it and how, for links cited only for deceased people."""
    found: dict[str, dict] = {}
    barred: set[str] = set()
    for rec, _path, _line, block in person_store.iter_entry_blocks(vault):
        for token in set(H.record_locators(block)):
            match = LINK_RE.match(token)
            if not match:
                continue
            link = "fs:" + match[1]
            if rec.life_status != "deceased":
                barred.add(link)
                continue
            cited = next((ln.strip() for ln in block.splitlines() if match[1] in ln), "")
            found.setdefault(link, {"person": rec.id, "name": rec.name, "cited": cited})
    return {link: who for link, who in found.items() if link not in barred}


def url(link: str) -> str:
    return "https://www.familysearch.org/ark:/61903/" + link[len("fs:"):]


def _parse(text: str) -> list[dict]:
    rows = []
    for number, line in enumerate(text.splitlines(), 1):
        try:
            row = json.loads(line)
            ok = (type(row["session"]) is int and LINK_RE.match(row["link"])
                  and (row["event"] == "drawn" or (row["event"] == "read" and row["outcome"] in OUTCOMES)))
        except (ValueError, KeyError, TypeError):
            ok = False
        if not ok:
            raise LinkSampleError(f"{LOG_NAME}: line {number} is damaged. Repair it by hand first.")
        rows.append(row)
    return rows


def load(vault: str) -> list[dict]:
    path = os.path.join(vault, LOG_NAME)
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as fh:
        return _parse(fh.read())


def append(vault: str, make_rows) -> list[dict]:
    """Append make_rows(existing rows) under a lock."""
    with open(os.path.join(vault, LOG_NAME), "a+", encoding="utf-8") as fh:
        fcntl.flock(fh, fcntl.LOCK_EX)
        fh.seek(0)
        rows = make_rows(_parse(fh.read()))
        fh.write("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
    return rows


def results(rows: list[dict]) -> dict[str, dict]:
    """link -> its last reading."""
    return {r["link"]: r for r in rows if r["event"] == "read"}


def readings(rows: list[dict]) -> dict[str, dict]:
    return {k: r for k, r in results(rows).items() if r["outcome"] in READINGS}


def open_links(rows: list[dict], session: int) -> list[str]:
    """Links drawn for this sitting that have no outcome from it."""
    drawn = [r["link"] for r in rows if r["event"] == "drawn" and r["session"] == session]
    done = {r["link"] for r in rows if r["event"] == "read" and r["session"] == session}
    return [link for link in dict.fromkeys(drawn) if link not in done]


def draw(vault: str, session: int, cfg: dict) -> list[str]:
    """This sitting's links. Drawing twice for one sitting returns the same links."""
    links = sorted(frame(vault), key=lambda link: hashlib.sha256(link.encode()).hexdigest())

    def make(rows):
        if any(r["event"] == "drawn" and r["session"] == session for r in rows):
            return []
        read = readings(rows)
        take = min(cfg["per_session"], cfg["target"] - len(read))
        chosen = [link for link in links if link not in read][:max(0, take)]
        return [{"event": "drawn", "session": session, "link": link,
                 "date": date.today().isoformat()} for link in chosen]

    append(vault, make)
    return open_links(load(vault), session)


def record(vault: str, session: int, link: str, outcome: str, note: str) -> None:
    match = LINK_RE.match(link)
    if not match:
        raise LinkSampleError(f"{link}: not a FamilySearch record link")
    link = "fs:" + match[1]
    if not note.strip():
        raise LinkSampleError("--note must say what the page showed")

    def make(rows):
        if not any(r["event"] == "drawn" and r["session"] == session and r["link"] == link
                   for r in rows):
            raise LinkSampleError(f"{link} was not drawn for sitting {session}. A link that "
                                  "was not drawn at random would bias the estimate.")
        return [{"event": "read", "session": session, "link": link, "outcome": outcome,
                 "note": note.strip(), "date": date.today().isoformat()}]

    append(vault, make)


def upper_bound(bad: int, n: int) -> float:
    """The highest rate that fits the sample, at 95% confidence (exact binomial)."""
    if n == 0 or bad >= n:
        return 1.0
    low, high = bad / n, 1.0
    for _ in range(50):
        p = (low + high) / 2
        term = total = (1 - p) ** n
        for k in range(1, bad + 1):
            term *= (n - k + 1) / k * p / (1 - p)
            total += term
        low, high = (p, high) if total > 0.05 else (low, p)
    return high


def report(rows: list[dict], cfg: dict) -> str:
    last = results(rows)
    count = {o: sum(r["outcome"] == o for r in last.values()) for o in OUTCOMES}
    n = sum(count[o] for o in READINGS)
    bad = count["dead"] + count["different"]
    text = (f"Link-Sample: {n} of {cfg['target']} read: {count['works']} work, "
            f"{count['dead']} dead, {count['different']} show another record")
    if count["refused"]:
        text += f"; {count['refused']} refused and not counted"
    if n >= cfg["target"]:
        text += (f". COMPLETE: {bad / n:.0%} bad in the sample, and probably no more than "
                 f"{upper_bound(bad, n):.0%} of all sampled-from links. Give this to the "
                 "operator, who decides what happens next. Nothing more is drawn")
    return text + "."


def check(vault: str, session: int) -> tuple[int | None, str]:
    """(code, message) for session_close: None not asked for, 0 done, 1 owed."""
    cfg = config(vault)
    if cfg is None:
        return None, "this vault has not asked for a link sample"
    rows = load(vault)
    drawn = any(r["event"] == "drawn" and r["session"] == session for r in rows)
    owed = open_links(rows, session)
    if owed:
        return 1, f"{len(owed)} drawn link(s) not recorded: {', '.join(owed)}"
    if not drawn and len(readings(rows)) < cfg["target"] and len(readings(rows)) < len(frame(vault)):
        return 1, f"not drawn: link_sample.py --session {session} --draw"
    return 0, report(rows, cfg)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--vault")
    ap.add_argument("--session", type=int)
    what = ap.add_mutually_exclusive_group(required=True)
    what.add_argument("--draw", action="store_true")
    what.add_argument("--record", metavar="LINK")
    what.add_argument("--check", action="store_true")
    what.add_argument("--report", action="store_true")
    ap.add_argument("--outcome", choices=OUTCOMES)
    ap.add_argument("--note", default="")
    args = ap.parse_args()
    if not args.report and args.session is None:
        ap.error("--session N is needed")
    if args.record and not args.outcome:
        ap.error("--record needs --outcome")
    vault = vault_config.resolve_vault(args.vault)
    try:
        cfg = config(vault)
        if args.check:
            code, message = check(vault, args.session)
            print(message)
            return code or 0
        if cfg is None:
            print("link_sample: off. Add a `link_sample` block to .maintenance.json to use it.")
            return 0
        if args.record:
            record(vault, args.session, args.record, args.outcome, args.note)
        elif args.draw:
            links = draw(vault, args.session, cfg)
            people = frame(vault)
            for link in links:
                who = people.get(link, {"name": "no longer cited", "person": "", "cited": ""})
                print(f"{link}\n  open:  {url(link)}\n  for:   {who['name']} {who['person']}"
                      f"\n  cited: {who['cited'][:300]}")
            if links:
                print("Open each as a normal page in the signed-in browser, one at a time. If "
                      "FamilySearch refuses one, stop and record the rest as refused.")
        print(report(load(vault), cfg))
    except LinkSampleError as exc:
        print(f"link_sample: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
