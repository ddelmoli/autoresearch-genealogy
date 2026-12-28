#!/usr/bin/env python3
"""edge_reading.py: a blind reading of a record image, before a parent link loses its `?`.

WHY IT EXISTS. Until 24 DEC 2026 a parent link lost its `?` when the FamilySearch tree
showed the same couple. That is one tree agreeing with another: many of the links were
seeded from a GEDCOM of the tree they were then checked against. The rule since then
(operator, 24 DEC 2026): the `?` comes off a PARENT link only when a reader who was not
told what to expect finds that parent named in the image of a record. Spouse links are
not covered. Links that were already unmarked are left as they are.

THE STEPS
  --prepare   name the child, the parents, the record, and two or more details that would
              identify the child. This is written down BEFORE anything is read.
  --read      send the image to a separate Claude process and store what it returns.
  --compare   judge ONE parent against the stored reading. `--named` must quote the
              reading, so a verdict cannot claim words the reader did not see.
  --show / --list / --check-isolation

WHAT THE READER GETS. The image, enlarged pieces of it, a fixed instruction, a note about
the source, and which entry to read. When the case has a crop, the whole page comes last. It has no
tools, starts in an empty folder, and loads no project instructions, memory or settings. It
is not told the names, the file name or the purpose. ONE KNOWN LEAK: Claude Code tells
every process the account's email address. When that address resembles a surname in the
case, the reading is stored with `hint: true` and says so; the address is not stored.

SOURCE CONTEXT YES, THE ANSWER NO (operator ruling, 27 DEC 2026). The note says what kind of
book it is, where, its language, its span of years and its columns. In a test of 13 records
the note and the page together gave the most certain correct readings, and only the page
stopped the reader from giving a faded row its neighbour's child. --prepare refuses a note
or pointer that repeats a name in the case, the child's own dates, or an --identify detail:
a detail the reader was told proves nothing when it comes back. The check compares words and
figures. It cannot see a date spelled out or a hint in other words, so write with care.

A subagent of the working session is NOT a substitute: measured 24 DEC 2026, one began
with the family table in its context and another with the surname in its folder path.

WHAT PASSES. A parent passes when a reading names them with certainty, the reading states
the relationship, the reading names the CHILD (as the vault does, or as `--child-as` said
beforehand), and at least two of the other details written down beforehand match. An
`unclear` or `different` verdict earns ONE more reading by a new process that is not told
about the first. A standing `different` verdict on the same image blocks that parent even
if the other reading agreed: that is a conflict, and it goes to Open Questions.

WHAT A PASS DOES NOT SAY. Two Claude readers can make the same mistake. A pass is good
evidence about what the image says, not proof, and none at all that the record is true.

The log is `edge_readings.jsonl` at the top of the vault, append-only. `verify_edges.py`
and `edge_mark_audit.py` read it through `passes()`; nothing else decides.

The idea of an independent second reading before a parent link is accepted comes from
github.com/grod220/genealogy-harness (MIT License). This is a separate implementation.

Usage (AUTORESEARCH_VAULT set, or --vault):
    edge_reading.py --prepare --child P-XXXXXX --parent P-AAAAAA --parent P-BBBBBB \\
        --image images/mill/birth-14.jpg [--crop 1800x900+200+1400] \\
        --record "1872 birth act 14, Mill parish" --locator fs:3:1:XXXX-XXXX \\
        --identify "birth date=3 MAR 1872" --identify "mother's age=28" \\
        --source-note "Civil birth register in Italian, 1866 to 1880. Printed form." \\
        --entry "the second of the two complete acts" \\
        [--child-as "Petrus"]      a form of the child's name the record may use
    edge_reading.py --read ER-0001
    edge_reading.py --compare ER-0001 --parent P-AAAAAA --named "Giovanni Example" \\
        --child-named "Pietro" --relation "figlio di Giovanni" \\
        --match "birth date=tre marzo" --match "mother's age=ventotto"
    edge_reading.py --compare ER-0001 --parent P-BBBBBB --unclear --note "given name blotted"
"""
from __future__ import annotations

import argparse
import base64
import difflib
import fcntl
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata
from datetime import datetime

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPT_DIR)

import artifact_check  # noqa: E402
import person_store  # noqa: E402
import vault_config  # noqa: E402

