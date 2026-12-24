#!/usr/bin/env python3
"""Regression tests for weakest_link_report.py (synthetic people only).

Runnable with no test framework: `python3 test_weakest_link_report.py`.

What is pinned, each with its negative control:
  - a weak person or an unproven link caps everyone ABOVE it, never the person
  - the best line wins when two lines reach one ancestor
  - a `?` judged a FamilySearch gap only does not cap; any other reason does
  - ungraded and living people do not cap
  - FREES counts what settling ONE step changes, so it differs from HOLDS
  - a vault with no anchor fails loudly instead of reporting zero weak links
"""
import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import person_store as PS  # noqa: E402
import weakest_link_report as W  # noqa: E402

STRONG, MODERATE, SPEC = "strong_signal", "moderate_signal", "speculative"


def person(pid, parents=(), tier=STRONG, life="deceased", adjudicated=(), why=None):
    rec = PS.PersonRecord(id=pid, name=pid, evidence_tier=tier, life_status=life,
                          parents=list(parents), adjudicated=list(adjudicated))
    if why:
        rec.raw = {"line": f"- meta: {{id: {pid}, adjudicated_why: {why}}}"}
    return rec


def tree(*recs):
    return {r.id: r for r in recs}


class TestCaps(unittest.TestCase):
    def test_sound_line_holds_nobody(self):
        rep = W.build(tree(person("ME", ["A"]), person("A", ["B"]), person("B")), ["ME"])
        self.assertEqual((rep["held"], rep["rows"], rep["strong"]), (0, [], 2))

    def test_weak_person_caps_those_above_and_not_themself(self):
        people = tree(person("ME", ["A"]), person("A", ["B"], MODERATE), person("B"))
        found = W.walk(people, ["ME"])
        self.assertEqual(found["A"], (3, None))
        self.assertEqual(found["B"], (2, W.Step("A", None)))

    def test_unproven_link_caps_at_moderate(self):
        people = tree(person("ME", ["A"]), person("A", ["B?"]), person("B", ["C"]),
                      person("C", tier=MODERATE))
        back = W.held(people, W.walk(people, ["ME"]), ["ME"])
        self.assertEqual(back, {"B": W.Step("A", "B")})  # C is moderate: not held

    def test_speculative_person_also_holds_moderate_people(self):
        people = tree(person("ME", ["A"]), person("A", ["B"], SPEC),
                      person("B", tier=MODERATE))
        self.assertEqual(W.build(people, ["ME"])["held"], 1)

    def test_best_line_wins(self):
        people = tree(person("ME", ["A", "X"]), person("A", ["B?"]),
                      person("X", ["Y"]), person("Y", ["B"]), person("B"))
        self.assertEqual(W.walk(people, ["ME"])["B"], (3, None))
        people["Y"].parents = ["B?"]  # control: now both lines are unproven
        self.assertEqual(W.walk(people, ["ME"])["B"][0], 2)

    def test_ungraded_and_living_do_not_cap(self):
        people = tree(person("ME", ["A"]), person("A", ["B"], None),
                      person("B", ["C"], SPEC, life="living"), person("C"))
        rep = W.build(people, ["ME"])
        self.assertEqual((rep["held"], rep["ungraded"]), (0, 1))

    def test_dangling_parent_and_loop_do_not_break_the_walk(self):
        people = tree(person("ME", ["A", "GONE"]), person("A", ["ME"]))
        self.assertEqual(set(W.walk(people, ["ME"])), {"ME", "A"})


class TestAdjudicated(unittest.TestCase):
    def cap(self, why, judged=("B",)):
        people = tree(person("ME", ["A"]), person("A", ["B?"], adjudicated=judged, why=why),
                      person("B"))
        return W.walk(people, ["ME"])["B"][0]

    def test_familysearch_gap_does_not_cap(self):
        self.assertEqual(self.cap("fs-gap"), 3)
        self.assertEqual(self.cap("'[fs-gap, no-second-parent]'"), 3)

    def test_every_other_reason_caps(self):
        for why in ("hedge", "contradicted", "privacy", "tree-only", "'[fs-gap, hedge]'", None):
            self.assertEqual(self.cap(why), 2, why)

    def test_a_judgement_about_another_link_does_not_clear_this_one(self):
        self.assertEqual(self.cap("fs-gap", judged=("Z",)), 2)


class TestFrees(unittest.TestCase):
    def test_frees_stops_at_the_next_weak_step(self):
        # ME -?- A -> B(moderate) -> C -> D : the link meets A, C and D first, but
        # settling it frees only A, because B still holds C and D.
        people = tree(person("ME", ["A?"]), person("A", ["B"]),
                      person("B", ["C"], MODERATE), person("C", ["D"]), person("D"))
        rows = W.build(people, ["ME"])["rows"]
        self.assertEqual(rows, [{"step": W.Step("ME", "A"), "holds": 3, "frees": 1}])

    def test_ranked_by_frees(self):
        people = tree(person("ME", ["A?", "X?"]), person("A"),
                      person("X", ["Y"]), person("Y"))
        self.assertEqual([r["frees"] for r in W.build(people, ["ME"])["rows"]], [2, 1])


class TestCommand(unittest.TestCase):
    ENTRIES = (
        "# Tree\n\n### Generation 1: Example\n\n"
        "**Jane Example** (b. 1950)\n"
        "- meta: {id: P-AAAAA1, life_status: living, generation: 1, fs: XXXX-XXX, "
        "parents: '[P-AAAAA2]'}\n\n"
        "### Generation 2: Example\n\n"
        "**John Example** (b. 1920)\n"
        "- meta: {id: P-AAAAA2, evidence_tier: strong_signal, life_status: deceased, "
        "generation: 2, parents: '[P-AAAAA3?]'}\n\n"
        "### Generation 3: Example\n\n"
        "**James Example** (b. 1890)\n"
        "- meta: {id: P-AAAAA3, evidence_tier: strong_signal, life_status: deceased, "
        "generation: 3}\n")

    def run_on(self, anchor):
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "Family_Tree.md"), "w") as fh:
                fh.write(self.ENTRIES)
            with open(os.path.join(d, ".autoresearch.json"), "w") as fh:
                json.dump({"person_model": "narrative", "anchor": anchor}, fh)
            out, err = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                # The variable outranks --vault, so a set one would read a real vault.
                with mock.patch.dict(os.environ, {"AUTORESEARCH_VAULT": d}):
                    code = W.main([])
            with open(os.path.join(d, "Family_Tree.md")) as fh:
                self.assertEqual(fh.read(), self.ENTRIES, "the report must not write")
        return code, out.getvalue(), err.getvalue()

    def test_reads_a_vault_by_id_and_by_fs(self):
        for who in ({"id": "P-AAAAA1"}, {"fs": "XXXX-XXX"}):
            code, out, _ = self.run_on({"kind": "individual", "people": [who]})
            self.assertEqual(code, 0)
            self.assertIn("1 of 2 strong direct ancestors", out)
            self.assertIn("parent link to James Example P-AAAAA3 is unproven", out)

    def test_no_anchor_is_an_error_not_a_zero(self):
        code, out, err = self.run_on({"kind": "individual", "people": []})
        self.assertEqual((code, out), (2, ""))
        self.assertIn("no anchor person", err)


if __name__ == "__main__":
    unittest.main()
