#!/usr/bin/env python3
"""artifact_check.py: is each saved scan really the image its name says it is?

WHY IT EXISTS. An archive that refuses a download often answers with a short text or
HTML error, and a download script saves that answer under the `.jpg` name it asked for.
The folder then holds the right NUMBER of files, a session log counts them as pages on
disk, and a "found nothing" is drawn from pages nobody ever saw. Measured 22 DEC 2026 on
a live vault: seven register pages were saved copies of the same "403 Forbidden" message,
and a log had counted four of them as images held.

The manual version of this check was already written down in `workflows/ocr-pipeline.md`.
Nothing ran it, which is why this is a script.

FINDINGS
  NOT_MEDIA    the bytes are not any known image or PDF (an error page, usually)   exit 1
  EMPTY        a zero-byte file                                                    exit 1
  TRUNCATED    a JPEG, PNG or PDF whose end marker is missing (a cut-off download)  advisory
  WRONG_EXT    a real image whose extension names a different format               advisory
  DUPLICATE    byte-identical files (`--duplicates`; reads every byte)             advisory

WHAT A CLEAN RESULT DOES NOT SAY. It never shows that the image is the page you meant to
save, or that anyone has read it. The first needs eyes on the page; the second is
`scan_log.py`.

The idea of checking a file's leading bytes and reporting repeats comes from
`hash_artifact.py` in github.com/sliday/genealogy-research (MIT License). This is a
separate implementation.

Usage:
    AUTORESEARCH_VAULT=/path/to/vault python3 scripts/artifact_check.py
    python3 scripts/artifact_check.py path/to/folder path/to/page.jpg
    ... --duplicates     also report byte-identical files
    ... --json           machine-readable output

With no path it checks every image and PDF in the vault. Read-only.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from collections import defaultdict

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPT_DIR)

import vault_config  # noqa: E402

EXPECTED = {
    ".jpg": "jpeg", ".jpeg": "jpeg", ".png": "png", ".pdf": "pdf",
    ".tif": "tiff", ".tiff": "tiff", ".gif": "gif", ".webp": "webp",
    ".heic": "heif", ".heif": "heif", ".jp2": "jp2",
}
HARD = ("NOT_MEDIA", "EMPTY")
ORDER = ("NOT_MEDIA", "EMPTY", "TRUNCATED", "WRONG_EXT", "DUPLICATE")
HEAD = 1024      # a PDF header may legally sit anywhere in the first 1024 bytes
TAIL = 4096      # cameras and viewers append padding or metadata after the end marker


def kind_of(head: bytes) -> str | None:
    """The media format these leading bytes belong to, or None."""
    if head.startswith(b"\xff\xd8\xff"):
        return "jpeg"
    if head.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if head.startswith((b"II*\x00", b"MM\x00*", b"II+\x00", b"MM\x00+")):
        return "tiff"
    if head.startswith((b"GIF87a", b"GIF89a")):
        return "gif"
    if head[:4] == b"RIFF" and head[8:12] == b"WEBP":
        return "webp"
    if head[4:8] == b"ftyp" and head[8:12] in (
            b"heic", b"heix", b"hevc", b"heim", b"heis", b"mif1", b"msf1"):
        return "heif"
    if head.startswith((b"\x00\x00\x00\x0cjP  \r\n\x87\n", b"\xff\x4f\xff\x51")):
        return "jp2"
    if b"%PDF-" in head:
        return "pdf"
    return None


def _excerpt(head: bytes) -> str:
    """The first words of a non-image, so the report says WHAT was saved instead."""
    text = head.decode("utf-8", "replace")
    text = "".join(c if c.isprintable() else " " for c in text)
    return " ".join(text.split())[:80]


def check_file(path: str) -> tuple[str, str] | None:
    """(finding, detail) for one file, or None when nothing is wrong with it."""
    size = os.path.getsize(path)
    if size == 0:
        return "EMPTY", "0 bytes"
    with open(path, "rb") as fh:
        head = fh.read(HEAD)
        fh.seek(max(0, size - TAIL))
        tail = fh.read()
    kind = kind_of(head)
    if kind is None:
        return "NOT_MEDIA", f"{size} bytes, begins: {_excerpt(head)!r}"
    if (kind == "jpeg" and b"\xff\xd9" not in tail
            or kind == "png" and b"IEND" not in tail
            or kind == "pdf" and b"%%EOF" not in tail):
        return "TRUNCATED", f"{kind}, {size} bytes, no end marker"
    want = EXPECTED.get(os.path.splitext(path)[1].lower())
    if want and want != kind:
        return "WRONG_EXT", f"named as {want}, really {kind}"
    return None


def collect(paths) -> list[str]:
    """Every media-named file under `paths`. A file named outright is always checked."""
    found = {}
    for path in paths:
        if os.path.isfile(path):
            found[os.path.realpath(path)] = path
            continue
        if not os.path.isdir(path):
            raise FileNotFoundError(path)
        for base, dirs, files in os.walk(path):
            dirs[:] = sorted(d for d in dirs if not d.startswith("."))
            for name in sorted(files):
                if (not name.startswith(".")
                        and os.path.splitext(name)[1].lower() in EXPECTED):
                    full = os.path.join(base, name)
                    found.setdefault(os.path.realpath(full), full)
    return list(found.values())


def _digest(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        while chunk := fh.read(1 << 20):
            h.update(chunk)
    return h.hexdigest()


def duplicate_groups(files) -> list[list[str]]:
    """Groups of byte-identical files. Only same-sized files are ever hashed."""
    by_size = defaultdict(list)
    for path in files:
        size = os.path.getsize(path)
        if size:
            by_size[size].append(path)
    groups = defaultdict(list)
    for size, same in by_size.items():
        if len(same) > 1:
            for path in same:
                groups[(size, _digest(path))].append(path)
    return [g for g in groups.values() if len(g) > 1]


def audit(files, duplicates=False) -> dict[str, list[tuple[str, str]]]:
    out = {name: [] for name in ORDER}
    for path in files:
        hit = check_file(path)
        if hit:
            out[hit[0]].append((path, hit[1]))
    if duplicates:
        for group in duplicate_groups(files):
            out["DUPLICATE"].append((group[0], "same bytes as " +
                                     ", ".join(os.path.relpath(p) for p in group[1:])))
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("paths", nargs="*", help="files or folders (default: the whole vault)")
    ap.add_argument("--vault")
    ap.add_argument("--duplicates", action="store_true",
                    help="also report byte-identical files (reads every byte)")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)

    paths = [os.path.expanduser(p) for p in args.paths]
    if not paths:
        paths = [vault_config.resolve_vault(args.vault)]
    try:
        files = collect(paths)
        found = audit(files, args.duplicates)
    except OSError as exc:
        print(f"artifact_check: cannot read {exc.filename or exc}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps({"checked": len(files), "duplicates_checked": args.duplicates,
                          "findings": {k: [{"file": p, "detail": d} for p, d in v]
                                       for k, v in found.items()}},
                         indent=2, ensure_ascii=False))
    else:
        for name in ORDER:
            if name == "DUPLICATE" and not args.duplicates:
                continue
            tag = "" if name in HARD else "  [advisory]"
            print(f"{name}: {len(found[name])}{tag}")
            for path, detail in found[name]:
                print(f"  {os.path.relpath(path)}\n      {detail}")
        # Zero files is not a pass: it usually means the wrong folder was named.
        print(f"checked {len(files)} file(s)" +
              ("; NOTHING TO CHECK, so this is not a pass" if not files else ""))
    if not files:
        return 2
    return 1 if any(found[name] for name in HARD) else 0


if __name__ == "__main__":
    sys.exit(main())