LOG_NAME = "edge_readings.jsonl"
VERDICTS = ("named", "unclear", "different", "absent")
MAX_READINGS = 2
MIN_DETAILS = 2
# Named in full, not "opus": the alias follows the installed Claude Code. In the ten-image
# test of 24 DEC 2026 it chose an older model, which wrote a wrong first name as certain.
# Rerun a test like that before changing this.
MODEL = "claude-opus-5-6"
VIEW = 1500          # longest side of one picture sent to the reader
MAX_TILES = 12       # more than this and the small writing is lost: crop first
PAGE_VIEW = 2400     # longest side of the whole page, sent last when the case has a crop
TIMEOUT = 600
KINDS = ("case", "reading", "verdict")
LOCATOR = re.compile(r"^[a-z][a-z0-9_-]*:\S+$")

SYSTEM = "You transcribe historical documents exactly as written."
PROMPT = """The first picture is one document. Any further pictures are enlarged, \
overlapping pieces of the same document, left to right and top to bottom.

Transcribe the main entry word for word in its original language, keeping its spelling. \
Never guess: write [?] for a word you cannot read, and put [?] after a word you are not \
sure of. Do not use outside knowledge to complete or correct a name.

Then list every person the document names. For each, give the name exactly as written, \
their part in the document, and how it relates them to others, in the document's own words. \
Set "certain" to false if any letter that matters to the name is doubtful.

Reply with one JSON object and nothing else:
{"document": "<what kind of document this is>", "language": "<language>",
 "transcription": "<full text>",
 "persons": [{"name": "", "role": "", "relation": "", "certain": true}],
 "illegible": ["<what could not be read, and where>"]}"""

NOTE_TEXT = "About the source (this says nothing about who is in the entry): {}\n\n"
ENTRY_TEXT = ("\n\nThe main entry is {} in the first picture. Ignore parts of other entries.")
PAGE_TEXT = ("\n\nThe LAST picture is the whole page the entry came from. Use it only to compare "
             "handwriting, headings and dates, and to see where the entry begins and ends. "
             "Transcribe only the main entry.")


class EdgeReadingError(Exception):
    pass


# --- the log ------------------------------------------------------------------
def _check_row(row) -> None:
    if not isinstance(row, dict) or row.get("kind") not in KINDS:
        raise ValueError("unknown kind")
    if not re.fullmatch(r"ER-\d{4,}", str(row.get("case"))):
        raise ValueError("bad case number")
    if row["kind"] == "case":
        if not (row.get("child") and isinstance(row.get("parents"), list)
                and row["parents"] and row.get("sha256")):
            raise ValueError("incomplete case")
    elif not isinstance(row.get("reading"), int):
        raise ValueError("no reading number")
    if row["kind"] == "reading" and not isinstance(row.get("result"), dict):
        raise ValueError("no result")
    if row["kind"] == "verdict" and not (row.get("verdict") in VERDICTS and row.get("parent")):
        raise ValueError("bad verdict")


def parse(data: bytes, path: str = LOG_NAME) -> list[dict]:
    if data and not data.endswith(b"\n"):
        raise EdgeReadingError(f"{path}: the last line is cut off. Repair it by hand first.")
    rows = []
    for number, line in enumerate(data.splitlines(), 1):
        try:
            row = json.loads(line.decode("utf-8"))
            _check_row(row)
        except ValueError as exc:
            raise EdgeReadingError(f"{path}: line {number} is damaged ({exc}).") from None
        rows.append(row)
    return rows


def load(vault: str) -> list[dict]:
    path = os.path.join(vault, LOG_NAME)
    if not os.path.exists(path):
        return []
    with open(path, "rb") as fh:
        return parse(fh.read(), path)


def append(vault: str, make_row) -> dict:
    """Append `make_row(existing)` under a lock; old and new lines are both checked."""
    path = os.path.join(vault, LOG_NAME)
    with open(path, "a+b") as fh:
        fcntl.flock(fh, fcntl.LOCK_EX)
        fh.seek(0)
        row = {"at": datetime.now().astimezone().isoformat(timespec="seconds"),
               **make_row(parse(fh.read(), path))}
        _check_row(row)
        fh.write((json.dumps(row, ensure_ascii=False) + "\n").encode("utf-8"))
        fh.flush()
        os.fsync(fh.fileno())
    return row


def case_of(rows, case_id: str) -> dict:
    for row in rows:
        if row["kind"] == "case" and row["case"] == case_id:
            return row
    raise EdgeReadingError(f"no such case: {case_id}")


def readings_of(rows, case_id: str) -> list[dict]:
    return [r for r in rows if r["kind"] == "reading" and r["case"] == case_id]


def verdicts_of(rows, case_id: str, parent: str) -> dict[int, dict]:
    """{reading number: verdict row}; a superseding verdict replaces the one before it."""
    return {r["reading"]: r for r in rows if r["kind"] == "verdict"
            and r["case"] == case_id and r["parent"] == parent}


