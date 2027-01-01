#!/usr/bin/env python3
"""
prior_search.py: what has this vault already searched, read or found for a name?

WHY THIS EXISTS (01 JAN 2027). "Check before searching" was a rule with no tool, so the
check was a hand-written grep, and it was skipped or done badly. Two sittings in a row
repeated work that was already written down in the RIGHT place: one announced two finds
the entries already held, one reread a record its own question block had closed, because
only the first part of that block was read. Meanwhile the Handoff had grown to hold 41
do-not-redo lists that nobody could look a name up in.

WHAT IT DOES. One command, five places, grouped and labelled:

  SEARCHES    Searches_Done.md, the list of searches already run (this tool writes it)
  QUESTIONS   every question block, LIVE and closed, with its status
  ROUTES      Route_Register.md
  ENTRIES     person entries, with the vault id each line belongs to
  LOGS        session logs, newest first

Terms are ANDed within one line. `A|B` inside a term means either spelling. Case and
accents are ignored, so `lodz` finds `Łódź`.

  python3 scripts/prior_search.py "Haward|Hayward" 1676
  python3 scripts/prior_search.py Exampleton deaths --limit 20
  python3 scripts/prior_search.py --add --line Italian --session 12 \\
      --text "Exampleton deaths 1870-1880 for Jane Example: read, not there"   [--apply]

! NO MATCH IS NOT "NEVER SEARCHED". It means these words share no line. Try another
  spelling, or the place without the name, before treating a route as new.
! Every section prints its TOTAL beside what it shows. A cut list says so.

`--add` is a dry run without `--apply`. It files under an existing `## <line>` heading
(or creates it with --new-line), newest first, and refuses an exact repeat.
"""
import argparse
import glob
import os
import re
import sys
import unicodedata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import question_block as QB
import vault_config

STORE = "Searches_Done.md"
REGISTER = "Route_Register.md"
WIDTH = 300
# Letters that carry no combining mark, so NFKD leaves them alone.
_PLAIN = str.maketrans({"ł": "l", "Ł": "l", "ø": "o", "Ø": "o", "đ": "d", "Đ": "d",
                        "æ": "ae", "Æ": "ae", "ß": "ss", "’": "'", "ʹ": "'"})


def fold(s):
    s = unicodedata.normalize("NFKD", s.translate(_PLAIN))
    return "".join(c for c in s if not unicodedata.combining(c)).casefold()


def compile_terms(terms):
    """[[alt, alt], ...]: every term must match, by any one of its alternatives."""
    out = [[fold(a.strip()) for a in t.split("|") if a.strip()] for t in terms]
    return [t for t in out if t]


def matches(line, terms):
    f = fold(line)
    return all(any(a in f for a in alts) for alts in terms)


def clip(line, terms):
    """The part of a long line around the first match, not just its start."""
    s = " ".join(line.split())
    if len(s) <= WIDTH:
        return s
    f = fold(s)
    at = min((f.find(a) for alts in terms for a in alts if a in f), default=0)
    lo = max(0, min(at - 80, len(s) - WIDTH))
    return ("... " if lo else "") + s[lo:lo + WIDTH] + (" ..." if lo + WIDTH < len(s) else "")


