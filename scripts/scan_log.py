#!/usr/bin/env python3
"""scan_log.py: which pages of an unindexed register have actually been read?

WHY IT EXISTS. "No entry for X in the 1826 marriages" is a claim about every page of that
volume, and prose in a session log cannot be checked for the page that was skipped,
blurred, or never downloaded. This keeps one line per image, so a gap is COMPUTED rather
than remembered, and an interrupted scan resumes at the right page.

THE MODEL
  unit     one volume and one question, named the same way every time:
           "Mill parish, births 1872"
  plan     the first and last image number that must be read. Without a plan the tool
           reports what was read and never calls a unit complete.
  image    a whole number (the viewer frame or page number). An archive's own page code
           goes in --locator, because codes have no order and gaps need one.
  status   read        inspected in full at reading size; the note says what was found,
                       or "no match"
           partial     some of the page could not be read
           unreadable  the page is there and cannot be read
           blocked     the page could not be opened
           triaged     seen only as a thumbnail, contact sheet or machine text
           skipped     passed over on purpose
  Only `read` closes an image. The LAST status logged for an image is its status.

Two refusals carry the design:
  1. `read` is logged ONE IMAGE AT A TIME. A range may be marked triaged, blocked or
     skipped in one go; a range marked "read" is exactly the claim this file exists to
     stop. A range entry also never downgrades an image already logged as read.
  2. `--file` checks the saved image with `artifact_check` first, so an error page saved
     under a .jpg name cannot be logged as read.

A complete unit proves that its pages were read. It does not prove that the volume is
complete, or that the event was registered there.

The log is `scan_log.jsonl` at the top of the vault, append-only. A correction is another
line, never an edit. A damaged line stops the tool and is named; it is never skipped.

The per-image log with a gap report comes from `scan_log.py` in
github.com/sliday/genealogy-research (MIT License). This is a separate implementation.

Usage (AUTORESEARCH_VAULT set, or --vault):
    scan_log.py --unit "Mill parish, births 1872" --plan 1 40
    scan_log.py --unit "Mill parish, births 1872" --image 3 --status read --note "no match"
    scan_log.py --unit "Mill parish, births 1872" --image 4 --status read \\
                --file images/mill-004.jpg --locator 0abC1D2 --note "act 9, target family"
    scan_log.py --unit "Mill parish, births 1872" --images 5 20 --status triaged \\
                --note "contact sheet only"
    scan_log.py --unit "Mill parish, births 1872" --show
    scan_log.py --unit "Mill parish, births 1872" --show --require-complete
    scan_log.py --list
"""
from __future__ import annotations

import argparse
import fcntl
import json
import os
import sys
from datetime import datetime

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPT_DIR)

import artifact_check  # noqa: E402
import vault_config  # noqa: E402

LOG_NAME = "scan_log.jsonl"
STATUSES = ("read", "partial", "unreadable", "blocked", "triaged", "skipped")
MAX_SPAN = 5000   # one volume; a longer range is a typing slip


class ScanLogError(Exception):
    pass


def unit_key(name: str) -> str:
    """Case and spacing must not split one volume into two half-read ones."""
    return " ".join(name.split()).casefold()


