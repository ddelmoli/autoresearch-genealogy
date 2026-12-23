#!/usr/bin/env python3
"""test_artifact_check.py: pins `artifact_check`.

What is pinned:
  1. an error page saved under an image name is NOT_MEDIA, plain text and HTML alike,
     and the report quotes what was saved;
  2. an empty file is EMPTY; both of these exit 1;
  3. a cut-off image, a wrong extension and a repeat are reported but exit 0;
  4. bytes after a JPEG's end marker do not make it TRUNCATED;
  5. repeats are found by content, and same-sized different files are not repeats;
  6. zero files checked is not a pass (exit 2).
"""
from __future__ import annotations

import contextlib
import io
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import artifact_check as A  # noqa: E402

FAILS: list[str] = []


def check(cond, label):
    print(f"  {'ok  ' if cond else 'FAIL'}  {label}")
    if not cond:
        FAILS.append(label)


def run(*args):
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        code = A.main(list(args))
    return code, out.getvalue()


JPEG = b"\xff\xd8\xff\xe0" + b"x" * 200 + b"\xff\xd9"
PNG = b"\x89PNG\r\n\x1a\n" + b"x" * 200 + b"IEND\xaeB`\x82"

with tempfile.TemporaryDirectory() as tmp:
    def put(name, data):
        path = os.path.join(tmp, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as fh:
            fh.write(data)
        return path

    def finding(name, data):
        return (A.check_file(put(name, data)) or (None, ""))

    check(finding("one/good.jpg", JPEG)[0] is None, "a real JPEG has no finding")
    check(finding("one/good.PNG", PNG)[0] is None, "extension case does not matter")
    check(finding("one/scan.pdf", b"%PDF-1.4\n...\n%%EOF\n")[0] is None, "a real PDF is fine")
    check(finding("one/padded.jpg", JPEG + b"\0" * 500)[0] is None,
          "padding after the end marker is not truncation")
    code, text = run(os.path.join(tmp, "one"))
    check(code == 0 and "checked 4 file(s)" in text, "a clean folder exits 0")

    kind, detail = finding("two/page.jpg", b"403 Forbidden\n\nRequests are not allowed.")
    check(kind == "NOT_MEDIA" and "403 Forbidden" in detail, "a text error page is caught")
    check(finding("two/page.pdf", b"<!DOCTYPE html><html>Sign in")[0] == "NOT_MEDIA",
          "an HTML page named .pdf is caught")
    check(run(os.path.join(tmp, "two"))[0] == 1, "an error page exits 1")
    check(finding("three/none.jpg", b"")[0] == "EMPTY", "an empty file is caught")
    check(run(os.path.join(tmp, "three"))[0] == 1, "an empty file exits 1")

    check(finding("four/cut.jpg", JPEG[:-2])[0] == "TRUNCATED", "a cut-off JPEG is caught")
    check(finding("four/cut.png", PNG[:-8])[0] == "TRUNCATED", "a cut-off PNG is caught")
    check(finding("four/odd.jpg", PNG)[0] == "WRONG_EXT", "a PNG named .jpg is reported")
    check(run(os.path.join(tmp, "four"))[0] == 0, "advisory findings exit 0")

    a, b = put("five/a.jpg", JPEG), put("five/b.jpg", JPEG)
    c = put("five/c.jpg", JPEG.replace(b"xx", b"yy", 1))
    check(A.duplicate_groups([a, b, c]) == [[a, b]],
          "repeats are matched on content, not on size")
    check("DUPLICATE: 1" in run(os.path.join(tmp, "five"), "--duplicates")[1],
          "--duplicates reports the pair")
    check("DUPLICATE" not in run(os.path.join(tmp, "five"))[1],
          "an unrequested duplicate check is not reported as zero")

    put("six/notes.txt", b"hello")
    code, text = run(os.path.join(tmp, "six"))
    check(code == 2 and "not a pass" in text, "nothing to check is not a pass")
    check(run(os.path.join(tmp, "missing"))[0] == 2, "a missing folder is an error")

print("FAILED" if FAILS else "all ok")
sys.exit(1 if FAILS else 0)
