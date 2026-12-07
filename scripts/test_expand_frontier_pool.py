#!/usr/bin/env python3
"""
test_expand_frontier_pool.py — pins `session_plan.lane_pool` (07 DEC 2026).

A lane floor is `rate% of a pool`. EXPAND's pool was every person record, so its
floor grew with the vault, and EXPAND's own work is what grows the vault: every
parent it mints is a new record. Measured on one vault, a fixed 0.3% rose from 5
to 7 people while a worked EXPAND iteration's median yield stayed at 2, until 1
iteration in 57 could meet it.

`session_plan.lane_pool: {"EXPAND": "frontier"}` floors EXPAND against its own
candidate rows instead (the deduped lane EXPAND draws from). The pinned facts:

  * absent the key, every lane keeps its old pool (records; ROTATE its slice),
  * "frontier" sizes EXPAND from the frontier builder and nothing else,
  * a value that is not a known pool kind, or "frontier" on a lane with no
    frontier builder, is REFUSED, never read as "records",
  * a broken frontier builder raises instead of falling back to the record
    count (which would silently triple the floor).
"""
import os
import sys
import types
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import session_plan as sp          # noqa: E402

RECORDS = 2224
FRONTIER = 748


class FakePools:
    """Stand in for the record pool and EXPAND's frontier builder."""

    def __init__(self, records=RECORDS, frontier=FRONTIER, break_frontier=False):
        self.records, self.frontier, self.break_frontier = records, frontier, break_frontier

    def __enter__(self):
        gpi = types.ModuleType("gen_person_index")
        gpi.parse_narrative = lambda *a, **k: [object()] * self.records
        self._saved_gpi = sys.modules.get("gen_person_index")
        sys.modules["gen_person_index"] = gpi
        self._saved = (sp.lane_expand, sp.dedupe_by_person)
        if self.break_frontier:
            def boom(*a, **k):
                raise RuntimeError("frontier builder unavailable")
            sp.lane_expand = boom
        else:
            sp.lane_expand = lambda vault: [{"id": i} for i in range(self.frontier)]
        sp.dedupe_by_person = lambda rows: rows
        return self

    def __exit__(self, *exc):
        sp.lane_expand, sp.dedupe_by_person = self._saved
        if self._saved_gpi is None:
            sys.modules.pop("gen_person_index", None)
        else:
            sys.modules["gen_person_index"] = self._saved_gpi
        return False


FRONTIER_CFG = {"lane_pool": {"EXPAND": "frontier"}}


class TestDefaultUnchanged(unittest.TestCase):
    def test_no_key_means_records(self):
        with FakePools():
            self.assertEqual(sp.lane_pool_size("unused", "EXPAND"), RECORDS)
            self.assertEqual(sp.lane_pool_size("unused", "EXPAND", {}), RECORDS)
            self.assertEqual(sp.lane_pool_size("unused", "IMPROVE", FRONTIER_CFG), RECORDS)

    def test_kind_defaults(self):
        self.assertEqual(sp.lane_pool_kind({}, "EXPAND"), "records")
        self.assertEqual(sp.lane_pool_kind(None, "IMPROVE"), "records")
        self.assertEqual(sp.lane_pool_kind(FRONTIER_CFG, None), "records")


class TestFrontierPool(unittest.TestCase):
    def test_expand_uses_its_frontier(self):
        with FakePools():
            self.assertEqual(sp.lane_pool_size("unused", "EXPAND", FRONTIER_CFG), FRONTIER)

    def test_floor_follows_the_frontier_not_the_vault(self):
        # The point of the change: growing the record count leaves the floor alone.
        for records in (2224, 2500, 4000):
            with FakePools(records=records):
                self.assertEqual(
                    sp.lane_pool_size("unused", "EXPAND", FRONTIER_CFG), FRONTIER)
        # ...and the old pool would have moved with it (negative control).
        with FakePools(records=4000):
            self.assertEqual(sp.lane_pool_size("unused", "EXPAND", {}), 4000)

    def test_broken_builder_raises_rather_than_falling_back(self):
        with FakePools(break_frontier=True):
            with self.assertRaises(RuntimeError):
                sp.lane_pool_size("unused", "EXPAND", FRONTIER_CFG)


class TestRefusals(unittest.TestCase):
    def test_unknown_kind_is_refused(self):
        with self.assertRaises(SystemExit):
            sp.lane_pool_kind({"lane_pool": {"EXPAND": "frontiers"}}, "EXPAND")

    def test_frontier_on_a_lane_without_one_is_refused(self):
        with self.assertRaises(SystemExit):
            sp.lane_pool_kind({"lane_pool": {"IMPROVE": "frontier"}}, "IMPROVE")

    def test_non_mapping_is_refused(self):
        with self.assertRaises(SystemExit):
            sp.lane_pool_kind({"lane_pool": "frontier"}, "EXPAND")


if __name__ == "__main__":
    unittest.main()