def _is_int(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def _check_row(row) -> None:
    if not isinstance(row, dict) or not isinstance(row.get("unit"), str) \
            or not row["unit"].strip():
        raise ValueError("no unit")
    if "plan" in row:
        plan = row["plan"]
        if not (isinstance(plan, list) and len(plan) == 2
                and all(map(_is_int, plan)) and plan[0] <= plan[1]):
            raise ValueError("bad plan")
        return
    if not _is_int(row.get("image")):
        raise ValueError("bad image number")
    if row.get("status") not in STATUSES:
        raise ValueError("unknown status")
    if not isinstance(row.get("note"), str) or not row["note"].strip():
        raise ValueError("no note")


def _parse(data: bytes, path: str) -> list[dict]:
    if data and not data.endswith(b"\n"):
        raise ScanLogError(f"{path}: the last line is cut off. Repair it by hand first.")
    rows = []
    for number, line in enumerate(data.splitlines(), 1):
        try:
            row = json.loads(line.decode("utf-8"))
            _check_row(row)
        except ValueError as exc:
            raise ScanLogError(f"{path}: line {number} is damaged ({exc}).") from None
        rows.append(row)
    return rows


def load(path: str) -> list[dict]:
    if not os.path.exists(path):
        return []
    with open(path, "rb") as fh:
        return _parse(fh.read(), path)


def append(path: str, make_rows) -> list[dict]:
    """Append `make_rows(existing)` under a lock; validates old AND new lines first."""
    with open(path, "a+b") as fh:
        fcntl.flock(fh, fcntl.LOCK_EX)
        fh.seek(0)
        rows = make_rows(_parse(fh.read(), path))
        for row in rows:
            _check_row(row)
        fh.write("".join(json.dumps(r, ensure_ascii=False) + "\n"
                         for r in rows).encode("utf-8"))
        fh.flush()
        os.fsync(fh.fileno())
    return rows


def spans(numbers) -> list[tuple[int, int]]:
    out: list[tuple[int, int]] = []
    for n in sorted(set(numbers)):
        if out and n == out[-1][1] + 1:
            out[-1] = (out[-1][0], n)
        else:
            out.append((n, n))
    return out


def fmt(numbers) -> str:
    return ", ".join(str(a) if a == b else f"{a}-{b}" for a, b in spans(numbers))


def summarize(rows, unit: str) -> dict | None:
    """Current state of one unit, or None when it has never been logged."""
    key, name, plan, last, images = unit_key(unit), None, None, None, {}
    for row in rows:
        if unit_key(row["unit"]) != key:
            continue
        name = name or row["unit"]
        if "plan" in row:
            plan = tuple(row["plan"])
        else:
            images[row["image"]] = row
            last = row
    if name is None:
        return None
    wanted = set(range(plan[0], plan[1] + 1)) if plan else set()
    read = {n for n, r in images.items() if r["status"] == "read"}
    return {
        "unit": name, "plan": plan, "images": images, "last": last,
        "read": read,
        "open": {n: r for n, r in images.items() if r["status"] != "read"},
        "unlogged": wanted - set(images),
        "outside": set(images) - wanted if plan else set(),
        # Judged on the PLAN only: an extra page left open outside it is reported,
        # but it is not a hole in the range that was promised.
        "complete": bool(plan) and wanted <= read,
    }


def next_image(state) -> int | None:
    if not state["plan"]:
        return None
    todo = set(range(state["plan"][0], state["plan"][1] + 1)) - state["read"]
    return min(todo, default=None)


def report(state) -> str:
    lines = [state["unit"]]
    if state["plan"]:
        a, b = state["plan"]
        in_plan = sum(a <= n <= b for n in state["read"])
        lines.append(f"  plan: images {a}-{b} ({b - a + 1}); read {in_plan}")
    else:
        lines.append(f"  plan: none set; read {len(state['read'])}")
    if state["unlogged"]:
        lines.append(f"  never logged: {fmt(state['unlogged'])}")
    for status in STATUSES[1:]:
        group = [n for n, r in state["open"].items() if r["status"] == status]
        if group:
            lines.append(f"  {status}: {fmt(group)}")
    if state["outside"]:
        lines.append(f"  outside the plan: {fmt(state['outside'])}")
    if state["last"]:
        lines.append(f"  last: image {state['last']['image']}, {state['last']['status']}, "
                     f"{state['last']['at'] if 'at' in state['last'] else 'undated'}: "
                     f"{state['last']['note']}")
    if state["complete"]:
        lines.append("  COMPLETE: every planned image has been read.")
    elif state["plan"]:
        lines.append(f"  INCOMPLETE: resume at image {next_image(state)}. "
                     "A negative covers only the images read.")
    else:
        lines.append("  NO PLAN: set one with --plan FIRST LAST before calling this volume "
                     "searched.")
    return "\n".join(lines)


def _saved_file(vault: str, given: str) -> str:
    """Vault-relative path of a good image, or raise."""
    given = os.path.expanduser(given)
    full = given if os.path.isabs(given) else os.path.join(vault, given)
    if not os.path.isfile(full) and os.path.isfile(given):
        full = os.path.abspath(given)
    if not os.path.isfile(full):
        raise ScanLogError(f"no such file: {given}")
    hit = artifact_check.check_file(full)
    # A cut-off image is still partly legible, but it was not seen whole.
    if hit and hit[0] in ("NOT_MEDIA", "EMPTY", "TRUNCATED"):
        raise ScanLogError(f"{given} is not a usable image ({hit[0]}: {hit[1]}). "
                           "Download it again, or log it as blocked without --file.")
    rel = os.path.relpath(os.path.realpath(full), os.path.realpath(vault))
    return full if rel.startswith("..") else rel


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--vault")
    ap.add_argument("--unit", help="volume and question, worded the same way every time")
    what = ap.add_mutually_exclusive_group(required=True)
    what.add_argument("--list", action="store_true", help="every unit and its state")
    what.add_argument("--show", action="store_true", help="what is read and what is open")
    what.add_argument("--plan", nargs=2, type=int, metavar=("FIRST", "LAST"))
    what.add_argument("--image", type=int, metavar="N")
    what.add_argument("--images", nargs=2, type=int, metavar=("FIRST", "LAST"),
                      help="a range, for any status except read")
    ap.add_argument("--status", choices=STATUSES)
    ap.add_argument("--note", help="what was found, or why the page is still open")
    ap.add_argument("--locator", help="the archive's own page code or ARK")
    ap.add_argument("--file", help="the saved image; checked before it is logged")
    ap.add_argument("--require-complete", action="store_true",
                    help="with --show, exit 1 unless every planned image is read")
    args = ap.parse_args(argv)

    logging = args.image is not None or args.images is not None
    if not args.list and not (args.unit or "").strip():
        ap.error("--unit is required")
    if logging and not (args.status and (args.note or "").strip()):
        ap.error("logging an image needs --status and --note")
    if not logging and (args.status or args.note or args.locator or args.file):
        ap.error("--status, --note, --locator and --file go with --image or --images")
    if args.images and (args.file or args.locator):
        ap.error("--file and --locator describe one image; use --image")
    if args.images and args.status == "read":
        ap.error("read is logged one image at a time; use --image")
    if args.require_complete and not args.show:
        ap.error("--require-complete goes with --show")
    if args.image is not None and args.image < 0:
        ap.error("image numbers cannot be negative")
    for pair in (args.plan, args.images):
        if pair and (pair[0] < 0 or pair[0] > pair[1] or pair[1] - pair[0] >= MAX_SPAN):
            ap.error(f"give FIRST then LAST, at most {MAX_SPAN} images")

    vault = vault_config.resolve_vault(args.vault)
    if not os.path.isdir(vault):
        print(f"scan_log: no such vault: {vault}", file=sys.stderr)
        return 2
    path = os.path.join(vault, LOG_NAME)
    try:
        if args.list:
            rows = load(path)
            names = dict.fromkeys(unit_key(r["unit"]) for r in rows)
            for key in names:
                s = summarize(rows, key)
                verdict = ("COMPLETE" if s["complete"] else
                           f"resume at {next_image(s)}" if s["plan"] else "no plan")
                size = s["plan"][1] - s["plan"][0] + 1 if s["plan"] else "?"
                print(f"{s['unit']}: read {len(s['read'])} of {size}, "
                      f"open {len(s['open'])}, {verdict}")
            print(f"{len(names)} unit(s) logged")
            return 0

        if args.show:
            state = summarize(load(path), args.unit)
            if state is None:
                print(f"never logged: {args.unit}", file=sys.stderr)
                return 1
            print(report(state))
            return 1 if args.require_complete and not state["complete"] else 0

        base = {"at": datetime.now().astimezone().isoformat(timespec="seconds"),
                "unit": " ".join(args.unit.split())}
        extra = {}
        if args.locator:
            extra["locator"] = args.locator
        if args.file:
            extra["file"] = _saved_file(vault, args.file)

        def make(existing):
            if args.plan:
                return [{**base, "plan": list(args.plan)}]
            if args.image is not None:
                numbers = [args.image]
            else:
                state = summarize(existing, args.unit)
                done = state["read"] if state else set()
                numbers = [n for n in range(args.images[0], args.images[1] + 1)
                           if n not in done]
            return [{**base, "image": n, "status": args.status,
                     "note": args.note.strip(), **extra} for n in numbers]

        written = append(path, make)
        if args.images:
            kept = args.images[1] - args.images[0] + 1 - len(written)
            print(f"logged {len(written)} image(s)" +
                  (f"; {kept} already read, left alone" if kept else ""))
        print(report(summarize(load(path), args.unit)))
        return 0
    except ScanLogError as exc:
        print(f"scan_log: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