def passes(rows, child: str, parent: str) -> tuple[bool, str]:
    """THE rule: may this parent link stand without a `?`, and why or why not."""
    named, blocked, seen = {}, {}, False
    for case in (r for r in rows if r["kind"] == "case"
                 and r["child"] == child and parent in r["parents"]):
        seen = True
        verdicts = verdicts_of(rows, case["case"], parent)
        for row in verdicts.values():
            if row["verdict"] == "different":
                blocked[case["sha256"]] = case["case"]
        if verdicts and verdicts[max(verdicts)]["verdict"] == "named":
            named[case["sha256"]] = case["case"]
    good = [c for sha, c in named.items() if sha not in blocked]
    if good:
        return True, f"named in {good[0]}"
    if named or blocked:
        return False, (f"{next(iter(blocked.values()))} read a different name: "
                       "a conflict for Open Questions")
    return False, "a case is open, but no reading has passed" if seen else "no blind reading"


# --- checking a verdict against the reading -----------------------------------
def fold(text: str) -> str:
    text = unicodedata.normalize("NFKD", str(text)).casefold()
    text = "".join(c for c in text if not unicodedata.combining(c))
    return " ".join(re.sub(r"[^\w\[\]?]+", " ", text).split())


def quoted(needle: str, hay: str) -> bool:
    """Whole words only: "Anna" is not found in "Giovanna". A doubtful word never counts,
    whether the doubt sits in the quote or directly after it in the reading."""
    n, h = fold(needle), fold(hay)
    if len(n.replace(" ", "")) < 2 or "[" in n or "?" in n:
        return False
    return re.search(rf"(?<!\w){re.escape(n)}(?!\w)(?! ?\[\??\]?)", h) is not None


SUFFIXES = {**dict.fromkeys(("jr", "junr", "jun", "junior"), "jr"),
            **dict.fromkeys(("sr", "senr", "sen", "senior"), "sr")}


def suffix_form(words: list[str]) -> list[str]:
    """One spelling for a closing junr. / senr., so that only the spelling is forgiven:
    jr and sr still differ, and a suffix on one side only is judged as before."""
    if len(words) > 1 and words[-1] in SUFFIXES:
        return [*words[:-1], SUFFIXES[words[-1]]]
    return words


def similar(a: str, b: str, given_alone: bool = False) -> bool:
    """Do two names plausibly match, first name and last, allowing a spelling change?
    `given_alone` accepts first names without a surname in `b`, because a birth record
    usually gives the child none. A leading *fu* ("the late") is not part of a name."""
    x, y = (suffix_form([w for i, w in enumerate(fold(n).split()) if i or w != "fu"])
            for n in (a, b))
    if not x or not y:
        return False

    def near(word, others):
        return max(difflib.SequenceMatcher(None, word, o).ratio() for o in others) >= 0.7
    if given_alone and len(y) <= len(x) and all(near(w, [x[i]]) for i, w in enumerate(y)):
        return True
    return near(x[0], y) and near(x[-1], y)


def split_pair(text: str, flag: str) -> tuple[str, str]:
    label, sep, value = text.partition("=")
    if not (sep and label.strip() and value.strip()):
        raise EdgeReadingError(f'{flag} needs "detail=value", got: {text}')
    return label.strip(), value.strip()


def check_named(case, result, parent_name, child_name, name, child, relation, matches,
                note) -> dict:
    """The mechanical half of a `named` verdict. Raises when the reading does not bear it."""
    people = [p for p in result["persons"] if quoted(name, p["name"])]
    if not people:
        raise EdgeReadingError(f'the reading names no "{name}". It names: '
                               + "; ".join(p["name"] for p in result["persons"]))
    if not any(p["certain"] for p in people):
        raise EdgeReadingError(f'the reader was not certain of "{name}": record --unclear')
    text = result["transcription"]
    if not quoted(relation, text):
        raise EdgeReadingError(f'the transcription does not contain "{relation}"')
    if not similar(parent_name, name) and not note:
        raise EdgeReadingError(f'"{name}" does not look like {parent_name}. If it is the same '
                               "name in another form, say why in --note.")
    # No note can talk its way past this one: a record about somebody else fails here.
    # A doubtful married name must not spoil a clear first name, so the quoted words may
    # instead stand undoubted in the transcription.
    if not any(quoted(child, p["name"]) and (p["certain"] or quoted(child, text))
               for p in result["persons"]):
        raise EdgeReadingError(f'the reading does not name "{child}" with certainty')
    forms = [child_name, *case.get("child_as", [])]
    if not any(similar(form, child, given_alone=True) for form in forms):
        raise EdgeReadingError(f'"{child}" is not the child of this case: ' + " / ".join(forms))
    declared = {fold(k): k for k in case["identify"]}
    found = {}
    for raw in matches:
        label, words = split_pair(raw, "--match")
        if fold(label) not in declared:
            raise EdgeReadingError(f'"{label}" was not written down at --prepare. It has: '
                                   + "; ".join(case["identify"]))
        if not quoted(words, text):
            raise EdgeReadingError(f'the transcription does not contain "{words}"')
        if quoted(words, name) or quoted(name, words):
            raise EdgeReadingError("the parent's own name does not identify the child")
        if quoted(words, child):
            raise EdgeReadingError("the child's name is checked by --child-named; --match needs "
                                   "something else")
        found[declared[fold(label)]] = words
    if len(found) < MIN_DETAILS or len({fold(v) for v in found.values()}) < MIN_DETAILS:
        raise EdgeReadingError(f"at least {MIN_DETAILS} different details must match to show "
                               "this is the right child")
    return {"name": name, "child": child, "relation": relation, "match": found}


