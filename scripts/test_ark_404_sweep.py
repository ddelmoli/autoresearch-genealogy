#!/usr/bin/env python3
"""test_ark_404_sweep.py: the sweep never sends a request to FamilySearch.

What is pinned:
  1. familysearch.org and every address under it are refused, however written;
  2. the command stops with exit 2 before a browser is started;
  3. an id cannot turn an allowed address into a FamilySearch one;
  4. another host still works, and the control pair still stops a blind detector.
No browser is started and nothing is sent.
"""
from __future__ import annotations

import contextlib
import io
import os
import sys
import tempfile
from types import SimpleNamespace

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ark_404_sweep as S  # noqa: E402

FAILS: list[str] = []
SENT: list[str] = []


def check(cond, label):
    print(f"  {'ok  ' if cond else 'FAIL'}  {label}")
    if not cond:
        FAILS.append(label)


def fake_run(cmd, **_):
    SENT.append(cmd[-1])
    page = "Page Not Found" if cmd[-1].endswith("dead") else "a record"
    return SimpleNamespace(stdout=(page + " " * 600).encode())


def sweep(prefix, tmp, dead_text="page not found"):
    ids = os.path.join(tmp, "ids.txt")
    with open(ids, "w") as fh:
        fh.write("one\ntwo-dead\n")
    out = os.path.join(tmp, "out.csv")
    sys.argv = ["ark_404_sweep.py", "--list", ids, "--url-prefix", prefix, "--dead-text", dead_text,
                "--control-dead", "dead", "--control-live", "live", "--out", out]
    with contextlib.redirect_stderr(io.StringIO()):
        code = S.main()
    text = open(out).read() if os.path.exists(out) else ""
    return code, text


def main():
    S.subprocess = SimpleNamespace(run=fake_run, TimeoutExpired=TimeoutError)
    for url in ("https://www.familysearch.org/ark:/61903/", "https://familysearch.org/",
                "HTTPS://WWW.FamilySearch.ORG/x", "https://api.familysearch.org/",
                "https://familysearch.org./", "https://user" + "@www.familysearch.org:443/", "archive.org/x"):
        check(S.refused_host(url) is not None, f"refused: {url}")
    for url in ("https://archive.example.org/", "https://notfamilysearch.org/",
                "https://archive.example.org/?from=familysearch.org"):
        check(S.refused_host(url) is None, f"allowed: {url}")
    with tempfile.TemporaryDirectory() as tmp:
        code, text = sweep("https://www.familysearch.org/ark:/61903/1:1:", tmp)
        check(code == 2 and not text and not SENT, "FamilySearch: exit 2, nothing sent, no file")
    try:
        S.render("@www.familysearch.org/x", SimpleNamespace(url_prefix="https://archive.example.org"))
        check(False, "an id that changes the host is refused")
    except ValueError:
        check(not SENT, "an id that changes the host is refused")
    with tempfile.TemporaryDirectory() as tmp:
        code, text = sweep("https://archive.example.org/", tmp)
        check(code == 0 and "one,live" in text and "two-dead,dead" in text, "another host is swept")
    with tempfile.TemporaryDirectory() as tmp:
        code, text = sweep("https://archive.example.org/", tmp, dead_text="wording never shown")
        check(code == 2 and not text, "a detector that misses the dead control stops the run")
    print("FAILED" if FAILS else "all passed")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
