#!/usr/bin/env python3
"""edge_mark_audit.py: did this commit take a `?` off a parent link without a blind reading?

`verify_edges.py` will not remove the mark without one, but a meta line can also be edited
by hand. This compares the vault's last commit with what is staged, person by person, and
reports every parent link that is unmarked now and was not unmarked before:

  MARK_REMOVED    the link had a `?`
  NEW_UNMARKED    the link is new and was written without one
  LOG_REWRITTEN   `edge_readings.jsonl` no longer begins with its committed content

A link passes when the STAGED `edge_readings.jsonl` holds a passing reading for it, so the
evidence is committed with the change. Links that were already unmarked are never reported,
and moving an entry to another file is not a change, because people are matched on `id`.
Spouse links are not covered. The rule itself lives in `edge_reading.passes()`.

    python3 scripts/edge_mark_audit.py       exit 1 on any finding (vault pre-commit hook)
"""
from __future__ import annotations

import argparse
import os
import sys
import tempfile

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPT_DIR)

import edge_reading  # noqa: E402
import person_store  # noqa: E402
import vault_config  # noqa: E402
from header_audit import _git, materialise_staged  # noqa: E402  (one home for the plumbing)


def _paths(vault, *cmd):
    spec = "*.md" if vault_config.get_person_model(vault) == "file" else "Family_Tree*.md"
    done = _git(vault, *cmd, "-z", "--", spec)
    if done.returncode:
        raise SystemExit(f"edge_mark_audit: git {cmd[0]} failed: {done.stderr.strip()}")
    return [p for p in done.stdout.split("\0") if p]


def _marks(folder) -> dict[tuple[str, str], bool]:
    """{(child, parent): True when the link carries no `?`}"""
    out = {}
    for person in person_store.iter_people(folder):
        for token in person.parents or []:
            token = str(token).strip()
            if person.id and token:
                key = (person.id, token.rstrip("?"))
                out[key] = out.get(key, False) or not token.endswith("?")
    return out


def findings(vault) -> list[tuple[str, str]]:
    if _git(vault, "rev-parse", "--verify", "-q", "HEAD").returncode:
        return []                       # a first commit has nothing to compare with
    out = []
    before_log = _git(vault, "show", f"HEAD:{edge_reading.LOG_NAME}")
    after_log = _git(vault, "show", f":{edge_reading.LOG_NAME}")
    old = before_log.stdout if before_log.returncode == 0 else ""
    new = after_log.stdout if after_log.returncode == 0 else ""
    if not new.startswith(old):
        out.append(("LOG_REWRITTEN", f"{edge_reading.LOG_NAME} is append-only; a correction "
                                     "is another line"))
    if not _paths(vault, "diff", "--cached", "--name-only"):
        return out
    with tempfile.TemporaryDirectory() as head, tempfile.TemporaryDirectory() as index:
        materialise_staged(vault, _paths(vault, "ls-files", "--cached"), index)
        materialise_staged(vault, [], head)                     # the config only
        # ls-tree does not take wildcards, so the file list comes from a diff to nothing.
        for rel in _head_paths(vault):
            target = os.path.join(head, rel)
            os.makedirs(os.path.dirname(target), exist_ok=True)
            with open(target, "w", encoding="utf-8") as fh:
                fh.write(_git(vault, "show", f"HEAD:{rel}").stdout)
        before, after = _marks(head), _marks(index)
    rows = edge_reading.parse(new.encode("utf-8"), f"staged {edge_reading.LOG_NAME}")
    for (child, parent), bare in sorted(after.items()):
        if not bare or before.get((child, parent)):
            continue
        ok, why = edge_reading.passes(rows, child, parent)
        if not ok:
            code = "MARK_REMOVED" if (child, parent) in before else "NEW_UNMARKED"
            out.append((code, f"{child} -> parent {parent}: {why}"))
    return out


def _head_paths(vault):
    empty = _git(vault, "hash-object", "-t", "tree", "/dev/null").stdout.strip()
    return _paths(vault, "diff", "--name-only", "--no-renames", empty, "HEAD")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--vault")
    args = ap.parse_args(argv)
    vault = vault_config.resolve_vault(args.vault)
    try:
        rows = findings(vault)
    except edge_reading.EdgeReadingError as exc:
        rows = [("LOG_DAMAGED", str(exc))]
    for code, text in rows:
        print(f"  [{code}] {text}")
    print(f"EDGE_MARK (changed): {len(rows)}   [BLOCKING; baseline 0]")
    if rows:
        print("  FIX: put the `?` back, or read the record: scripts/edge_reading.py --prepare")
    return 1 if rows else 0


if __name__ == "__main__":
    sys.exit(main())
