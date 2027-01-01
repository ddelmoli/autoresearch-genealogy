#!/usr/bin/env python3
"""Pin prior_search.py: the look-up that answers "have we already done this?".

  (a) terms AND within one line, `A|B` is either spelling, case and accents are ignored;
  (b) a CLOSED question and the LATER part of a long block are both found (the two ways
      real work was repeated);
  (c) an entry hit names the person it belongs to, and generated lines are not hits;
  (d) a long line is shown around the match;
  (e) --add files newest first, refuses a repeat and refuses an unknown heading.
"""
import os
import pathlib
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import prior_search as P

fails = []


def check(cond, msg):
    print(("PASS " if cond else "FAIL ") + msg)
    if not cond:
        fails.append(msg)


with tempfile.TemporaryDirectory() as d:
    v = pathlib.Path(d)
    (v / "logs").mkdir()
    (v / ".autoresearch.json").write_text('{"person_model": "narrative"}')
    (v / "Searches_Done.md").write_text(
        "# Searches done\n\n## Testland\n\n- #4: Exampleton deaths 1870 for Jane Example: none\n")
    (v / "Route_Register.md").write_text("## Family_Tree_Test\n\n- ⊘ Exampleton has no births\n")
    (v / "Open_Questions.md").write_text(
        "### 5. Who was Jane? (raised 01 AUG 2026)\n\nOpening text.\n\n## Later part\n\n"
        "The 1676 sentence of Mary Examplê was read: another woman.\n")
    (v / "Open_Questions_Resolved.md").write_text(
        "### 3. Old one — RESOLVED 02 AUG 2026 (done)\n\nThe Examplowski act of 1886 is ours.\n")
    (v / "Family_Tree_Test.md").write_text(
        "### Generation 5: Test\n\n**Jane Example** (b. 1840, Exampleton)\n"
        "- meta: {id: P-7K3QM2, life_status: deceased, generation: 5}\n"
        "- **Prior work** (1 session): [[logs/exampleton]]\n"
        "- " + "filler " * 90 + "her marriage at Exampleton was read.\n")
    (v / "logs" / "2026-08-01-a.md").write_text("Exampleton read whole\n")
    R = lambda *t: dict(P.search(v, t))

    check(len(R("exampleton", "jane")["SEARCHES"]) == 1, "(a) AND, case ignored")
    check(not R("exampleton", "1999")["SEARCHES"], "(a) a missing term means no hit")
    check(len(R("nosuch|Exampleton", "1870")["SEARCHES"]) == 1, "(a) A|B is either")
    check(P.fold("Łódź") == "lodz", "(a) accents and barred l fold")
    q = R("example", "1676")["QUESTIONS"]
    check(len(q) == 1 and q[0][0] == "Q5 [LIVE]", "(b) the later part of a block is searched")
    q = R("Examplowski", "1886")["QUESTIONS"]
    check(len(q) == 1 and q[0][0].startswith("Q3 [RESOLVED"), "(b) a closed question is searched")
    e = R("exampleton", "marriage")["ENTRIES"]
    check(len(e) == 1 and e[0][0] == "P-7K3QM2 Jane Example", "(c) an entry hit names the person")
    check(not any("Prior work" in w for _, w in R("exampleton")["ENTRIES"]), "(c) no generated lines")
    check("marriage at Exampleton" in e[0][1] and len(e[0][1]) < 320, "(d) clipped around the match")
    check(len(R("exampleton")["ROUTES"]) == 1 and len(R("exampleton")["LOGS"]) == 1, "routes and logs")
    try:
        P.search(v, [" "]); check(False, "a blank term is refused")
    except ValueError:
        check(True, "a blank term is refused")

    t = (v / "Searches_Done.md").read_text()
    n = P.add_row(t, "Testland", "New one.", 9)
    check(n.index("#9: New one") < n.index("#4: "), "(e) newest first")
    for args, why in ((("Testland", "New one", 9), "repeat"), (("Nowhere", "x", 9), "unknown heading")):
        try:
            P.add_row(n, *args); check(False, f"(e) {why} refused")
        except ValueError:
            check(True, f"(e) {why} refused")
    check("## Nowhere\n\n- #9: x\n" in P.add_row(n, "Nowhere", "x", 9, True), "(e) --new-line creates")

print("FAILED" if fails else "ok")
sys.exit(1 if fails else 0)
