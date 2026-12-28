#!/usr/bin/env python3
"""Watchlist aging heartbeat.

Reports how long it is since each tier of the vault's Watchlist.md was last checked, and
whether it is OVERDUE. Run alone or from the SessionStart audit (scripts/session_audit.sh),
which reads the line beginning "Watchlist:".

EACH TIER HAS ITS OWN DATE (28 DEC 2026). One shared `last_checked` used to cover all three,
so every monthly Tier 1 check also reset Tiers 2 and 3. On the reference vault both had gone
unchecked for six months while this line said OK. The frontmatter keys are:

    last_checked_t1: 2026-12-27
    last_checked_t2: 2026-06-16
    last_checked_t3: 2026-06-16

The first YYYY-MM-DD in a value is read, so a note may follow it. `never` means due. Set a
tier's date only after every row in it was checked. An old single `last_checked` counts for
Tier 1 only; the other tiers then report NO DATE, which is due and never OK.

A new row says NO BASELINE YET until it is first read. Those rows are counted in the line,
because a tier can be in date while a row just added to it has never been looked at.

Intervals (days): Tier 1 = 30, Tier 2 = 90, Tier 3 = 180. Overdue when days >= interval.
"""
import os
import re
import sys
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vault_config

VAULT = vault_config.resolve_vault_optional()  # None => no vault; main() re-raises
WATCHLIST = os.path.join(VAULT, "Watchlist.md") if VAULT else None
TIERS = [("T1", 30), ("T2", 90), ("T3", 180)]


def frontmatter(text):
    """The YAML block at the top, so that a date in the prose is never read as a check."""
    m = re.match(r"---\n(.*?)\n---", text, re.S)
    return m.group(1) if m else ""


def tier_date(front, tier):
    """(date or None, why not). `tier` is T1, T2 or T3."""
    keys = [f"last_checked_{tier.lower()}"] + (["last_checked"] if tier == "T1" else [])
    for key in keys:
        m = re.search(rf"(?m)^{key}:[ \t]*(.*)$", front)
        if not m:
            continue
        d = re.search(r"\d{4}-\d{2}-\d{2}", m.group(1))
        try:
            return (date.fromisoformat(d.group(0)), "") if d else (
                None, "never checked" if re.search(r"\bnever\b", m.group(1), re.I) else "UNREADABLE DATE")
        except ValueError:
            return None, "UNREADABLE DATE"
    return None, "NO DATE"


def report(front, today):
    """(the status line, the tiers that are due)."""
    parts, due = [], []
    for name, interval in TIERS:
        last, why = tier_date(front, name)
        if last is None:
            state, late = f"DUE, {why}", True
        else:
            days = (today - last).days
            late = days >= interval or days < 0
            state = f"{'DATE IN THE FUTURE' if days < 0 else 'OVERDUE' if late else 'OK'}, {days}d ago ({last})"
        parts.append(f"{name}({interval}d): {state}")
        if late:
            due.append(name)
    return "Watchlist: " + "; ".join(parts), due


def unread_rows(text):
    """Table rows that have never been read."""
    return sum(line.startswith("|") and "NO BASELINE YET" in line for line in text.splitlines())


def main():
    vault_config.require_vault(VAULT)
    try:
        with open(WATCHLIST, encoding="utf-8") as f:
            text = f.read()
    except FileNotFoundError:
        print(f"Watchlist: MISSING, cannot tell what is due ({WATCHLIST})")
        return
    line, due = report(frontmatter(text), date.today())
    unread = unread_rows(text)
    print(line + (f"; {unread} new row(s) need a first reading" if unread else ""))
    if due:
        print(f"Watchlist: ACTION: check every row in {', '.join(due)}, then set that tier's own "
              f"last_checked_tN date in {WATCHLIST}.")


if __name__ == "__main__":
    main()
    sys.exit(0)
