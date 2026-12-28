#!/bin/bash
# SessionStart hook: run the vault audit suite and inject a summary into Claude's context.
# Emits hook JSON on stdout (hookSpecificOutput.additionalContext).
#
# ---------------------------------------------------------------------------
# WHICH VAULT (resolution chain, widened 29 JUL 2026)
#
# This used to be one step: read $AUTORESEARCH_VAULT, and SKIP the whole suite
# if it was unset. That is why the hook did nothing on the sessions where it
# mattered most — the var has to be exported in the shell that LAUNCHES the
# agent, and forgetting is invisible: the session opens quiet, with no gate
# values, no census, no frontier count, and no error to notice. Prefixing
# commands afterwards cannot retro-fix a hook that already ran.
#
# The chain now, first match wins, and the source is ALWAYS named in the banner:
#   1. env         — $AUTORESEARCH_VAULT (an explicit operator choice)
#   2. last-session — .claude/last_vault, written by this hook on every success
#   3. sole-candidate — exactly ONE vault-looking dir in the project
#   4. ambiguous   — 0 or 2+ candidates: still SKIP, but now LIST the candidates
#                    and tell the agent to ASK which one
#
# Steps 2-3 do NOT reverse the "no implicit default vault" rule in
# CLAUDE.method.md. That rule guards vault_config.resolve_vault(), which every
# MUTATING script goes through, and it stays strict. This hook only READS and
# injects text, so a labelled fallback is safe where a silent one is not:
# a fallback-resolved banner instructs the agent to confirm the vault with the
# operator before writing anything.
#
# A hook cannot prompt (it runs non-interactively), so "confirm the vault" is
# necessarily the AGENT's first-turn job; the banner carries the instruction.
#
# MODES (28 DEC 2026):
#   bash scripts/session_audit.sh          every check, waits for all, whole report
#   bash scripts/session_audit.sh --hook   what the SessionStart hook runs. Prints
#       within HOOK_DEADLINE seconds and under HOOK_BYTES, names every check that is
#       still running, and leaves the rest to finish into .claude/last_audit.txt.
# Why: Claude Code was measured starting the session about 5 s after launch whether
# or not this had finished (it took 32 s, one check at a time), and it cuts a banner
# of 13 KB to a 2 KB preview. The audit ran every time and was almost never read.
#
# To point the loop at a different vault without relaunching:
#   bash scripts/session_audit.sh --set-vault /path/to/vault
# ---------------------------------------------------------------------------
cd "${CLAUDE_PROJECT_DIR:-$(dirname "$0")/..}" || exit 0

PROJECT_DIR="$(pwd)"
STATE_FILE="$PROJECT_DIR/.claude/last_vault"

# A directory only counts as a vault if it carries a vault signature. This is
# what stops a typo'd export or a stray sibling dir from being audited as one.
vault_ok() {
    [ -n "$1" ] && [ -d "$1" ] && \
      { [ -f "$1/.autoresearch.json" ] || ls "$1"/Family_Tree*.md >/dev/null 2>&1; }
}

remember_vault() {
    mkdir -p "$PROJECT_DIR/.claude" 2>/dev/null && printf '%s\n' "$1" > "$STATE_FILE" 2>/dev/null
}