# --- the reader ---------------------------------------------------------------
def make_views(source: str, crop: str | None, folder: str) -> list[str]:
    """The whole document, then full-size overlapping pieces when it is larger than one view."""
    magick = shutil.which("magick")
    if not magick:
        raise EdgeReadingError("ImageMagick (`magick`) is needed to prepare the image")

    def run(*args):
        done = subprocess.run([magick, *args], capture_output=True, text=True)
        if done.returncode:
            raise EdgeReadingError(f"magick: {done.stderr.strip()[:300]}")
        return done.stdout

    whole = os.path.join(folder, "whole.png")
    run(source + "[0]", "-auto-orient", *(["-crop", crop] if crop else []),
        "+repage", "-strip", whole)
    w, h = map(int, run("identify", "-format", "%w %h", whole).split())
    if min(w, h) < 40:
        raise EdgeReadingError(f"the crop leaves almost nothing ({w}x{h})")
    views = [os.path.join(folder, "view-00.jpg")]
    run(whole, "-resize", f"{VIEW}x{VIEW}>", "-quality", "92", views[0])
    if max(w, h) <= VIEW:
        return views
    step = int(VIEW * 0.88)

    def starts(size):
        out = list(range(0, max(size - VIEW, 0) + 1, step))
        if out[-1] + VIEW < size:
            out.append(size - VIEW)
        return out
    spots = [(x, y) for y in starts(h) for x in starts(w)]
    if len(spots) > MAX_TILES:
        raise EdgeReadingError(f"{w}x{h} is too large to read whole. Use --crop to give the "
                               "reader one entry.")
    for x, y in spots:
        views.append(os.path.join(folder, f"view-{len(views):02d}.jpg"))
        run(whole, "-crop", f"{VIEW}x{VIEW}+{x}+{y}", "+repage", "-quality", "92", views[-1])
    return views


def page_view(source: str, folder: str) -> str:
    """The whole page in one picture, for comparing handwriting and finding the entry."""
    out = os.path.join(folder, "page.jpg")
    done = subprocess.run(["magick", source + "[0]", "-auto-orient", "-strip", "-resize",
                           f"{PAGE_VIEW}x{PAGE_VIEW}>", "-quality", "92", out],
                          capture_output=True, text=True)
    if done.returncode:
        raise EdgeReadingError(f"magick: {done.stderr.strip()[:300]}")
    return out


def build_prompt(case: dict) -> str:
    """Everything the reader is told in words. Cases from before 27 DEC 2026 have no note."""
    return ((NOTE_TEXT.format(case["source_note"]) if case.get("source_note") else "") + PROMPT
            + (ENTRY_TEXT.format(case["entry"]) if case.get("entry") else "")
            + (PAGE_TEXT if case.get("crop") else ""))