def _lines(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read().split("\n")


def _sectioned(vault, name, terms):
    path = os.path.join(vault, name)
    if not os.path.exists(path):
        return []
    sec, out = "", []
    for ln in _lines(path):
        if ln.startswith("## "):
            sec = ln[3:].strip()
        elif ln.startswith("- ") and matches(f"{sec} {ln}", terms):
            out.append((sec, clip(ln[2:], terms)))
    return out


def in_questions(vault, terms):
    out, paths = [], list(QB.question_files(vault))
    rf = QB.resolved_file(vault)
    if os.path.exists(rf):
        paths.append(rf)
    for p in paths:
        for s, e, head, lines in QB.iter_questions(p):
            if head["tombstone"]:
                continue
            state = "LIVE" if QB.is_live(head) else (head["status"][:40] or "closed")
            for ln in lines[s:e]:
                if ln.strip() and matches(ln, terms):
                    out.append((f"Q{head['qlabel']} [{state}]", clip(ln, terms)))
    return out


def in_entries(vault, terms):
    import person_store as PS
    out = []
    for rec, path, _h, block in PS.iter_entry_blocks(vault):
        for ln in block.split("\n"):
            s = ln.strip()
            if not s or s.startswith(">") or "**Prior work**" in s or s.startswith("- meta:"):
                continue
            if matches(ln, terms):
                out.append((f"{rec.id} {rec.name}", clip(ln, terms)))
    return out


def in_logs(vault, terms):
    out = []
    for p in sorted(glob.glob(os.path.join(vault, "logs", "*.md")), reverse=True):
        for n, ln in enumerate(_lines(p), 1):
            if matches(ln, terms):
                out.append((f"{os.path.basename(p)[:-3]}:{n}", clip(ln, terms)))
    return out


def search(vault, terms):
    terms = compile_terms(terms)
    if not terms:
        raise ValueError("no search term")
    vault = str(vault)
    return [("SEARCHES", _sectioned(vault, STORE, terms)),
            ("QUESTIONS", in_questions(vault, terms)),
            ("ROUTES", _sectioned(vault, REGISTER, terms)),
            ("ENTRIES", in_entries(vault, terms)),
            ("LOGS", in_logs(vault, terms))]


def add_row(text, line, body, session, new_line=False):
    """Pure: the store text with one row added at the TOP of its `## <line>` section."""
    row = f"- #{session}: " + " ".join(body.split()).rstrip(". ")
    if row in text.split("\n"):
        raise ValueError("that exact row is already there")
    m = re.search(rf"(?m)^## {re.escape(line)}[ \t]*\n\n?", text)
    if m:
        return text[:m.end()] + row + "\n" + text[m.end():]
    if not new_line:
        have = ", ".join(re.findall(r"(?m)^## (.+)$", text)) or "none"
        raise ValueError(f"no section '## {line}' (have: {have}); --new-line creates it")
    return text.rstrip("\n") + f"\n\n## {line}\n\n{row}\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("terms", nargs="*")
    ap.add_argument("--vault")
    ap.add_argument("--limit", type=int, default=8, help="rows shown per section (default 8)")
    ap.add_argument("--add", action="store_true")
    ap.add_argument("--line", help="with --add: the family line or region heading")
    ap.add_argument("--text", help="with --add: what was searched, for whom, and the result")
    ap.add_argument("--session", type=int, help="with --add: the sitting's number")
    ap.add_argument("--new-line", action="store_true", help="with --add: create the heading")
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()
    vault = str(vault_config.resolve_vault(a.vault))

    if a.add:
        if not (a.line and a.text and a.session):
            ap.error("--add needs --line, --text and --session")
        path = os.path.join(vault, STORE)
        if not os.path.exists(path):
            ap.error(f"{STORE} is not in this vault")
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
        try:
            new = add_row(text, a.line, a.text, a.session, a.new_line)
        except ValueError as exc:
            print(f"prior_search: refused: {exc}", file=sys.stderr)
            return 1
        if a.apply:
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(new)
        print(("added to" if a.apply else "DRY RUN, would add to") + f" {STORE} ## {a.line}")
        return 0

    if not a.terms:
        ap.error("give at least one term")
    results = search(vault, a.terms)
    for name, rows in results:
        shown = rows[:a.limit]
        more = f", showing {len(shown)}" if len(shown) < len(rows) else ""
        print(f"\n=== {name}: {len(rows)}{more} ===")
        for where, what in shown:
            print(f"  [{where}] {what}")
    if not any(rows for _n, rows in results):
        print("\nNo line holds all these words. That is NOT proof the search was never run: "
              "try another spelling (A|B), or the place without the name.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
