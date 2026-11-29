#!/usr/bin/env python3
"""Pins split_shard.py's handling of BULLET-FORM entry headers (added 29 NOV 2026).

WHAT IS BEING DEFENDED.
  Most person entries open with a bold name at line start. A minority open with a
  BULLET instead -- `- **Name** (vitals)` with the `- meta:` line immediately under
  it -- and `person_store` reads those as entries, because identity is anchored on
  the meta line and not on the bold name.

  Entry mode's own tokenizer recognised only the line-start form, so a bullet-form
  header was swallowed into the block of the entry PRECEDING it. The consequences,
  in order of how hard they are to notice:

    1. the entry is routed by its NEIGHBOUR's surname / generation, not its own;
    2. the id-conservation check passes anyway, because ids conserve either way;
    3. the only visible tell is that the printed MOVE/KEEP name lists total FEWER
       entries than the reported id count.

  Measured on a real 33-entry single-generation shard: 3 bullet-form entries, name
  lists totalling 30 against 33 ids, and the thematic boundary came out wrong in
  both directions -- two entries that should have moved stayed, and one that should
  have stayed moved.

  THE GUARD MATTERS AS MUCH AS THE FIX. A sanctioned BODY bullet (`- **Sources**`,
  `- **Prior work**`, `- **MINTED ...**`) is indistinguishable from a bullet-form
  header under a naive "bullet starting with bold" rule, and that naive rule
  truncates every entry at its own Sources bullet. So the detector requires the
  NEXT line to be the meta line, which is the same guard person_store uses.

Placeholder names only.
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("AUTORESEARCH_VAULT", "/nonexistent-vault-for-import")
import split_shard as S  # noqa: E402


def lines(text):
    return text.splitlines(keepends=True)


# Two line-start entries with a bullet-form entry BETWEEN them. Under the old
# tokenizer the middle entry was part of the FIRST one's block.
SHARD = """---
type: reference
---

# Family Tree: Placeholder Region

## Collateral stub entries (migrated from Person_Index)

**Alpha Northerly** (b. 1800; d. 1850)
- meta: {id: P-AAAAAA, generation: 7}
- **Sources** (rule 8 limb (a)):
  - her 1800 baptism - host:1:1:AAAA-AAA
- a body bullet that merely starts with bold text

- **Bravo Southerly [of Placeholderton]** (b. 1801; d. 1851)
- meta: {id: P-BBBBBB, generation: 8}
- **Prior work** (1 prior session) -- READ BEFORE RESEARCHING THIS PERSON: [[logs/placeholder]]
- a fact about him

**Charlie Northerly** (b. 1802; d. 1852)
- meta: {id: P-CCCCCC, generation: 7}
- a fact about her
"""


class BulletFormHeaderIsAnEntry(unittest.TestCase):
    def test_blockify_sees_three_entries(self):
        blocks = S._blockify(lines(SHARD))
        entries = [t for k, t, _ in blocks if k == "entry"]
        self.assertEqual(len(entries), 3, "the bullet-form header must open its own entry")
        self.assertTrue(entries[1].lstrip().startswith("- **Bravo"))

    def test_sanctioned_body_bullets_are_not_headers(self):
        """The Sources / Prior work bullets must stay INSIDE their entries."""
        blocks = S._blockify(lines(SHARD))
        entries = [t for k, t, _ in blocks if k == "entry"]
        self.assertIn("- **Sources**", entries[0])
        self.assertIn("- **Prior work**", entries[1])

    def test_a_bold_bullet_without_a_meta_line_under_it_is_not_a_header(self):
        ls = lines("- **Sources** (rule 8):\n  - a record - host:1:1:AAAA-AAA\n")
        self.assertFalse(S._is_entry_header(ls, 0))

    def test_a_bold_bullet_at_the_last_line_is_not_a_header(self):
        """No next line to check: must not read as a header rather than crash."""
        ls = lines("- **Sources** (rule 8):")
        self.assertFalse(S._is_entry_header(ls, 0))

    def test_hdr_name_strips_the_bullet(self):
        self.assertEqual(
            S._hdr_name("- **Bravo Southerly [of Placeholderton]** (b. 1801)\n"),
            "Bravo Southerly [of Placeholderton]")

    def test_surname_mode_routes_the_bullet_entry_by_its_OWN_name(self):
        new_src, dest, moved, kept, dropped = S.cluster_split(
            SHARD, S.surname_matcher(["Southerly"]), "src.md", "dst.md", "TS")
        self.assertEqual(dropped, [], "no prose line may be left unplaced")
        self.assertEqual(len(moved), 1)
        self.assertEqual(len(kept), 2)
        self.assertIn("P-BBBBBB", dest)
        self.assertNotIn("P-BBBBBB", new_src)
        self.assertIn("P-AAAAAA", new_src)
        self.assertIn("P-CCCCCC", new_src)

    def test_meta_gen_mode_routes_the_bullet_entry_by_its_OWN_generation(self):
        """Its neighbour above is generation 7; it is generation 8 and must move alone."""
        new_src, dest, moved, kept, dropped = S.cluster_split(
            SHARD, S.meta_gen_matcher(8, 8), "src.md", "dst.md", "TS")
        self.assertEqual(dropped, [])
        self.assertEqual([m for m in moved], ["Bravo Southerly [of Placeholderton]"])
        self.assertIn("P-BBBBBB", dest)
        self.assertNotIn("P-AAAAAA", dest)
        self.assertNotIn("P-CCCCCC", dest)

    def test_ids_conserve_and_the_name_lists_account_for_every_id(self):
        """The old bug conserved ids while the name lists came up short: pin both."""
        for matcher in (S.surname_matcher(["Southerly"]), S.meta_gen_matcher(8, 8)):
            new_src, dest, moved, kept, dropped = S.cluster_split(
                SHARD, matcher, "src.md", "dst.md", "TS")
            self.assertEqual(sorted(S.meta_ids(new_src) + S.meta_ids(dest)),
                             ["P-AAAAAA", "P-BBBBBB", "P-CCCCCC"])
            self.assertEqual(len(moved) + len(kept), 3,
                             "every id must appear in a printed MOVE/KEEP list")


if __name__ == "__main__":
    unittest.main(verbosity=2)