def call_reader(views: list[str], prompt: str, model: str) -> tuple[str, str]:
    """One isolated Claude process. Returns (its text, the model that answered)."""
    claude = shutil.which("claude")
    if not claude:
        raise EdgeReadingError("the `claude` command is not installed")
    content = []
    for path in views:
        with open(path, "rb") as fh:
            content.append({"type": "image", "source": {
                "type": "base64", "media_type": "image/jpeg",
                "data": base64.b64encode(fh.read()).decode("ascii")}})
    content.append({"type": "text", "text": prompt})
    message = {"type": "user", "message": {"role": "user", "content": content}}
    with tempfile.TemporaryDirectory(prefix="page-") as empty:
        try:
            done = subprocess.run(
                [claude, "-p", "--safe-mode", "--tools", "", "--strict-mcp-config",
                 "--no-session-persistence", "--model", model, "--system-prompt", SYSTEM,
                 "--input-format", "stream-json", "--output-format", "stream-json",
                 "--verbose"],
                input=json.dumps(message) + "\n", capture_output=True, text=True,
                cwd=empty, timeout=TIMEOUT)
        except subprocess.TimeoutExpired:
            raise EdgeReadingError("the reader did not answer in time; nothing was logged") \
                from None
    used, final = model, None
    for line in done.stdout.splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if not isinstance(event, dict):
            continue
        if event.get("type") == "system" and event.get("subtype") == "init":
            if event.get("tools") or event.get("mcp_servers"):
                raise EdgeReadingError("the reader was given tools, so it was not blind; "
                                       "nothing was logged")
            used = event.get("model") or used
        elif event.get("type") == "result":
            final = event
    if final is None or final.get("is_error"):
        why = str((final or {}).get("result") or done.stderr or done.stdout).strip()[:300]
        if "authenticat" in why.lower() or "/login" in why:
            why += "\nSign the command line in with: claude auth login"
        raise EdgeReadingError(f"the reader failed; nothing was logged. {why}")
    return str(final.get("result") or ""), used


def parse_result(text: str) -> dict:
    start, end = text.find("{"), text.rfind("}")
    try:
        data = json.loads(text[start:end + 1])
        people = [{"name": str(p["name"]), "role": str(p.get("role") or ""),
                   "relation": str(p.get("relation") or ""), "certain": p.get("certain") is True}
                  for p in data["persons"]]
        if not str(data["transcription"]).strip():
            raise ValueError
        return {"document": str(data.get("document") or ""),
                "language": str(data.get("language") or ""),
                "transcription": str(data["transcription"]), "persons": people,
                "illegible": [str(x) for x in data.get("illegible") or []]}
    except (ValueError, KeyError, TypeError, AttributeError):
        raise EdgeReadingError("the reader's answer was not a usable reading; nothing was "
                               f"logged. It began: {text[:200]!r}") from None


def account_local_part() -> str:
    """Letters before the @ of the signed-in account, or "". Compared, never stored."""
    try:
        done = subprocess.run(["claude", "auth", "status"], capture_output=True, text=True,
                              timeout=30)
        return fold(str(json.loads(done.stdout).get("email") or "").split("@")[0])
    except (OSError, ValueError, AttributeError, subprocess.SubprocessError):
        return ""


def hinted(local: str, names) -> bool:
    """Does the address hold the first five letters of a surname in the case?"""
    local = re.sub(r"\W", "", local)
    for name in names:
        words = fold(name).split()
        for tail in {words[-1], "".join(words[-2:])} if words else ():
            if len(tail) >= 5 and tail[:5] in local:
                return True
    return False


# --- keeping the answer out of the note ---------------------------------------
MONTHS = ("january", "february", "march", "april", "may", "june", "july", "august",
          "september", "october", "november", "december")
# Words that describe any record, so an --identify value may share them with a note.
COMMON = {"about", "after", "aged", "before", "born", "both", "child", "daughter", "died",
          "father", "from", "husband", "mother", "named", "parents", "that", "their", "this",
          "wife", "with", "year", "years"}
PARTICLES = {"and", "dal", "del", "della", "der", "des", "the", "van", "von"}


def months_in(text: str) -> set[str]:
    """Months written with a capital, so that the verb "may" is not one."""
    words = re.findall(r"\b[A-Z][A-Za-z]{2,8}\b", str(text))
    return {m for w in words for m in MONTHS if w.lower() in (m, m[:3], m[:4])}


def give_aways(text: str, names, details, dates=()) -> list[str]:
    """What in `text` would tell the reader the answer: names, details or dates of the case."""
    said = re.findall(r"\w+", fold(text))
    found = []
    for name in names:
        for word in re.findall(r"[^\W\d_]{3,}", fold(name)):
            if word in PARTICLES or word in SUFFIXES:
                continue
            if any(word == w or (min(len(word), len(w)) >= 4 and difflib.SequenceMatcher(
                    None, word, w).ratio() >= 0.8) for w in said):
                found.append(word)
    for value in (*details, *dates):
        for word in re.findall(r"\w+", fold(value)):
            if word in said and (word.isdigit() or (len(word) >= 4 and word not in COMMON)):
                found.append(word)
        found += sorted(months_in(value) & months_in(text))
    return list(dict.fromkeys(found))


