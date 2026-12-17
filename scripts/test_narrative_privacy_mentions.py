#!/usr/bin/env python3
"""test_narrative_privacy_mentions.py — pass 2 (`check_mentions`) of
check_narrative_privacy.py: which exact dates are attributed to a living person.

Runnable with no test framework: `python3 test_narrative_privacy_mentions.py`
(exit 0 = pass).

WHY THIS EXISTS. A batch of living cousins' stub entries (16 DEC 2026) moved
pass 2 from its one accepted finding to 25, every new one a false positive of
one of four shapes:

  * a living person's name is a run inside a longer, dead person's name
    ("Bertram Cyril Example" for a living "Cyril D. Example");
  * a dead namesake's DEATH date, or a birth long before the 110-year
    presumption, beside the same name;
  * the forename + surname short variant built from "... Jr." as "Barnaby Jr.",
    and the same short name shared by a living son and his late father;
  * a deceased person's HEADER directly after a living sibling's stub, read as
    the sibling's entry body because the header sits above its own meta line.

A gate that fires on its own noise hides the next real leak, so these are
pinned here, and so is the other half: every shape that IS a leak still fires.
"""
import datetime
import json
import os
import shutil
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vault_config
import check_narrative_privacy as cnp

PASS = 0
FAIL = 0
Y = datetime.date.today().year


def check(cond, label):
    global PASS, FAIL
    if cond:
        PASS += 1
        print(f"  ok   {label}")
    else:
        FAIL += 1
        print(f"  FAIL {label}")


TREE = f"""### Generation 2

**Cyril D. Example** (living)
- meta: {{id: P-LIVA01, profile_status: stub, life_status: living, generation: 2}}

**Bertram Cyril Example** (b. 2 FEB {Y - 80}, Springfield; d. 3 JUN {Y - 30})
- meta: {{id: P-DEAD01, profile_status: partial, life_status: deceased, generation: 3}}

**Barnaby E. Sample Jr.** (living)
- meta: {{id: P-LIVA02, profile_status: stub, life_status: living, generation: 2}}

**Orrin A. Placeholder Jr.** (living)
- meta: {{id: P-LIVA03, profile_status: stub, life_status: living, generation: 2}}

**Orrin Abel Placeholder** (b. 11 NOV {Y - 105}; d. 6 AUG {Y - 33})
- meta: {{id: P-DEAD02, profile_status: partial, life_status: deceased, generation: 3}}

**Ada Q. Stub** (living)
- meta: {{id: P-LIVA04, profile_status: stub, life_status: living, generation: 2}}

**Ansel Z. Cousin** (b. 9 OCT {Y - 80}, Springfield; d. 15 JUL {Y - 4})
- meta: {{id: P-DEAD03, profile_status: partial, life_status: deceased, generation: 2}}

**Mona Example** (living)
- meta: {{id: P-LIVA05, profile_status: stub, life_status: living, generation: 2}}
- Massachusetts birth record (21 SEP {Y - 40}): not indexed.

**Ulla Unknown Person** (unknown)
- meta: {{id: P-UNKA01, profile_status: stub, life_status: unknown, generation: 2}}
"""

DERIVED = f"""# Derived table

- Bertram Cyril Example, b. 2 FEB {Y - 80}, a namesake inside a longer name.
- Cyril D. Example (Gen 6), d. 28 FEB {Y - 100}, the dead namesake's death.
- Cyril D. Example, b. 17 APR {Y - 182}, far older than any living person.
- Barnaby Jr. 1701 in a colonial list, born 8 JAN {Y - 300}.
- Orrin Placeholder, born 11 NOV {Y - 105}, the late father.
- Cyril D. Example, b. 25 OCT {Y - 50}, LEAK by full name.
- Barnaby Sample, b. 25 OCT {Y - 50}, LEAK by the suffix-free short variant.
- Ulla Unknown Person, d. 19 JUN {Y - 2}, LEAK: unknown stays fail-closed on death.
"""


def make_vault():
    d = tempfile.mkdtemp(prefix="privacy-mentions-")
    with open(os.path.join(d, ".autoresearch.json"), "w") as fh:
        json.dump({"person_model": "narrative"}, fh)
    with open(os.path.join(d, "Family_Tree_Fixture.md"), "w") as fh:
        fh.write(TREE)
    with open(os.path.join(d, "Derived.md"), "w") as fh:
        fh.write(DERIVED)
    vault_config.load_config.cache_clear()
    return d


def main():
    # ---- the short variant ------------------------------------------------ #
    check(cnp._short_variant("Barnaby E. Sample Jr.") == "Barnaby Sample",
          "short variant skips a generational suffix")
    check(cnp._short_variant("Ada Q. Stub") == "Ada Stub", "short variant = forename + surname")

    v = make_vault()
    try:
        names = cnp._living_names(v)
        check("Orrin Placeholder" not in names,
              "a short variant shared with a deceased person does not attribute")
        check("Orrin A. Placeholder Jr." in names, "the full name still attributes")
        check("Barnaby Jr." not in names, "no 'Forename Jr.' variant is built")

        hits = cnp.check_mentions(v)
        by_line = {}
        for h in hits:
            loc = h.split(": ", 1)[0]
            by_line[loc] = h

        def flagged(rel, needle):
            text = open(os.path.join(v, rel)).read().splitlines()
            ln = next(i for i, line in enumerate(text, 1) if needle in line)
            return by_line.get(f"{rel}:{ln}")

        # Not leaks.
        tree = "Family_Tree_Fixture.md"
        check(not flagged(tree, "**Bertram Cyril Example**"),
              "a dead person's header containing a living name is not a leak")
        check(not flagged(tree, "**Orrin Abel Placeholder**"),
              "the late father's header is not the living son's")
        check(not flagged(tree, "**Ansel Z. Cousin**"),
              "a header after a living stub belongs to its own entry, not the stub")
        for needle in ("Bertram Cyril Example, b.", "(Gen 6), d.", f"b. 17 APR {Y - 182}",
                       "Barnaby Jr. 1701", "Orrin Placeholder, born"):
            check(not flagged("Derived.md", needle), f"not a leak: {needle!r}")

        # Still leaks.
        check(flagged(tree, "Massachusetts birth record") is not None,
              "LEAK: an unnamed birth line in a living person's own entry body")
        for needle, pid in ((f"Cyril D. Example, b. 25 OCT", "P-LIVA01"),
                            ("Barnaby Sample, b.", "P-LIVA02"),
                            ("Ulla Unknown Person, d.", "P-UNKA01")):
            h = flagged("Derived.md", needle)
            check(h is not None and pid in h, f"LEAK still caught: {needle!r} -> {pid}")
        check(not any(str(Y - 50) in h for h in hits),
              "messages never echo the date value")
    finally:
        shutil.rmtree(v)

    print(f"\n{PASS} passed, {FAIL} failed")
    raise SystemExit(1 if FAIL else 0)


if __name__ == "__main__":
    main()