# Candidate vaults in the project tree (depth 1). vault-template/ is the empty
# starter kit, never a working vault.
find_candidates() {
    for d in "$PROJECT_DIR"/*/; do
        d="${d%/}"
        [ "$(basename "$d")" = "vault-template" ] && continue
        vault_ok "$d" && printf '%s\n' "$d"
    done
}

# Manual affordance: set the remembered vault and exit (plain text, NOT hook JSON).
if [ "${1:-}" = "--set-vault" ]; then
    if vault_ok "$2"; then
        remember_vault "$(cd "$2" && pwd)"
        echo "remembered vault: $(cd "$2" && pwd)  (written to .claude/last_vault)"
        exit 0
    fi
    echo "not a vault (no .autoresearch.json, no Family_Tree*.md): ${2:-<missing arg>}" >&2
    exit 1
fi

emit_skip() {
    jq -n --arg m "$1" '{hookSpecificOutput:{hookEventName:"SessionStart",additionalContext:$m}}' 2>/dev/null \
      || printf '{"hookSpecificOutput":{"hookEventName":"SessionStart","additionalContext":"%s"}}\n' "$1"
    exit 0
}

VAULT_SOURCE=""
if [ -n "${AUTORESEARCH_VAULT:-}" ]; then
    if ! vault_ok "$AUTORESEARCH_VAULT"; then
        emit_skip "VAULT AUDIT SUITE: skipped — AUTORESEARCH_VAULT is set to '$AUTORESEARCH_VAULT', which does not look like a vault (no .autoresearch.json and no Family_Tree*.md). This is almost certainly a typo or a stale path in the launching shell. Tell the operator the exact value, and do NOT audit or research a guessed substitute."
    fi
    VAULT_SOURCE="env"
elif [ -s "$STATE_FILE" ] && IFS= read -r _remembered < "$STATE_FILE" && vault_ok "$_remembered"; then
    AUTORESEARCH_VAULT="$_remembered"
    VAULT_SOURCE="last-session"
else
    _cands="$(find_candidates)"
    _n="$(printf '%s\n' "$_cands" | grep -c . )"
    if [ "$_n" -eq 1 ]; then
        AUTORESEARCH_VAULT="$_cands"
        VAULT_SOURCE="sole-candidate"
    elif [ "$_n" -eq 0 ]; then
        emit_skip "VAULT AUDIT SUITE: skipped — no AUTORESEARCH_VAULT set, no remembered vault in .claude/last_vault, and no vault-looking directory found in $PROJECT_DIR (a vault carries .autoresearch.json or Family_Tree*.md). ASK the operator which vault to use before any research, then: bash scripts/session_audit.sh --set-vault /path/to/vault"
    else
        emit_skip "VAULT AUDIT SUITE: skipped — no AUTORESEARCH_VAULT set and no remembered vault, and $_n candidate vaults exist, so guessing is unsafe: $(printf '%s\n' "$_cands" | tr '\n' ' '). ASK the operator WHICH vault this session is for (do not pick one), then: bash scripts/session_audit.sh --set-vault /path/to/vault  — and run: bash scripts/session_audit.sh  to get the gate values this session is missing."
    fi
fi

AUTORESEARCH_VAULT="$(cd "$AUTORESEARCH_VAULT" && pwd)"
export AUTORESEARCH_VAULT AUTORESEARCH_VAULT_SOURCE="$VAULT_SOURCE"
remember_vault "$AUTORESEARCH_VAULT"

AUDIT_MODE="${1:-}" python3 - <<'PY'
import concurrent.futures as cf
import json, re, subprocess, os, sys, tempfile, time
from pathlib import Path

STARTED = time.time()
HOOK = os.environ.get("AUDIT_MODE") == "--hook"
HOOK_DEADLINE = float(os.environ.get("AUDIT_HOOK_DEADLINE", "3.5"))  # seconds
HOOK_BYTES = 9000        # whole banner; one of 13 KB was cut to a preview
HOOK_PART_CHARS = 420    # one check's line in the hook banner; the file has it whole
LAST_AUDIT = Path(".claude/last_audit.txt")

# The vault to audit (guaranteed set: the bash guard above exits if it is not).
VAULT = Path(os.path.expanduser(os.environ["AUTORESEARCH_VAULT"]))

def run(script, pattern, max_lines=4, args=None, stderr=False):
    # The child scripts inherit AUTORESEARCH_VAULT and resolve the same vault.
    #
    # ⚠ `stderr=True` reads BOTH streams. Needed because a gate may report its
    # CLEAN line on stdout and its FINDINGS on stderr — check_narrative_privacy
    # does exactly that, so a stdout-only grep saw "ok" and could never see a
    # violation (measured 24 AUG 2026, the day it was first wired in here: the
    # banner printed "no summary lines" while the check was reporting 1). That
    # asymmetry is a false-clean generator, so read both rather than trusting a
    # script to keep its summary on one stream.
    try:
        r = subprocess.run(["python3", f"scripts/{script}"] + (args or []),
                           capture_output=True, text=True, timeout=90)
        out = r.stdout + (r.stderr if stderr else "")
    except Exception as e:
        return f"FAILED ({e})"
    lines = [l.strip() for l in out.splitlines() if re.search(pattern, l)]
    return "; ".join(lines[:max_lines]) if lines else "no summary lines"

def next_session_size():
    # Heartbeat for the Handoff archiving process (scripts/archive_next_session.py).
    p = VAULT / "Handoff.md"
    if not p.exists():
        return "Handoff.md missing"
    txt = p.read_text(encoding="utf-8")
    nlines = txt.count("\n") + 1
    # READ THE PINNED LIST FROM .maintenance.json, which is what the ARCHIVER reads.
    # It used to be hardcoded here "identical to archive_next_session.PINNED_PATTERNS",
    # and it drifted twice: first by missing LONGER-TERM OPTIONS, then again on
    # 28 JUL 2026 when the protocol block moved out and 'Operating protocol' was
    # pinned in its place -- each time the heartbeat counted one more "session
    # section" than the archiver did, and the two tools disagreed on every run.
    # One list, one reader. The literal is only a fallback for a vault with no config.
    pinned = ("Start here", "Operating protocol", "WATCHLIST AGING REMINDER",
              "Quick-resume commands", "Reminders for next session", "LONGER-TERM OPTIONS")
    keep = 1  # archive_sections handoff default; overridden by the config below
    try:
        import json as _json
        _cfg = _json.loads((VAULT / ".maintenance.json").read_text(encoding="utf-8"))
        for _t in _cfg.get("targets", []):
            if _t.get("name") == "handoff":
                if _t.get("pinned_patterns"):
                    pinned = tuple(_t["pinned_patterns"])
                if _t.get("keep") is not None:
                    keep = int(_t["keep"])
    except Exception:
        pass
    session = sum(1 for ln in txt.splitlines()
                  if ln.startswith("## ") and not any(k in ln for k in pinned))
    # Nested `### #NN CLOSE` blocks live inside the pinned "Start here" H2 and are
    # usually the bulk of the file; the archiver can now trim them (--keep-closes).
    # Same shape the archiver's CLOSE_RE requires (`### #<digits> CLOSE`), so the
    # two tools cannot disagree about what counts as a close.
    closes = len(re.findall(r"^### #\d+ CLOSE", txt, re.M))
    # Nudge ONLY when the archiver can actually act. The archiver is
    # archive_sections.py --target handoff, and its `keep` comes from the SAME
    # .maintenance.json read above (one list, one reader — this line previously
    # pointed at the legacy archive_next_session.py with a hardcoded keep of 5,
    # 5x looser than the configured policy; corrected 29 JUL 2026). The old
    # condition also included `nlines > 450`, which fired forever on a file whose
    # kept closes are ~400 lines by themselves -- an unactionable nag that trained
    # everyone to ignore it. Size alone is reported in the line count.
    nudge = ("  <-- run scripts/archive_sections.py --target handoff --apply"
             if session > keep or closes > 3 else " OK")
    # ASCII guard: defer to ascii_handoff's policy (Latin letters with
    # diacritics are ALLOWED as real names; only symbols/emoji/typographic
    # punctuation/non-Latin scripts are flagged). A naive ord()>127 count
    # false-alarms on perfectly ordinary names spelled with diacritics.
    try:
        import sys; sys.path.insert(0, "scripts")
        import ascii_handoff
        nonascii = ascii_handoff.count()
    except Exception:
        nonascii = sum(1 for c in txt if ord(c) > 127)
    ascii_status = "ASCII OK" if nonascii == 0 else f"NON-ASCII {nonascii} <-- python3 scripts/ascii_handoff.py --fix"
    return (f"{nlines} lines, {session} session sections, {closes} nested closes"
            f"{nudge}; {ascii_status}")

# Post-Person_Index-retirement (2026-06-24): the index drift-policing audits
# (duplicate_rows, harvest_pids, gen_audit) were retired. The narrative-native
# HARD gate is gen_person_index --integrity (unique internal id + complete meta).
# The FRAMEWORK repo's PII gate. Distinct from every other line in this banner:
# those audit the VAULT (local-only, no remote, a mistake is editable). This one
# audits the public fork, where a leaked name or record identifier is in
# published history and a later edit does not undo it.
#
# Surfaced here as well as in the framework pre-commit hook because the two catch
# different moments: the hook stops a bad commit, this tells you at session start
# whether the repo is ALREADY carrying something — including anything that
# arrived via --no-verify or before the hook was installed (23 JUL 2026).
#
# It is Ruby, so it cannot use run() above, which shells python3.
def privacy_repo():
    denylist = Path("scripts").parent / ".private" / "anonymization-denylist.txt"
    if not denylist.exists():
        return "skipped (no .private denylist in this checkout; name checks cannot run)"
    try:
        # LANG is commonly unset under a hook; the script pins UTF-8 internally as
        # of 23 JUL 2026, and this belt-and-braces keeps an older copy working.
        env = dict(os.environ)
        env.setdefault("LANG", "en_US.UTF-8")
        pr = subprocess.run(["scripts/privacy-audit-repo"], capture_output=True,
                            text=True, timeout=180, env=env)
    except Exception as e:
        return f"ERROR ({type(e).__name__})"
    out = (pr.stdout + pr.stderr).strip()
    if pr.returncode == 0:
        return "PASS (public fork clean: 0 denylist hits at HEAD, 0 in history, 0 record-identifier leaks)"
    tail = " / ".join(l.strip() for l in out.splitlines()[-3:] if l.strip())
    return f"** FINDINGS ** (exit {pr.returncode}) {tail[:200]}"

def writeback():
    """FS write-back queue depth, counted straight off the person entries.

    THE POINT IS THAT THERE IS NO QUEUE FILE. `FS_Writeback_Queue.md` was retired
    31 JUL 2026 after drifting in both directions across eight sessions (two
    executed write-backs still reading "queued" on their entries; seven of nine
    "no fs: key" rows silently resolved). The flag now lives on the person, whose
    entry already holds the evidence, and the count is derived here every session
    so nothing has to remember to look. Nothing else surfaces it: no lane draws
    this work and no gate fails when it grows.

    ** THE MATCH IS DELIBERATELY TOLERANT. ** The corpus held FIVE spellings when
    the grammar was written (`FS WRITE-BACK DONE`, `FS write-back DONE`, either
    with or without a leading check mark, plus the QUEUED forms), and the first
    version of this counter matched case-sensitively and undercounted DONE by
    four. Canonical is `**FS write-back QUEUED|DONE|DROPPED <date>**` per
    CLAUDE.method.md rule 8; this reads all of them."""
    import glob
    import re as _re
    pat = _re.compile(r"FS\s+write-?back\s+(QUEUED|DONE|DROPPED)", _re.IGNORECASE)
    n = {"QUEUED": 0, "DONE": 0, "DROPPED": 0}
    files = set()
    for f in glob.glob(os.path.join(VAULT, "Family_Tree*.md")):
        try:
            t = open(f, encoding="utf-8").read()
        except OSError:
            continue
        for m in pat.finditer(t):
            state = m.group(1).upper()
            n[state] += 1
            if state == "QUEUED":
                files.add(os.path.basename(f))
    closed = n["DONE"] + n["DROPPED"]
    if not n["QUEUED"]:
        return f"WRITEBACK: 0 queued ({closed} closed to date)  [operator-gated; nothing pending]"
    return (f"WRITEBACK: {n['QUEUED']} FS write-back(s) QUEUED across {len(files)} file(s), "
            f"{closed} closed to date ({n['DONE']} done / {n['DROPPED']} dropped) - "
            f"operator-gated, drained by prompt 1001; "
            f"grep -ric 'FS write-back QUEUED' Family_Tree*.md")

def check(label, fn, *args, **kw):
    return label, lambda: fn(*args, **kw)


CHECKS = [
    # THE PLAN COMES FIRST (29 JUL 2026): the banner used to lead with 10 integrity
    # gates and bury the work signals, which pointed sessions at INTEGRITY when the
    # stated priority is EXTENSION-first. The plan heartbeat is state-only (cheap);
    # the session's first COMMAND is phase 1 (`1005-session-start`); the plan itself is
    # phase 2's first command (`python3 scripts/session_plan.py`), which prints the
    # ranked worklist and draws the lane. Close with scripts/session_close.py.
    check("plan", run, "session_plan.py", r"PLAN:", args=["--heartbeat"], max_lines=1),
    check("integrity", run, "gen_person_index.py",
                          r"DUP_ID \(|MISSING_ID \(|DUP_FS_PID \(|COUPLE_NAME \(|HARD violations",
                          args=["--integrity"]),
    # prose_audit now also emits DATE_DRIFT (spec/structured-dates Spec 06): the
    # header-vs-field year sync gate for the two-store date model. Advisory,
    # baseline 0; a non-zero count means a header and its `- meta:` date field
    # disagree on the YEAR, which no other gate can see.
    check("prose_audit", run, "prose_audit.py",
                            r"ERROR issues:|WARN issues:|DATE_DRIFT:", max_lines=3),
    # Date-field GRAMMAR (date_grammar_audit.py), Q338. The three gates above reach
    # a date through `gdate.resolve_year()`, which is forgiving BY DESIGN: it returns
    # a year from '1969, Somewhereton, MA' and the comparison then matches. The
    # validator existed and no gate asked it. ⚠ SCOPE IS THE STORED META KEY, never
    # `PersonRecord.born` — that attribute FALLS BACK to the header parenthetical,
    # where the literal `unknown` and a trailing place are both LEGAL. Q338 measured
    # the attribute and reported 309 stored violations; re-measured 26 AUG 2026 with
    # two independent readers, the stored population is 2,322 fields and 0 invalid.
    # Baseline 0 — a non-zero here is a REGRESSION, not a backlog.
    check("date_grammar", run, "date_grammar_audit.py", r"DATE_GRAMMAR:",
                             args=["--heartbeat"], max_lines=1),
    check("header_xref", run, "header_xref_audit.py", r"HEADER_XREF violations:"),
    # Header grammar conformance (spec/header-grammar Spec 02). ADVISORY with a
    # large known baseline — the migration is Spec 04, so a non-zero number here
    # is the backlog, not a regression. Watch it go DOWN, and watch for it going
    # UP, which means a new entry was written in a dialect the grammar forbids.
    check("header_grammar", run, "header_audit.py", r"HEADER_GRAMMAR:"),
    check("dup_name", run, "dup_name_audit.py", r"DUP_NAME_STRONG:|DUP_NAME_POSSIBLE:"),
    # Generation-heading drift (gen_heading_audit.py): the `### Generation N`
    # heading vs the meta `generation:` field — two copies of one fact, same
    # defect class as DATE_DRIFT. 81 entries had drifted when the check landed
    # (29 JUL 2026), and in 80 of 81 the FIELD agreed with the edge graph — the
    # headings were lying. Advisory; drive to 0, then promote.
    check("gen-heading", run, "gen_heading_audit.py", r"GEN_HEADING_DRIFT:",
                            args=["--heartbeat"], max_lines=1),
    # Empty generation headings (manifest_audit.py), Q340 check 1. A File Index row
    # is written from a file's SECTION HEADINGS, and a split updates the row it
    # creates, never the row it EMPTIES — so four correct splits left a row naming
    # families that had gone. The empty heading is the upstream cause, which is why
    # this catches the stale row before anybody writes it. A section is RESOLVED by
    # a wikilink pointer naming where the people went; ⛔ do not test for the word
    # "moved" instead, the vault writes that pointer at least four ways. Advisory,
    # baseline 3 (all pre-existing) + 17 empty-but-pointered, which are not findings.
    # Check 2, MANIFEST_GEN_RANGE (baseline 17): a File Index row whose every
    # `Gen X-Y` claim disagrees with its file's real min/max `generation`. ⚠ TWO
    # measured rules, worth 26 -> 17 -> and back up to 21 if either is dropped: ANY
    # claim may match (a row carries its own range plus what it split away), and
    # only a RANGE is a claim (a bare `Gen 8` is a remark, not an assertion).
    # Check 3, MANIFEST_SURNAME_ABSENT (baseline 14): a row naming a family that IS
    # a vault surname but has no entry in the file the row describes. A LADDER, and
    # `--ladder` prints it: 465 raw -> 95 vault surnames -> 44 not in a linked file
    # -> 23 not a place -> 14 not in the row's own filename. ⚠ The spec's expected
    # "exclude tokens inside [[wikilinks]]" rule does almost NOTHING here: the
    # pointer dialect writes the family OUTSIDE the link. What works is the semantic
    # version -- present in a file the row LINKS to = correctly saying where they
    # went. ⛔ CANDIDATES, NOT VERDICTS: house/dynasty labels and bare-word "split
    # from X" clauses are legitimate prose and are NOT to be filtered away.
    check("manifest", run, "manifest_audit.py", r"MANIFEST_EMPTY_HEADING:",
                         args=["--heartbeat"], max_lines=1),
    # File-level frontmatter (frontmatter_audit.py): the layer no other gate reads.
    # On the reference vault 3 files had frontmatter that did not PARSE (unquoted
    # `: ` in a prose value), 2 had duplicate keys silently dropping data, and 10
    # carried session narratives in `updated:`. Advisory; baseline 0 as of 29 JUL
    # 2026 — a non-zero here is a REGRESSION, not a backlog.
    check("frontmatter", run, "frontmatter_audit.py", r"FRONTMATTER:",
                            args=["--heartbeat"], max_lines=1),
    # Both metrics from meta_presence_audit: META_PRESENCE (narrative with no meta
    # block — invisible to the integrity gate) and ORPHANED_META (meta block split
    # from its bold name, so the parser adopts the WRONG display name + vitals).
    check("meta_presence", run, "meta_presence_audit.py",
                              r"META_PRESENCE violations:|ORPHANED_META violations:",
                              max_lines=2),
    # Phase-2 edge-graph integrity (build_edges.py --validate): structural violations
    # (MALFORMED_EDGE_REF / dangling id refs / self-edges / broken spouse reciprocity)
    # must stay 0. PARENT-GEN MISMATCH is the UNEXPLAINED gen-numbering backlog signal,
    # not edge bugs; GEN_COLLAPSE is the subset the operator has declared as pedigree
    # collapse in .autoresearch.json and is expected to be non-zero (deferred 16).
    check("edges", run, "build_edges.py",
                      r"structural violations|PARENT-GEN MISMATCH \(|GEN_COLLAPSE \(|MALFORMED_EDGE_REF \(",
                      args=["--validate"]),
    # Entry-boundary attribution (spec/entry-boundary). ENTRY_MISATTRIBUTION is the
    # HARD one, baseline 0: any narrative line credited to an entry other than the
    # header that precedes it at line start means the census parser has lost a body
    # boundary — the silent defect that under-credited 92 people. SOURCE_MISATTRIBUTION
    # is the subset that lands on a `Sources` bullet, i.e. moves the census today.
    check("entry-boundary", run, "entry_boundary_audit.py", r"ENTRY_BOUNDARY:", max_lines=1),
    # Headless blocks (headless_block_audit.py): a person's body bullets left below a
    # blank line with no header of their own, which the parser folds into the entry
    # ABOVE -- Sources bullet and all. entry-boundary cannot see it (the Markdown
    # really does put the block under that entry). Advisory, baseline 0; a candidate
    # list calibrated on real rows, so READ each one before moving anything.
    check("headless", run, "headless_block_audit.py", r"HEADLESS_BLOCK:", max_lines=1),
    # Generation labels vs the GRAPH (generation_audit.py). build_edges --validate
    # compares ONE edge at a time and is blind to a label that is wrong consistently
    # — which is the failure that happened: an edge DISPROVED and detached 03 AUG
    # left every generation computed through it behind, surfacing two weeks later as
    # four unrelated-looking mismatches. Baseline 0.
    # ⛔ The walk is COLLAPSE-AWARE and must stay so: a naive shortest-path walk
    # flags the whole ancestry above every declared collapse (26 rows, all correct)
    # and acting on it would silently undo the declarations.
    check("gen-drift", run, "generation_audit.py", r"GEN_DRIFT:", args=["--heartbeat"], max_lines=1),
    # Cross-edge chronology (chronology_audit.py): a person against their PARENTS,
    # reported only when the contradiction survives the MOST FAVOURABLE reading of
    # both date ranges. ⚠ WIRED HERE 24 AUG 2026 — the audit baseline had asserted
    # "CHRONOLOGY 0" since 04 AUG while NOTHING measured it: the script was in
    # neither this banner nor the vault pre-commit hook, so the claim was a memory
    # of a hand-run, not a reading. A baseline nothing computes is a baseline that
    # cannot regress out loud. Baseline 0; the strained-but-possible edges are a
    # separate, deliberately unreported population (--advisory lists them).
    check("chronology", run, "chronology_audit.py", r"CHRONOLOGY:", max_lines=1),
    check("watchlist", run, "watchlist_age.py", r"Watchlist:"),
    # New-Records Watch (discovery) aging: reads .maintenance.json `new_records`
    # tiers (A/B/C = 90/180/365d) + prints per-tier DUE/OK. Sibling of the
    # contributor-change watchlist; registry in New_Records_Watch.md.
    check("new-records", run, "new_records_age.py", r"New-Records:", max_lines=1),
    # Profile-review rotation (profile_review.py --heartbeat): the THIRD timed loop,
    # asking whether a SLICE of the vault has gained new sources / relationships /
    # vitals on FS, WikiTree or Ancestry since we last looked. Reads .maintenance.json
    # `profile_review` + profile_review_snapshots.json only -- no census, so it is
    # cheap. Absent config => a "not configured" line, so the check stays upstream-safe.
    check("profile-review", run, "profile_review.py", r"Profile-Review:",
                               args=["--heartbeat"], max_lines=1),
    # Question slice (question_drain.py --heartbeat): the register's NET FLOW (raised vs
    # closed, from the headings, 14 and 30 days) and whether the last slice was fully
    # recorded. Added 18 SEP 2026: the register grew +59 in 30 days while the only drain
    # rule waited for a lane to run dry. DUE every sitting, like the profile-review slice.
    check("question-drain", run, "question_drain.py", r"Question-Drain:",
                               args=["--heartbeat"], max_lines=1),
    # Biography slice (bio_slice.py --heartbeat): BIO_COMPLETE plus what the last few
    # slices WROTE, measured as facets gained. Added 22 SEP 2026 (operator): no lane's
    # unit credited writing a life. DUE every sitting, like the question slice.
    check("bio-slice", run, "bio_slice.py", r"Bio-Slice:",
                          args=["--heartbeat"], max_lines=1),
    check("handoff", next_session_size),
    # Handoff close-block conformance (handoff_lint.py --quiet). ADVISORY; promote to
    # blocking once its baseline is 0. Checks the item-12 template: required fields
    # (RETRACTIONS and NEGATIVES / DO-NOT-REDO especially), the ~120-line cap, that
    # exactly ONE close block is live, and that no banner-computed metric has been
    # hand-copied into prose — the failure mode that carried `SOURCE_GAP 218` forward
    # while the live value was 243. READ THE FLAGGED ROWS before trusting the count.
    check("handoff-lint", run, "handoff_lint.py", r"HANDOFF_LINT:", args=["--quiet"], max_lines=1),
    check("housekeeping", run, "size_heartbeat.py", r"HOUSEKEEPING", max_lines=1),
    # Open_Questions heading grammar (archive_sections.py --lint-headings). ADVISORY,
    # baseline 0. A heading whose terminal-status slot holds a provenance clause
    # ("— raised <date>") CANNOT ARCHIVE once resolved, because the status is read as
    # the text after the LAST em-dash — so resolved blocks accumulate inline while the
    # archiver truthfully reports "nothing to archive". Found in 28 of 144 questions on
    # 11 AUG 2026 (2 already blocking, 26 latent); all 28 fixed, hence baseline 0.
    # A NON-ZERO IS A FUTURE SILENT BACKLOG, not a present error — fix the heading.
    check("oq-headings", run, "archive_sections.py", r"HEADING_LINT",
                            args=["--lint-headings"], max_lines=1),
    # Did an archive run MOVE THE HEADING AND LEAVE THE WRITE-UP BEHIND? Baselines:
    # EMPTY 0, TRUNCATED 1 (one legacy layout artifact, see the lint_archive
    # docstring). Found 14 AUG 2026: 8 questions whose resolutions had been orphaned
    # into unrelated live questions, in the wrong lineage shards, by the pre-fix
    # splitter. ⚠ A STUB COUNT ALONE DOES NOT SEE THIS -- six of the eight stored
    # 10-23 plausible lines; one stored its "what would settle it" plan under a
    # RESOLVED heading, which invites the work to be redone.
    check("oq-archive", run, "archive_sections.py", r"ARCHIVE_LINT",
                           args=["--lint-archive"], max_lines=1),
    # Register STRUCTURE (question_audit.py). The HARD half (baseline 0): a live block
    # below the Resolved index (the index-rebuild blast radius that destroyed a live
    # question), a duplicated live Q number, and a ZOMBIE -- a live block whose number
    # is already terminal in the Resolved store (Q197 sat that way for 9 days, being
    # indexed and offered as work). The pre-commit hook blocks new ones; this line
    # watches the whole register. Advisory tail: BIG_BLOCK (>=15 KB of accreted
    # narration -- triage current state up, chronology to logs/) and RESOLVERLESS.
    check("oq-structure", run, "question_audit.py", r"QUESTION_AUDIT:", max_lines=1),
    # The MIGRATE-OR-NEGATE backlog (Q211, operator decision 14 AUG 2026). ADVISORY and
    # deliberately NOT 0: ~91% of it is ordinary evidence nobody migrated, and bulk-
    # negating would destroy real citations. The BLOCKING half is the pre-commit
    # `--changed-only` gate, so this number should only ever go DOWN.
    check("bare-arks", run, "bare_ark_audit.py", r"BARE_ARK backlog", max_lines=1),
    # Question-register size + triage counts (gen_question_index.py --heartbeat).
    # ** THE COUNTS ARE COMPUTED, NEVER COPIED. ** The register outgrew a single
    # context (~800 KB / ~206k tokens at 146 live questions) while the vault's own
    # prose still described it as "~310 KB" -- 2.6x stale. A hand-written size is a
    # number that lies; this line regenerates it every session. `Open_Questions_Index.md`
    # is the READABLE view (~26 KB, one Read); if it disagrees with this line, the
    # snapshot is stale -- regenerate with `gen_question_index.py --write`.
    check("questions", run, "gen_question_index.py", r"QUESTIONS:",
                          args=["--heartbeat"], max_lines=1),
    # Recipe-S FS source-harvest coverage + cadence (harvest_sources.py --heartbeat):
    # SOURCE_GAP/LOW/WELL counts + DUE/OK vs the .maintenance.json `harvest` cadence.
    # Living-person exposure INSIDE the narratives (check_narrative_privacy.py):
    # an exact birth date, address or contact detail on a `living`/`unknown` row.
    # ⚠ WIRED HERE 24 AUG 2026 for the same reason as chronology above — the
    # baseline recorded "1 = ACCEPTED (operator 03 AUG) … a SECOND one would be [a
    # regression]" and nothing was counting, so the second one would have arrived
    # silently. This is the check whose failure mode is a real living relative's
    # data, which is precisely the one that must not run on remembering to run it.
    # ⛔ Do NOT print the offending value here — the count and the file are enough.
    check("narrative-privacy", run, "check_narrative_privacy.py",
                                  r"check_narrative_privacy:", max_lines=1,
                                  stderr=True),
    check("privacy-repo", privacy_repo),
    check("recipe-s", run, "harvest_sources.py", r"RECIPE-S:", args=["--heartbeat"], max_lines=1),
    # Extension frontier (extension_frontier.py --heartbeat): SILENT = parentless AND
    # no stated reason. STANDING GOAL IS SILENT 0 — every row exits either by gaining
    # parents or by gaining a written reason. Surfaced every session so the goal is
    # standing rather than remembered; the trailing "[review]" counts DECLARED rows
    # that cite no source or route, which is the cheap-win failure mode.
    check("frontier", run, "extension_frontier.py", r"FRONTIER:", args=["--heartbeat"], max_lines=1),
    # BIOGRAPHICAL completeness (bio_completeness.py), which is a DIFFERENT AXIS from
    # the source census above: that one counts RECORDS, this one asks whether a life
    # has actually been written. An entry with 30 ARKs and no prose scores
    # WELL_SOURCED and is not finished work. Standing goal (operator, 01 AUG 2026):
    # "every person in the vault to have as complete a biographical entry as
    # possible". Reported every session so it cannot drift back into an intention.
    check("bio", run, "bio_completeness.py", r"BIO_COMPLETE", args=["--heartbeat"], max_lines=1),
    # FS write-back queue, counted off the ENTRIES (no queue file exists -- see the
    # writeback() docstring). Operator-gated work that no lane draws and no gate
    # counts, so the banner is the only thing that keeps it visible.
    check("writeback", writeback),
    # Write-back ITEM grammar (writeback_audit.py). The line above counts marker
    # TOKENS; this parses each item's BODY against rule 8. ⛔ IT EXISTS BECAUSE FOUR
    # HAND-WRITTEN READERS GAVE FOUR ANSWERS to one question (how many QUEUED items
    # lack an evidence clause: 7, 1, 24, 63 — the truth is 1, and that item is
    # correctly formed and HELD). ⚠ Three traps, all pinned in the test: an item
    # starts at the MARKER not the bullet (one live item sits mid-line); the evidence
    # clause has THREE legitimate forms, and demanding a plain locator scores the
    # `~`-negated DETACH shape as missing; and rule 8's "never commas" governs the
    # SLOT SEPARATOR, not commas in the action prose. Baseline 1.
    check("writeback-grammar", run, "writeback_audit.py", r"WRITEBACK_GRAMMAR:",
                                  args=["--heartbeat"], max_lines=1),
]


def collect(report=lambda label, text: None):
    """Run every check at once; results come back in CHECKS order.

    Each check is its own process that only READS the vault, so they are
    independent. Eight at a time leaves the machine usable."""
    def one(item):
        label, fn = item
        try:
            text = fn()
        except Exception as e:
            text = f"FAILED ({type(e).__name__}: {e})"
        report(label, text)
        return label, text
    with cf.ThreadPoolExecutor(min(8, os.cpu_count() or 2)) as ex:
        return list(ex.map(one, CHECKS))

# The project-specific "known baseline" (which advisory findings are expected and
# at what counts) lives in an OPTIONAL vault-local file so this hook stays generic.
# If the file is absent, fall back to a neutral reminder.
#
# CURRENT BASELINE ONLY: the file is injected into context EVERY session, and by
# 29 JUL 2026 it had accumulated 712 lines of appended history (~14k tokens per
# session, the single largest context cost of the whole suite). Superseded blocks
# now live in .audit_baseline_history.txt; as a guard against the history creeping
# back, this hook injects only the content ABOVE the first `----` divider line,
# and hard-caps the injected baseline (with an explicit truncation note).
#
# ** THE CAP WAS RAISED 4000 -> 6000 ON 04 AUG 2026, AND A HEADROOM LINE ADDED,
# because the cap kept firing on the WRONG failure (operator: "we keep running
# into that 4000 character limit"). ** Three things were wrong with it:
#   1. It was written to catch HISTORY CREEPING BACK -- a 712-line, unmistakable
#      regression -- but what actually tripped it was CURRENT, legitimate content
#      growing by ~200 chars. The cap cannot tell those apart. The `----` divider
#      above is the guard that actually stops the history case, and it works: the
#      history file sits at ~64 KB and never reaches context.
#   2. ** WHAT IT DROPPED WAS POSITIONAL, NOT BY IMPORTANCE. ** Truncating at a
#      byte offset kills whatever is LAST in the file, and this vault had put its
#      CONTEXT RULES block -- the most operationally load-bearing lines in it --
#      at the very end. The least expendable content was structurally first to go.
#      (Fixed on the vault side too: CONTEXT RULES moved to the TOP of the file.)
#   3. ** NOTHING REPORTED THE SIZE UNTIL IT WAS ALREADY TOO LATE. ** The only
#      signal was the truncation note itself, i.e. after content had been lost.
#      The `baseline ->` part now prints chars/cap and the headroom EVERY session,
#      so growth is visible while there is still room to act on it.
# The baseline is ~half of an ~8 KB banner, so the extra 2 KB is a small price for
# not amputating the tail; the divider, not the cap, is what bounds the real risk.
#
# ** RAISED 6000 -> 7500 ON 14 AUG 2026 (operator-directed), FOR THE SAME REASON AS
# THE FIRST RAISE. ** The file sat at 5975/6000 -- 25 chars of headroom -- so a
# verified do-not-redo finding (a new `oq-archive` gate and the one legacy row that
# is expected to trip it) could not be recorded without cutting an unrelated line to
# make room. That trade is the failure mode, not the safeguard: the cap was built to
# catch 712 lines of history creeping back, and instead it was rationing ~50 chars of
# current, load-bearing content. Reasoning (1) and (2) above still hold verbatim --
# the `----` divider is what actually bounds the history risk, and truncation is
# still positional, so the file must stay ordered by IMPORTANCE.
# ⚠ Raising the cap does NOT retire the discipline: keep the file CURRENT-only, move
# superseded blocks to .audit_baseline_history.txt, and READ THE BANNER after editing
# rather than trusting your own character count.
BASELINE_CAP = 7500
_bp = VAULT / ".audit_baseline.txt"
_bl_note = ""
if _bp.exists():
    baseline = _bp.read_text(encoding="utf-8")
    _kept = []
    for _ln in baseline.splitlines():
        if _ln.strip().startswith("----"):
            _kept.append("[baseline truncated at history divider; rest in .audit_baseline_history.txt]")
            break
        _kept.append(_ln)
    baseline = "\n".join(_kept).strip()
    _bl_chars = len(baseline)
    if _bl_chars > BASELINE_CAP:
        baseline = baseline[:BASELINE_CAP] + (
            f" [!! BASELINE TRUNCATED at {BASELINE_CAP} chars -- {_bl_chars - BASELINE_CAP} chars of the"
            " TAIL of .audit_baseline.txt were DROPPED and you are not seeing them. Trim the file to"
            " CURRENT state only; move superseded blocks below a `----` divider.]")
        _bl_note = (f"baseline -> !! TRUNCATED: {_bl_chars}/{BASELINE_CAP} chars, "
                    f"{_bl_chars - BASELINE_CAP} DROPPED from the tail -- trim .audit_baseline.txt")
    else:
        _bl_note = (f"baseline -> {_bl_chars}/{BASELINE_CAP} chars "
                    f"(headroom {BASELINE_CAP - _bl_chars}; keep it CURRENT-only)")
else:
    _bl_note = "baseline -> no .audit_baseline.txt in this vault (neutral reminder injected instead)"
    baseline = ("Compare against your project's known baseline; investigate anything above it "
                "before new vault work. The pre-commit hook enforces gen_person_index --integrity "
                "(HARD: unique id + complete meta) on every vault commit; prose_audit + header_xref "
                "are advisory.")
# WHICH VAULT, AND HOW IT WAS CHOSEN. The bash chain above always names its
# source; an `env` resolution is an explicit operator choice and needs no
# confirmation, while a fallback one does. A hook cannot ask, so the agent is
# told to — and is given the exact command prefix, since env vars do not
# survive between the agent's shell calls.
_src = os.environ.get("AUTORESEARCH_VAULT_SOURCE", "env")
_prefix = f'AUTORESEARCH_VAULT="{VAULT}"'
if _src == "env":
    _vline = f"VAULT: {VAULT.name} (source: explicit AUTORESEARCH_VAULT). Prefix your own commands: {_prefix}"
else:
    _how = {"last-session": "the vault this project audited LAST session (.claude/last_vault)",
            "sole-candidate": "the only vault-looking directory in the project"}.get(_src, _src)
    _vline = (f"VAULT: {VAULT.name} (source: {_src} — NOT an explicit choice this session; resolved as {_how}). "
              f"CONFIRM this is the intended vault with the operator in your first reply, before any write; "
              f"to switch: bash scripts/session_audit.sh --set-vault /path/to/other-vault. "
              f"Prefix your own commands: {_prefix}")
_head = f"VAULT AUDIT SUITE (SessionStart hook, scripts/session_audit.sh): {_vline} || "


def full_report(results):
    return (_head + " || ".join([f"{k} -> {v}" for k, v in results] + [_bl_note])
            + ". " + baseline)


def save(text):
    """Replace the file in one step, so a reader never sees half a report."""
    try:
        LAST_AUDIT.parent.mkdir(exist_ok=True)
        tmp = LAST_AUDIT.with_name(f"{LAST_AUDIT.name}.{os.getpid()}")
        tmp.write_text(text, encoding="utf-8")
        tmp.replace(LAST_AUDIT)
    except OSError:
        pass


def clip(text, limit):
    """Cut to `limit` UTF-8 bytes without splitting a character."""
    return text.encode("utf-8")[:max(0, limit)].decode("utf-8", "ignore")


def hook_report():
    """What is ready by the deadline. A child process finishes the rest."""
    _stamp = time.strftime("%Y-%m-%d %H:%M:%S")
    # Overwrite the previous run first: an old report must not pass for this one.
    save(f"AUDIT STARTED {_stamp}, STILL RUNNING. Read this file again in a few seconds.\n")
    fd, progress = tempfile.mkstemp(prefix="session_audit_")
    if os.fork() == 0:
        # Its own session and no pipes, so Claude Code neither waits for it nor
        # stops it with the hook. Forked BEFORE any thread exists.
        try:
            os.setsid()
            null = os.open(os.devnull, os.O_RDWR)
            for n in (0, 1, 2):
                os.dup2(null, n)

            def report(label, text):
                # One write per line on the inherited handle; the parent may already
                # have removed the file's name, which does not matter to a handle.
                os.write(fd, (json.dumps([label, text]) + "\n").encode("utf-8"))
            results = collect(report)
            save(f"AUDIT COMPLETE, started {_stamp}, took {time.time() - STARTED:.0f} s\n\n"
                 + full_report(results).replace(" || ", "\n") + "\n")
        finally:
            os._exit(0)
    os.close(fd)
    done = {}
    while True:
        with open(progress, encoding="utf-8") as f:
            rows = f.read().split("\n")[:-1]   # the last piece may be half-written
        done = dict(json.loads(r) for r in rows)
        if len(done) == len(CHECKS) or time.time() - STARTED > HOOK_DEADLINE:
            break
        time.sleep(0.05)
    os.unlink(progress)
    waiting = [k for k, _ in CHECKS if k not in done]
    state = (f"!! {len(waiting)} CHECK(S) STILL RUNNING, NO VALUE YET: {', '.join(waiting)}. "
             f"Read {LAST_AUDIT} for them before research (it says AUDIT COMPLETE when done)"
             if waiting else f"all {len(CHECKS)} checks finished; whole report in {LAST_AUDIT}")
    lines = [f"{k} -> " + (done[k] if len(done[k]) <= HOOK_PART_CHARS
                           else done[k][:HOOK_PART_CHARS] + f" [cut; see {LAST_AUDIT}]")
             for k, _ in CHECKS if k in done]
    text = _head + " || ".join([state] + lines + [_bl_note]) + ". "
    note = f" [baseline cut to fit; READ {_bp} before comparing gates]"
    room = HOOK_BYTES - len(text.encode("utf-8"))
    if len(baseline.encode("utf-8")) <= room:
        return text + baseline
    return clip(text + clip(baseline, room - len(note.encode("utf-8"))), HOOK_BYTES - len(note.encode("utf-8"))) + note


if HOOK:
    ctx = hook_report()
else:
    _results = collect()
    ctx = full_report(_results)
    save(f"AUDIT COMPLETE, started {time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(STARTED))}, "
         f"took {time.time() - STARTED:.0f} s\n\n" + ctx.replace(" || ", "\n") + "\n")
print(json.dumps({"hookSpecificOutput": {"hookEventName": "SessionStart",
                                          "additionalContext": ctx}}))
PY