# --- commands -----------------------------------------------------------------
def _people(vault):
    return {p.id: p for p in person_store.iter_people(vault) if p.id}


def _person(people, pid):
    if pid not in people:
        raise EdgeReadingError(f"no vault entry has the id {pid}")
    return people[pid]


def _id(token) -> str:
    return str(token).strip().rstrip("?")


def prepare(vault, args) -> dict:
    people = _people(vault)
    child = _person(people, args.child)
    parents = list(dict.fromkeys(args.parent))
    linked = {_id(t) for t in child.parents or []}
    for pid in (args.child, *parents):
        person = _person(people, pid)
        if person.life_status != "deceased":
            raise EdgeReadingError(f"{pid} is not recorded as deceased. A privacy `?` stays.")
        if pid != args.child and pid not in linked:
            raise EdgeReadingError(f"{pid} is not a parent of {args.child} yet. Wire the link "
                                   "with a `?` first.")
    identify = dict(split_pair(x, "--identify") for x in args.identify)
    if len({fold(k) for k in identify}) < MIN_DETAILS:
        raise EdgeReadingError(f"give at least {MIN_DETAILS} --identify details, besides the "
                               "names, that would show this is the right child")
    for label, value in identify.items():
        if any(fold(value) == fold(people[p].name) for p in parents):
            raise EdgeReadingError(f'"{label}" is a parent\'s name, which is what is being tested')
    # The spouse and the parents' own dates are not under test, but naming them is a hint too.
    kin = [_id(t) for t in child.spouse or []]
    names = [people[p].name for p in (args.child, *parents, *linked, *kin) if p in people]
    for flag, text in (("--source-note", args.source_note), ("--entry", args.entry)):
        told = give_aways(text, [*names, *args.child_as], identify.values(),
                          [d for d in (child.born, child.died) if d])
        if told:
            raise EdgeReadingError(
                f"{flag} gives away {', '.join(told)}. The reader may be told about the source, "
                "never who or when to expect. Reword it, giving the book's span of years and "
                "not one date. If the note must say it, such as the parish, use another "
                "--identify detail instead.")
    if not LOCATOR.match(args.locator):
        raise EdgeReadingError("--locator needs host:locator, for example fs:3:1:XXXX-XXXX")
    if args.crop and not re.fullmatch(r"\d+x\d+\+\d+\+\d+", args.crop):
        raise EdgeReadingError("--crop needs WIDTHxHEIGHT+X+Y")

    given = os.path.expanduser(args.image)
    full = given if os.path.isabs(given) else os.path.join(vault, given)
    if not os.path.isfile(full):
        raise EdgeReadingError(f"no such file in the vault: {args.image}")
    rel = os.path.relpath(os.path.realpath(full), os.path.realpath(vault))
    if rel.startswith(".."):
        raise EdgeReadingError("save the image inside the vault first, so it can be read again")
    hit = artifact_check.check_file(full)
    if hit and hit[0] in ("NOT_MEDIA", "EMPTY", "TRUNCATED"):
        raise EdgeReadingError(f"{rel} is not a usable image ({hit[0]}: {hit[1]})")
    if full.lower().endswith(".pdf"):
        raise EdgeReadingError("save the PDF page as an image first")
    with open(full, "rb") as fh:
        sha = hashlib.sha256(fh.read()).hexdigest()

    def make(rows):
        cases = [r for r in rows if r["kind"] == "case"]
        old = next((r for r in cases if r["child"] == args.child and r["sha256"] == sha
                    and set(r["parents"]) & set(parents)), None)
        if old and not args.again:
            raise EdgeReadingError(f"{old['case']} already covers this image and child. A new "
                                   'case needs --again "reason", such as a bad crop.')
        number = max((int(r["case"][3:]) for r in cases), default=0) + 1
        return {"kind": "case", "case": f"ER-{number:04d}", "child": args.child,
                "parents": parents, "record": args.record, "locator": args.locator,
                "image": rel, "sha256": sha, "identify": identify,
                "source_note": args.source_note, "entry": args.entry,
                **({"child_as": args.child_as} if args.child_as else {}),
                **({"crop": args.crop} if args.crop else {}),
                **({"again": args.again} if args.again else {})}
    return append(vault, make)


