#!/usr/bin/env python3
"""Pins the explicit `**Gate:**` override for the `op-gated` triage tag.

The tag is keyword-derived, so a question that only MENTIONS a closed route
("the parish registers are not digitised") reads as operator-gated and is never
drawn. An explicit ruling line must override the guess in both directions, and
the last ruling in a block must win.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gen_question_index as G


def tags_for(body):
    return G.apply_gate([n for n, rx in G.TAGS if rx.search(body)], body)


def test_keyword_guess_stands_without_a_ruling():
    assert "op-gated" in tags_for("The registers are not digitised; in person only.")


def test_free_ruling_clears_a_keyword_hit():
    body = "Mentions an in-person archive in passing.\n**Gate:** free (the civil acts are online)"
    assert "op-gated" not in tags_for(body)


def test_operator_ruling_sets_the_tag_without_keywords():
    body = "A plain question.\n**Gate:** operator (needs a purchase decision)"
    assert "op-gated" in tags_for(body)


def test_last_ruling_wins():
    body = "**Gate:** operator (first)\nlater text\n**Gate:** free (superseded)"
    assert "op-gated" not in tags_for(body)


def test_ruling_must_start_a_line():
    body = "In person only. Prose saying **Gate:** free mid-sentence is not a ruling."
    assert "op-gated" in tags_for(body)


def test_other_tags_untouched():
    body = "Read it on archive.org; in person otherwise.\n**Gate:** free"
    t = tags_for(body)
    assert "free" in t and "op-gated" not in t


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
    print("ok")
