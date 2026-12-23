#!/usr/bin/env python3
"""test_scan_log.py: pins `scan_log`.

What is pinned:
  1. a unit is COMPLETE only when every PLANNED image is `read`; no plan, no verdict;
  2. any other status leaves the image open, and never-logged pages are named;
  3. the last status wins, so a page can be reopened as well as closed;
  4. `read` cannot be logged as a range, and a range never downgrades a read page;
  5. an error page saved as .jpg cannot be logged as read, and nothing is written;
  6. spelling a unit with other case or spacing does not split it;
  7. a damaged or cut-off log stops the tool, and is left exactly as it was.
"""
from __future__ import annotations

import contextlib
import io
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.pop("AUTORESEARCH_VAULT", None)   # it would override --vault
import scan_log as S  # noqa: E402

FAILS: list[str] = []


def check(cond, label):
    print(f"  {'ok  ' if cond else 'FAIL'}  {label}")
    if not cond:
        FAILS.append(label)


with tempfile.TemporaryDirectory() as vault:
    log = os.path.join(vault, S.LOG_NAME)

    def run(*args, unit="Mill parish, births 1872"):
        out = io.StringIO()
        argv = ["--vault", vault] + (["--unit", unit] if unit else []) + list(args)
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            try:
                code = S.main(argv)
            except SystemExit as exc:
                code = exc.code
        return code, out.getvalue()

    def read(n, note="no match", *more, **kw):
        return run("--image", str(n), "--status", "read", "--note", note, *more, **kw)

    def raw():
        with open(log, "rb") as fh:
            return fh.read()

    check(run("--show")[0] == 1 and not os.path.exists(log),
          "showing an unknown unit fails and creates nothing")
    read(1)
    code, text = run("--show", "--require-complete")
    check(code == 1 and "NO PLAN" in text, "without a plan nothing is complete")

    run("--plan", "1", "6")
    code, text = run("--show")
    check(code == 0 and "never logged: 2-6" in text and "resume at image 2" in text,
          "the gap is named and the scan resumes at it")

    before = raw()
    check(run("--images", "2", "3", "--status", "read", "--note", "x")[0] == 2
          and raw() == before, "read cannot be logged as a range")
    code, text = run("--images", "1", "4", "--status", "triaged", "--note", "thumbnails")
    check("logged 3 image(s); 1 already read" in text, "a range leaves read pages alone")
    check("triaged: 2-4" in text and "never logged: 5-6" in text,
          "a triaged page is still open")

    for n in range(2, 7):
        read(n)
    check(run("--show", "--require-complete")[0] == 0, "all planned pages read is complete")
    check(run("--show", "--require-complete", unit="MILL parish,  births 1872")[0] == 0,
          "case and spacing do not split a unit")
    run("--image", "3", "--status", "partial", "--note", "ink over the surname")
    code, text = run("--show", "--require-complete")
    check(code == 1 and "partial: 3" in text, "a later status reopens a page")
    read(3)
    run("--image", "9", "--status", "blocked", "--note", "viewer error")
    code, text = run("--show", "--require-complete")
    check(code == 0 and "outside the plan: 9" in text,
          "an open page outside the plan is shown but is not a gap in it")
    run("--plan", "1", "9")
    check(run("--show", "--require-complete")[0] == 1, "a wider plan reopens the unit")

    os.makedirs(os.path.join(vault, "images"))
    with open(os.path.join(vault, "images", "bad.jpg"), "wb") as fh:
        fh.write(b"403 Forbidden")
    with open(os.path.join(vault, "images", "good.jpg"), "wb") as fh:
        fh.write(b"\xff\xd8\xff" + b"x" * 50 + b"\xff\xd9")
    before = raw()
    code, text = read(7, "no match", "--file", "images/bad.jpg")
    check(code == 2 and "403 Forbidden" in text and raw() == before,
          "an error page cannot be logged as read")
    read(7, "act 4", "--file", "images/good.jpg", "--locator", "0abC1D2")
    row = S.load(log)[-1]
    check(row.get("file") == "images/good.jpg" and row.get("locator") == "0abC1D2",
          "a good image is logged with its path and code")

    check(run("--image", "8", "--status", "read")[0] == 2, "a note is required")
    check(run("--plan", "5", "2")[0] == 2, "a backwards range is refused")
    read(1, unit="Mill parish, deaths 1872")
    code, text = run("--list", unit=None)
    check("2 unit(s) logged" in text and "no plan" in text, "--list shows every unit")

    good = raw()
    for damage, label in ((good + b'{"unit": "Mill', "a cut-off last line"),
                          (good + b"not json\n", "a damaged line"),
                          (good + b'{"unit": "M", "image": 1, "status": "seen", "note": "x"}\n',
                           "an unknown status")):
        with open(log, "wb") as fh:
            fh.write(damage)
        code, _ = read(8)
        check(code == 2 and raw() == damage, f"{label} stops the tool and is left alone")

print("FAILED" if FAILS else "all ok")
sys.exit(1 if FAILS else 0)