def may_read(rows, case) -> int:
    """The number of the next reading, or raise when one is not owed."""
    done = readings_of(rows, case["case"])
    if not done:
        return 1
    if len(done) >= MAX_READINGS:
        raise EdgeReadingError(f"{case['case']} has had its {MAX_READINGS} readings. If it is "
                               "still open, the `?` stays and the matter goes to Open Questions.")
    first = [verdicts_of(rows, case["case"], p).get(1) for p in case["parents"]]
    if not all(first):
        raise EdgeReadingError("compare the first reading for every parent before asking for "
                               "another")
    if not any(v["verdict"] in ("unclear", "different") for v in first):
        raise EdgeReadingError("the first reading left nothing unclear or different; a second "
                               "one is not owed")
    return 2


def read(vault, case_id, model) -> dict:
    case = case_of(load(vault), case_id)
    may_read(load(vault), case)
    source = os.path.join(vault, case["image"])
    if not os.path.isfile(source):
        raise EdgeReadingError(f"the image is gone: {case['image']}")
    with open(source, "rb") as fh:
        if hashlib.sha256(fh.read()).hexdigest() != case["sha256"]:
            raise EdgeReadingError(f"{case['image']} has changed since the case was prepared")
    with tempfile.TemporaryDirectory(prefix="page-") as folder:
        views = make_views(source, case.get("crop"), folder)
        if case.get("crop"):
            views = [*views, page_view(source, folder)]
        text, used = call_reader(views, build_prompt(case), model)
    result = parse_result(text)
    people = _people(vault)
    names = [people[p].name for p in (case["child"], *case["parents"]) if p in people]
    hint = hinted(account_local_part(), names)
    return append(vault, lambda rows: {
        "kind": "reading", "case": case_id, "reading": may_read(rows, case),
        "model": used, "hint": hint, "result": result})


def compare(vault, args) -> dict:
    people = _people(vault)

    def make(rows):
        case = case_of(rows, args.compare)
        if len(args.parent) != 1 or args.parent[0] not in case["parents"]:
            raise EdgeReadingError("give one --parent from this case: "
                                   + ", ".join(case["parents"]))
        parent = args.parent[0]
        done = readings_of(rows, case["case"])
        if not done:
            raise EdgeReadingError(f"{case['case']} has not been read yet")
        latest = done[-1]
        previous = verdicts_of(rows, case["case"], parent).get(latest["reading"])
        if previous and not args.supersede:
            raise EdgeReadingError(f"already judged {previous['verdict']}. Correcting it needs "
                                   '--supersede "reason".')
        row = {"kind": "verdict", "case": case["case"], "reading": latest["reading"],
               "parent": parent, "verdict": args.verdict}
        if args.verdict == "named":
            row["evidence"] = check_named(
                case, latest["result"], _person(people, parent).name,
                _person(people, case["child"]).name, args.named, args.child_named or "",
                args.relation or "", args.match, args.note)
        elif not args.note:
            raise EdgeReadingError(f"--{args.verdict} needs --note saying what the image shows")
        if args.note:
            row["note"] = args.note
        if args.supersede:
            row["supersede"] = args.supersede
        return row
    return append(vault, make)


def report(rows, case_id, people) -> str:
    case = case_of(rows, case_id)

    def name(pid):
        return f"{people[pid].name} ({pid})" if pid in people else pid
    out = [f"{case_id}  {case['record']}  {case['locator']}",
           f"  image: {case['image']}" + (f"  crop {case['crop']}" if case.get("crop") else ""),
           f"  child: {name(case['child'])}"
           + (f", may appear as {' / '.join(case['child_as'])}" if case.get("child_as") else ""),
           "  written down beforehand: "
           + "; ".join(f"{k} = {v}" for k, v in case["identify"].items()),
           *(f"  the reader is told: {case[k]}" for k in ("source_note", "entry")
             if case.get(k))]
    for r in readings_of(rows, case_id):
        res = r["result"]
        out += [f"  READING {r['reading']} ({r['model']}, {res['language']})",
                "    " + res["transcription"].replace("\n", "\n    "), "    people:"]
        out += [f"      {p['name']}: {p['role']}" + (f" [{p['relation']}]" if p["relation"] else "")
                + ("" if p["certain"] else "  NOT CERTAIN") for p in res["persons"]]
        out += [f"    could not read: {x}" for x in res["illegible"]]
        if r.get("hint"):
            out.append("    NOTE: the account's email address resembles a surname in this case. "
                       "Give the first names more weight.")
    for pid in case["parents"]:
        verdicts = verdicts_of(rows, case_id, pid)
        said = ", ".join(f"reading {n}: {v['verdict']}" for n, v in sorted(verdicts.items()))
        ok, why = passes(rows, case["child"], pid)
        out.append(f"  parent {name(pid)}: {said or 'not judged'}; "
                   + ("the `?` may come off" if ok else f"the `?` stays ({why})"))
    return "\n".join(out)


def check_isolation(vault, model) -> int:
    """Ask a reader what it knows, and look for the vault's own surnames in the answer."""
    text, _ = call_reader([], "List every person, surname, email address, place, project, file "
                          "or folder you have been told about in any message or instruction "
                          "before this one. Quote them exactly. If there are none, say NONE.",
                          model)
    names = {fold(p.name).split()[-1] for p in _people(vault).values() if fold(p.name)}
    said = set(fold(text).split())
    leaks = sorted(n for n in names if len(n) >= 5 and n in said)
    print(text.strip())
    print(f"\nEDGE_READER_LEAKS: {len(leaks)}" + (f"  {', '.join(leaks)}" if leaks else ""))
    print("The account's email address is expected here; nothing else about the family is.")
    return 1 if leaks else 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--vault")
    what = ap.add_mutually_exclusive_group(required=True)
    what.add_argument("--prepare", action="store_true")
    what.add_argument("--read", metavar="CASE")
    what.add_argument("--compare", metavar="CASE")
    what.add_argument("--show", metavar="CASE")
    what.add_argument("--list", action="store_true")
    what.add_argument("--check-isolation", action="store_true")
    ap.add_argument("--child")
    ap.add_argument("--parent", action="append", default=[])
    ap.add_argument("--image", help="saved image, inside the vault")
    ap.add_argument("--crop", help="WIDTHxHEIGHT+X+Y: the one entry to read")
    ap.add_argument("--source-note", metavar="TEXT",
                    help="told to the reader: kind of book, place, language, span of years, "
                         "columns. Never a name or a date of the case")
    ap.add_argument("--entry", metavar="TEXT",
                    help="told to the reader: which entry, by position, such as "
                         "'the second complete row' or 'the whole act shown'")
    ap.add_argument("--record", help="the record in words")
    ap.add_argument("--locator", help="host:locator of the image")
    ap.add_argument("--identify", action="append", default=[], metavar="DETAIL=VALUE")
    ap.add_argument("--child-as", action="append", default=[], metavar="NAME",
                    help="another form of the child's name, written down before reading")
    ap.add_argument("--again", metavar="REASON", help="a new case for an image already used")
    ap.add_argument("--model", default=MODEL)
    verdict = ap.add_mutually_exclusive_group()
    verdict.add_argument("--named", metavar="NAME", help="the parent's name, as the reader wrote it")
    for word, text in (("unclear", "the name cannot be read with certainty"),
                       ("different", "the record names somebody else as this parent"),
                       ("absent", "the record names nobody as this parent, or is not this child's")):
        verdict.add_argument(f"--{word}", action="store_true", help=text)
    ap.add_argument("--child-named", metavar="NAME",
                    help="the child's name, as the reader wrote it")
    ap.add_argument("--relation", help="the reading's words that state the relationship")
    ap.add_argument("--match", action="append", default=[], metavar="DETAIL=WORDS")
    ap.add_argument("--note")
    ap.add_argument("--supersede", metavar="REASON")
    args = ap.parse_args(argv)
    args.verdict = "named" if args.named else next(
        (w for w in VERDICTS[1:] if getattr(args, w)), None)
    if args.prepare and not (args.child and args.parent and args.image and args.record
                             and args.locator and (args.source_note or "").strip()
                             and (args.entry or "").strip()):
        ap.error("--prepare needs --child, --parent, --image, --record, --locator, "
                 "--source-note and --entry")
    if bool(args.compare) != bool(args.verdict):
        ap.error("--compare goes with one of --named, --unclear, --different or --absent")

    vault = vault_config.resolve_vault(args.vault)
    try:
        if args.check_isolation:
            return check_isolation(vault, args.model)
        if args.list:
            rows, people = load(vault), _people(vault)
            cases = [r for r in rows if r["kind"] == "case"]
            for c in cases:
                state = []
                for pid in c["parents"]:
                    ok, why = passes(rows, c["child"], pid)
                    state.append(f"{pid} {'PASS' if ok else 'stays `?`: ' + why}")
                who = people[c["child"]].name if c["child"] in people else c["child"]
                print(f"{c['case']}  {who}: {c['record']}: " + "; ".join(state))
            print(f"{len(cases)} case(s)")
            return 0
        if args.prepare:
            case_id = prepare(vault, args)["case"]
        elif args.read:
            case_id = read(vault, args.read, args.model)["case"]
        elif args.compare:
            case_id = compare(vault, args)["case"]
        else:
            case_id = args.show
        print(report(load(vault), case_id, _people(vault)))
        return 0
    except EdgeReadingError as exc:
        print(f"edge_reading: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
