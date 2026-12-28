#!/usr/bin/env python3
"""Pin session_plan's lane-bandit draw logic (pure function, no vault needed).

The rules under test, in precedence order:
  1. bootstrap floor — no exploitation while any live lane is undersampled
  2. staleness floor — a lane undrawn for stale_after draws is due
  3. exploit — highest Laplace-smoothed win rate
Plus: empty lanes never drawn; record() arithmetic.
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import session_plan as sp  # noqa: E402

ALL_FULL = {"EXPAND": 10, "IMPROVE": 10, "ROTATE": 10}


def hist(*lanes_per_sitting):
    """History from an explicit list of sittings: hist(("EXPAND","IMPROVE"), ("ROTATE",))
    is two sittings, the first of which worked two lanes."""
    out = []
    for i, lanes in enumerate(lanes_per_sitting, start=1):
        for ln in lanes:
            out.append({"date": "2026-07-31", "lane": ln, "outcome": "hit", "session": i})
    return out


# Two sittings for every lane: enough to clear the bootstrap floor, so a test that
# is about STALENESS or EXPLOIT is not silently answered by the floor above it.
WARMUP = (("EXPAND",), ("IMPROVE",), ("ROTATE",)) * 2


def arms(sittings=WARMUP, **kw):
    """State with the given arms over an explicit list of SITTINGS.

    Each arm is (iterations, wins) -- the reward unit. The floors read the history
    instead, because they count SITTINGS; keeping the two apart is what the 31 JUL
    fix is about, and it is why this helper has to build both consistently."""
    return {"arms": {ln: {"iterations": n, "wins": w} for ln, (n, w) in kw.items()},
            "history": hist(*sittings), "pending": None}


class DrawTests(unittest.TestCase):
    def test_empty_state_bootstraps_first_lane(self):
        lane, reason = sp.draw_lane({"arms": {}, "history": []}, ALL_FULL)
        self.assertEqual(lane, "EXPAND")
        self.assertIn("bootstrap", reason)

    def test_bootstrap_prefers_least_sampled(self):
        # IMPROVE has been worked in no sitting at all. (Was ROTATE until 08 AUG
        # 2026; ROTATE left the bandit under deferred 51 option 3, so the floor is
        # now exercised with a lane the bandit can actually pick.)
        st = arms((("EXPAND",), ("EXPAND",)),
                  EXPAND=(2, 2), IMPROVE=(0, 0), ROTATE=(9, 9))
        lane, reason = sp.draw_lane(st, ALL_FULL)
        self.assertEqual(lane, "IMPROVE")
        self.assertIn("bootstrap", reason)

    def test_no_exploitation_on_tiny_n_even_with_perfect_record(self):
        # EXPAND is 1-for-1 (rate 1.0) but IMPROVE is unsampled: floor wins.
        st = arms((("EXPAND",),),
                  EXPAND=(1, 1), IMPROVE=(0, 0), ROTATE=(9, 9))
        lane, _ = sp.draw_lane(st, ALL_FULL)
        self.assertEqual(lane, "IMPROVE")

    def test_rotate_is_never_drawn_by_the_bandit(self):
        """deferred 51 option 3, 08 AUG 2026 -- the ruling, pinned.

        ROTATE is the EXPLOITATION arm and it won every draw (5/5 in session #154,
        with BOTH exploration lanes having to be forced by the operator). It left the
        bandit because it ALREADY has a cadence: the profile-review clock runs every
        session regardless of lane, so removing it from the draw removes no coverage.

        ⚠ It is still a LANE -- recordable and counted. Only unchooseable."""
        # A perfect ROTATE record against two poor ones must STILL not pick it.
        st = arms(WARMUP + (("EXPAND",), ("IMPROVE",), ("ROTATE",)) * 3,
                  EXPAND=(9, 1), IMPROVE=(9, 1), ROTATE=(9, 9))
        lane, reason = sp.draw_lane(st, ALL_FULL)
        self.assertNotEqual(lane, "ROTATE", f"bandit picked the exploit arm: {reason}")
        self.assertIn(lane, ("EXPAND", "IMPROVE"))
        # ...and it is absent even when it is the ONLY lane with rows.
        lane, _ = sp.draw_lane(st, {"EXPAND": 0, "IMPROVE": 0, "ROTATE": 50})
        self.assertIsNone(lane, "ROTATE alone must read as 'no lane to draw'")
        # POSITIVE CONTROL: it remains a real, recordable lane.
        self.assertIn("ROTATE", sp.LANES)
        self.assertNotIn("ROTATE", sp.BANDIT_LANES)

    def test_empty_lane_never_drawn(self):
        st = {"arms": {}, "history": []}
        sizes = {"EXPAND": 0, "IMPROVE": 5, "ROTATE": 0}
        lane, _ = sp.draw_lane(st, sizes)
        self.assertEqual(lane, "IMPROVE")

    def test_all_lanes_empty(self):
        lane, reason = sp.draw_lane({"arms": {}, "history": []},
                                    {ln: 0 for ln in sp.LANES})
        self.assertIsNone(lane)
        self.assertIn("empty", reason)

    def test_staleness_floor_beats_exploit(self):
        # Both sampled past the floor; IMPROVE absent from the last SIX sittings, so
        # the staleness floor must beat EXPAND's better rate.
        st = arms(WARMUP + (("EXPAND",), ("ROTATE",)) * 3,
                  EXPAND=(6, 5), IMPROVE=(2, 0), ROTATE=(6, 1))
        lane, reason = sp.draw_lane(st, ALL_FULL)
        self.assertEqual(lane, "IMPROVE")
        self.assertIn("staleness", reason)

    def test_exploit_picks_best_smoothed_rate(self):
        st = arms(WARMUP + (("EXPAND",), ("IMPROVE",),
                            ("ROTATE",), ("EXPAND",), ("IMPROVE",)),
                  EXPAND=(6, 5), IMPROVE=(6, 1), ROTATE=(6, 2))
        lane, reason = sp.draw_lane(st, ALL_FULL)
        self.assertEqual(lane, "EXPAND")  # (5+1)/(6+2) = 0.75, the max
        self.assertIn("exploit", reason)

    def test_exploit_tie_breaks_by_lane_order(self):
        st = arms(WARMUP + (("ROTATE",), ("IMPROVE",),
                            ("EXPAND",), ("ROTATE",)),
                  EXPAND=(6, 3), IMPROVE=(6, 3), ROTATE=(6, 3))
        lane, _ = sp.draw_lane(st, ALL_FULL)
        self.assertEqual(lane, "EXPAND")


class SittingTests(unittest.TestCase):
    """** THE FLOORS COUNT SITTINGS, NOT OBSERVATIONS (31 JUL 2026). **

    They were written when one sitting produced one observation. `Iterations: N`
    (30 JUL) broke that silently: a ten-draw afternoon satisfied the bootstrap floor
    and closed the staleness window by itself, so the bandit behaved as though ten
    sessions had passed."""

    def test_many_iterations_in_one_sitting_do_not_satisfy_the_bootstrap_floor(self):
        # EXPAND worked ten times, all in sitting #1. That is ONE sample.
        st = {"arms": {"EXPAND": {"iterations": 10, "wins": 10}},
              "history": hist(("EXPAND",) * 10), "pending": None}
        lane, reason = sp.draw_lane(st, ALL_FULL)
        self.assertIn("bootstrap", reason)
        self.assertNotEqual(lane, "EXPAND")

    def test_staleness_window_is_sittings_not_observations(self):
        # One huge sitting cannot age a lane out of the window on its own.
        base = dict(EXPAND=(2, 2), IMPROVE=(2, 2), ROTATE=(2, 2))
        # A twenty-iteration EXPAND sitting is ONE sitting, so IMPROVE is still inside
        # a two-sitting window. Under the old observation-counting it was long gone.
        st = arms(WARMUP + (("IMPROVE",), ("EXPAND",) * 20), **base)
        lane, _ = sp.draw_lane(st, ALL_FULL, stale_after=2)
        self.assertNotEqual(lane, "IMPROVE")
        # Three more sittings and it has genuinely aged out. (stale_after=3 so that
        # IMPROVE is the ONLY stale lane; with a 2-window EXPAND is stale too and wins
        # on lane order, which would prove nothing about the unit under test.)
        st = arms(WARMUP + (("IMPROVE",), ("EXPAND",), ("ROTATE",), ("EXPAND",)), **base)
        lane, reason = sp.draw_lane(st, ALL_FULL, stale_after=3)
        self.assertEqual(lane, "IMPROVE")
        self.assertIn("staleness", reason)

    def test_legacy_rows_without_a_session_fall_back_to_the_date(self):
        st = {"arms": {}, "history": [{"date": "2026-07-30", "lane": "EXPAND"},
                                      {"date": "2026-07-30", "lane": "EXPAND"}],
              "pending": None}
        self.assertEqual(len(sp.sittings_in_order(st["history"])), 1)

    def test_arm_of_accepts_the_legacy_sessions_key(self):
        st = {"arms": {"EXPAND": {"sessions": 4, "wins": 3}}}
        self.assertEqual(sp.arm_of(st, "EXPAND"), {"wins": 3, "iterations": 4})


class ResetEpochTests(unittest.TestCase):
    """** A RESET RESETS BOTH HALVES. ** Zeroing `arms` while the floors still read the
    whole of `history` sends the draw straight to exploit at the 0.50 prior, where the
    tie-break hands out one lane repeatedly -- observed on the reference vault the
    moment its arms were reset."""

    def test_pre_reset_observations_do_not_satisfy_the_bootstrap_floor(self):
        st = {"arms": {}, "pending": None,
              "arms_reset": {"date": "2026-07-31"},
              "history": [{"date": "2026-07-29", "lane": ln, "outcome": "hit"}
                          for ln in ("EXPAND", "IMPROVE", "ROTATE")] * 3}
        lane, reason = sp.draw_lane(st, ALL_FULL)
        self.assertIn("bootstrap", reason)

    def test_post_reset_observations_do_count(self):
        st = {"arms": {}, "pending": None, "arms_reset": {"date": "2026-07-31"},
              "history": [{"date": "2026-08-0%d" % d, "lane": ln, "outcome": "hit",
                           "session": 100 + d}
                          for d in (1, 2) for ln in sp.LANES]}
        lane, reason = sp.draw_lane(st, ALL_FULL)
        self.assertNotIn("bootstrap", reason)

    def test_no_epoch_means_all_history_counts(self):
        st = {"arms": {}, "pending": None,
              "history": [{"date": "2026-07-29", "lane": ln, "outcome": "hit",
                           "session": s} for s in (1, 2) for ln in sp.LANES]}
        _, reason = sp.draw_lane(st, ALL_FULL)
        self.assertNotIn("bootstrap", reason)


class NoSignalGuard(unittest.TestCase):
    """A dry spell must be REPORTED as a prior, not dressed up as an exploit (#173).

    ** THE MIRROR OF THE 31 JUL RESET. ** That reset happened because sixteen straight
    HITS meant "an arm that never loses carries no signal". The opposite ran unnoticed
    for two weeks: measured 17 AUG 2026, **49 consecutive misses**, last hit on either
    bandit lane 12-14 days earlier, both rates collapsed onto the +1 prior (EXPAND 3/56
    = 0.069 vs IMPROVE 1/53 = 0.036). The banner still printed `exploit: win rate 0.07`,
    which reads as a learned result and is not one -- the whole gap was TWO stale wins.

    ** AND SINCE 17 AUG 2026 (operator-directed) IT ALSO ALTERNATES. ** Reporting alone
    left the prior's stable tie-break in charge: simulated 18 sittings forward, all
    misses, no override, **IMPROVE drew 2 of 18 (11%)** and both came from the staleness
    floor rather than the draw. With no information about either arm an even split is the
    honest one, so under NO SIGNAL the draw goes to the least-recently-drawn lane.

    ⚠ **DELIBERATE CONTRACT CHANGE.** An earlier version of this class pinned the exact
    opposite -- `test_the_guard_does_NOT_change_the_pick` -- because the reporting half
    shipped first and was explicitly scoped not to steer. That pin was REPLACED, not
    deleted quietly: the operator asked for the tie-break after seeing the 11% measurement.

    ⚠ **LEAST-RECENTLY-DRAWN, NOT RANDOM.** A coin flip only averages even (measured
    33%-61% across 8 seeds) and would break the "pure function of (state, lane_sizes)"
    contract these 50 tests rest on.
    """

    def _dry(self, n, lanes=("EXPAND", "IMPROVE")):
        # n miss observations per lane, all inside the epoch, enough sittings that the
        # bootstrap and staleness floors are both satisfied and we reach the exploit.
        return [{"date": "2026-08-1%d" % (i % 10), "lane": ln, "outcome": "miss",
                 "session": 200 + i}
                for i in range(n) for ln in lanes]

    def test_a_long_dry_spell_is_reported_as_a_prior_not_an_exploit(self):
        st = {"arms": {"EXPAND": {"wins": 3, "iterations": 56},
                       "IMPROVE": {"wins": 1, "iterations": 53}},
              "pending": None, "history": self._dry(8)}
        lane, reason = sp.draw_lane(st, ALL_FULL)
        self.assertIn("NO SIGNAL", reason)
        self.assertNotIn("exploit:", reason)

    def test_the_guard_alternates_to_the_least_recently_drawn_lane(self):
        # REPLACES an earlier pin that asserted the pick was unchanged (see class
        # docstring). EXPAND is drawn most recently, so the next draw must be IMPROVE
        # even though EXPAND holds the higher smoothed rate.
        hist = self._dry(8)
        hist.append({"date": "2026-08-19", "lane": "EXPAND", "outcome": "miss",
                     "session": 998})
        st = {"arms": {"EXPAND": {"wins": 3, "iterations": 57},
                       "IMPROVE": {"wins": 1, "iterations": 53}},
              "pending": None, "history": hist}
        lane, reason = sp.draw_lane(st, ALL_FULL)
        self.assertEqual(lane, "IMPROVE",
                         "under NO SIGNAL the draw must alternate, not repeat the prior")
        self.assertIn("ALTERNATING", reason)

    def test_alternating_gives_an_even_split_not_an_average(self):
        # The reason it is not a coin flip: this must be EXACTLY even, every run.
        import collections
        st = {"arms": {"EXPAND": {"wins": 3, "iterations": 56},
                       "IMPROVE": {"wins": 1, "iterations": 53}},
              "pending": None, "history": self._dry(8)}
        seq, sess = [], 500
        for _ in range(12):
            sess += 1
            lane, _ = sp.draw_lane(st, ALL_FULL)
            seq.append(lane)
            st = sp.record(st, lane, "miss", session=sess, today="2026-08-20")
        c = collections.Counter(seq)
        self.assertEqual(c["EXPAND"], c["IMPROVE"],
                         f"alternation drifted: {dict(c)} — a coin flip would, this must not")

    def test_a_lane_never_drawn_in_the_window_is_reached_by_a_FLOOR_not_the_guard(self):
        # A lane absent from the window has waited longest by definition — but it never
        # reaches the alternation branch, because a floor claims it first. Which floor
        # depends on the lane's sitting count (0 sittings -> bootstrap, not staleness);
        # what this pins is that the guard does NOT get to answer, and the starved lane
        # is drawn either way.
        st = {"arms": {"EXPAND": {"wins": 3, "iterations": 56},
                       "IMPROVE": {"wins": 1, "iterations": 53}},
              "pending": None, "history": self._dry(12, lanes=("EXPAND",))}
        lane, reason = sp.draw_lane(st, ALL_FULL)
        self.assertEqual(lane, "IMPROVE")
        self.assertTrue("bootstrap" in reason or "staleness" in reason,
                        f"a floor must outrank the no-signal guard: {reason}")
        self.assertNotIn("NO SIGNAL", reason)

    def test_a_single_hit_ends_the_warning(self):
        # NEGATIVE CONTROL. The reward moved, so the rate means something again.
        hist = self._dry(8)
        hist.append({"date": "2026-08-19", "lane": "IMPROVE", "outcome": "hit",
                     "session": 999})
        st = {"arms": {"EXPAND": {"wins": 3, "iterations": 56},
                       "IMPROVE": {"wins": 2, "iterations": 54}},
              "pending": None, "history": hist}
        _, reason = sp.draw_lane(st, ALL_FULL)
        self.assertNotIn("NO SIGNAL", reason)
        self.assertIn("exploit:", reason)

    def test_a_SHORT_dry_spell_is_not_accused(self):
        # NEGATIVE CONTROL, and the reason NO_SIGNAL_AFTER exists: a freshly reset epoch
        # legitimately has few observations and no hits yet. Crying "no signal" there
        # would make the warning routine, which is how a warning stops being read.
        st = {"arms": {"EXPAND": {"wins": 3, "iterations": 56},
                       "IMPROVE": {"wins": 1, "iterations": 53}},
              "pending": None, "history": self._dry(2)}
        _, reason = sp.draw_lane(st, ALL_FULL)
        self.assertNotIn("NO SIGNAL", reason)

    def test_the_floors_still_take_precedence(self):
        # The guard sits in the exploit branch and must not shadow either floor: a lane
        # that is stale or under-sampled is still DUE regardless of the dry spell.
        st = {"arms": {}, "pending": None, "history": self._dry(8, lanes=("EXPAND",))}
        _, reason = sp.draw_lane(st, ALL_FULL)
        self.assertTrue("bootstrap" in reason or "staleness" in reason,
                        f"a floor should have fired before the guard: {reason}")


class PendingGuardTests(unittest.TestCase):
    """** A RECORD CLEARS ONLY THE DRAW IT CONSUMED (31 JUL 2026). **

    `record()` used to clear `pending` unconditionally, so a plan run for the NEXT
    session and then recorded over lost the draw it had just registered -- the Handoff
    announced an EXPAND draw the state file did not hold."""

    def test_record_clears_the_draw_it_consumed(self):
        st = {"arms": {}, "history": [], "pending": {"date": "2026-07-30", "lane": "EXPAND"}}
        st = sp.record(st, "EXPAND", "hit", today="2026-07-31")
        self.assertIsNone(st["pending"])

    def test_record_does_not_clear_a_draw_for_a_different_lane(self):
        st = {"arms": {}, "history": [], "pending": {"date": "2026-07-31", "lane": "ROTATE"}}
        st = sp.record(st, "EXPAND", "hit", today="2026-07-31")
        self.assertEqual(st["pending"], {"date": "2026-07-31", "lane": "ROTATE"})

    def test_record_does_not_clear_a_draw_registered_after_the_work(self):
        st = {"arms": {}, "history": [], "pending": {"date": "2026-08-01", "lane": "EXPAND"}}
        st = sp.record(st, "EXPAND", "hit", today="2026-07-31")
        self.assertEqual(st["pending"]["date"], "2026-08-01")

    def test_record_stamps_the_sitting(self):
        st = sp.record({"arms": {}, "history": [], "pending": None},
                       "IMPROVE", "miss", session=124, today="2026-07-31")
        self.assertEqual(st["history"][-1]["session"], 124)


class RegisterDrawTests(unittest.TestCase):
    """** A PLAN RUN DOES NOT REPLACE A PENDING DRAW (14 SEP 2026). **

    Prompt 1006 said a re-run of the plan does not mint a fresh draw; the code overwrote
    `pending` on every run, and `--limit` (display-only by its own help) widened the
    persisted offer, so `record()` cooled rows the sitting was never offered."""

    def test_a_pending_draw_is_kept(self):
        pend = {"date": "2026-09-14", "lane": "IMPROVE", "offered": ["P-AAA111"]}
        st = {"pending": dict(pend)}
        self.assertFalse(sp.register_draw(st, "EXPAND", ["P-BBB222"], "2026-09-15"))
        self.assertEqual(st["pending"], pend)

    def test_redraw_replaces_it(self):
        st = {"pending": {"date": "2026-09-14", "lane": "IMPROVE", "offered": ["P-AAA111"]}}
        self.assertTrue(sp.register_draw(st, "EXPAND", ["P-BBB222"], "2026-09-15",
                                         redraw=True))
        self.assertEqual(st["pending"], {"date": "2026-09-15", "lane": "EXPAND",
                                         "offered": ["P-BBB222"]})

    def test_no_pending_registers(self):
        """NEGATIVE CONTROL: the guard must not stop the ordinary first draw."""
        st = {"pending": None}
        self.assertTrue(sp.register_draw(st, "IMPROVE", ["P-AAA111"], "2026-09-14"))
        self.assertEqual(st["pending"]["offered"], ["P-AAA111"])

    def test_offer_is_sized_by_target_not_by_the_display_limit(self):
        rows = [{"id": f"P-{i:06d}"} for i in range(40)]
        self.assertEqual(len(sp.offered_keys(rows, 25, 5)), 25)
        self.assertEqual(len(sp.offered_keys(rows, 3, 5)), 5,
                         "never below the configured rows-shown")
        self.assertEqual(len(sp.offered_keys(rows, None, 5)), 5)

    def test_offer_carries_every_folded_key_once(self):
        rows = [{"id": "P-AAA111", "_cool_keys": ["P-AAA111", "corrob:P-AAA111"]},
                {"id": "P-BBB222"}]
        self.assertEqual(sp.offered_keys(rows, 2, 1),
                         ["P-AAA111", "corrob:P-AAA111", "P-BBB222"])


class RecordTests(unittest.TestCase):
    def test_record_hit_and_miss(self):
        st = {"arms": {}, "history": [], "pending": {"date": "2026-07-29", "lane": "EXPAND"}}
        st = sp.record(st, "EXPAND", "hit", "note")
        st = sp.record(st, "EXPAND", "miss")
        self.assertEqual(st["arms"]["EXPAND"], {"iterations": 2, "wins": 1})
        self.assertEqual(len(st["history"]), 2)
        self.assertIsNone(st["pending"])
        self.assertEqual(st["history"][0].get("note"), "note")

    def test_lane_target_percent_precedence(self):
        """** THE LANE TARGET IS A PERCENT OF THE VAULT, NOT A ROW COUNT ** (operator,
        30 JUL 2026: "lane targets should use the sample size metric"). Same form as
        profile_review's sample rate, so one number describes a session's workload
        whatever lane is drawn, and it scales with the vault instead of ageing.

        Precedence pinned here because it spans TWO config blocks: it falls back to
        `profile_review.sample_percent` so a vault that sets one rate gets both loops,
        and that cross-block fallback is the part a later refactor would silently drop.
        """
        import tempfile, json as _j, os as _o, shutil
        tmp = tempfile.mkdtemp(prefix="sp_lt_")
        try:
            with open(_o.path.join(tmp, ".maintenance.json"), "w") as f:
                _j.dump({"profile_review": {"sample_percent": 2.0}}, f)
            _r, pct, src = sp.resolve_lane_target(tmp, {})
            self.assertEqual((pct, src), (2.0, "sample_percent"),
                             "falls back to the profile-review rate")
            _r, pct, src = sp.resolve_lane_target(tmp, {"lane_target_percent": 4.0})
            self.assertEqual((pct, src), (4.0, "config"),
                             "its own config key wins over the fallback")
            _r, pct, src = sp.resolve_lane_target(tmp, {"lane_target_percent": 4.0}, 7.5)
            self.assertEqual((pct, src), (7.5, "session-override"),
                             "a per-session override wins over both")
            with self.assertRaises(SystemExit):
                sp.resolve_lane_target(tmp, {}, 0)

            # ** PER-LANE FLOORS (operator, 17 SEP 2026). ** The key accepts a mapping
            # as well as a number. Pinned because the scalar form is what every vault
            # had for six weeks and a refactor that only understood the mapping would
            # silently re-floor them all; and because the per-lane branch has to fall
            # back to "default" rather than to the vault-wide rate, which is the part
            # that decides whether an unlisted lane keeps its old floor.
            cfg = {"lane_target_percent": {"EXPAND": 0.5, "IMPROVE": 1.0, "default": 1.25}}
            _r, pct, src = sp.resolve_lane_target(tmp, cfg, None, "EXPAND")
            self.assertEqual((pct, src), (0.5, "config:EXPAND"), "the lane's own rate")
            _r, pct, src = sp.resolve_lane_target(tmp, cfg, None, "IMPROVE")
            self.assertEqual((pct, src), (1.0, "config:IMPROVE"))
            _r, pct, src = sp.resolve_lane_target(tmp, cfg, None, "ROTATE")
            self.assertEqual((pct, src), (1.25, "config:default"),
                             "a lane the mapping omits takes the mapping's default")
            _r, pct, src = sp.resolve_lane_target(tmp, cfg, None, None)
            self.assertEqual((pct, src), (1.25, "config:default"),
                             "no lane asked for: the default, never a lane's own rate")
            _r, pct, src = sp.resolve_lane_target(tmp, cfg, 9.0, "EXPAND")
            self.assertEqual((pct, src), (9.0, "session-override"),
                             "--lane-pct still wins over a per-lane mapping")
            # a mapping with no usable key leaves the vault-wide fallback standing
            _r, pct, src = sp.resolve_lane_target(tmp, {"lane_target_percent": {}}, None, "EXPAND")
            self.assertEqual((pct, src), (2.0, "sample_percent"))
            # the scalar form is unchanged for every lane
            for _ln in ("EXPAND", "IMPROVE", "ROTATE", None):
                _r, pct, src = sp.resolve_lane_target(tmp, {"lane_target_percent": 4.0}, None, _ln)
                self.assertEqual((pct, src), (4.0, "config"),
                                 "a scalar floors every lane, as before 17 SEP 2026")
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_expand_carries_both_tiers(self):
        """** EXPAND draws 0-parent AND 1-parent rows ** (deferred 50, wired 07 AUG 2026;
        the operator's lane definition is "leaf nodes ... especially those for which we
        only have 0 OR 1 parents"). Until this landed a one-parent row was drawable by
        NOTHING -- not even by EXPAND, whose whole job is missing parents.

        The two data sources are STUBBED rather than written to a temp vault, on purpose:
        `extension_frontier.rows_with_bodies` reads `parse_narrative()` off a module-global
        vault resolved at import, so a temp-dir fixture here silently reads the REAL vault
        and every assertion passes or fails for the wrong reason. (That is not a defect
        introduced by this change -- it is why the fixture is stubbed.) The vault-reading
        half is pinned in `test_build_edges.py`, against the shared `half_wired_rows()`.

        What this pins is the COMPOSITION, which is the part written here: tier labels,
        SILENT ranking first, the declared rows excluded, and above all NO OVERLAP -- a
        duplicate id would let one person be drawn twice and counted twice against the
        lane floor.
        """
        import extension_frontier as ef
        import build_edges as be
        real_rows, real_hw = ef.rows_with_bodies, be.half_wired_rows
        try:
            ef.rows_with_bodies = lambda v: [
                {"id": "P-ZER001", "name": "Zero Parent", "gen": 6, "file": "F.md",
                 "declared": False, "tier": "strong_signal", "spouse": False},
                {"id": "P-ZER002", "name": "Zero Declared", "gen": 7, "file": "F.md",
                 "declared": True, "tier": "strong_signal", "spouse": False},
            ]
            be.half_wired_rows = lambda v: [
                {"id": "P-ONE001", "name": "One Parent", "gen": 6, "file": "F.md",
                 "declared": False, "deep": False},
                {"id": "P-ONE002", "name": "One Declared", "gen": 6, "file": "F.md",
                 "declared": True, "deep": False},
                {"id": "P-ONE003", "name": "One Deep", "gen": 30, "file": "F.md",
                 "declared": False, "deep": True},
                # already on the 0-parent frontier: must NOT appear twice
                {"id": "P-ZER001", "name": "Zero Parent", "gen": 6, "file": "F.md",
                 "declared": False, "deep": False},
            ]
            rows = sp.lane_expand("/nonexistent")
            by_id = {r["id"]: r for r in rows}
            ids = [r["id"] for r in rows]

            self.assertEqual(len(ids), len(set(ids)),
                             "no overlap -- a duplicate id is double-counted work")
            self.assertEqual(by_id["P-ZER001"]["tier"], "silent",
                             "a 0-parent row is the SILENT tier")
            self.assertEqual(by_id["P-ONE001"]["tier"], "half_wired",
                             "a 1-parent row is now DRAWN, in the half_wired tier")
            self.assertNotIn("P-ZER002", by_id,
                             "NEGATIVE CONTROL: a DECLARED frontier row is not offered")
            self.assertNotIn("P-ONE002", by_id,
                             "NEGATIVE CONTROL: a row declared `no-second-parent` is not offered")
            tiers = [r["tier"] for r in rows]
            first_hw = tiers.index("half_wired")
            self.assertTrue(all(t == "silent" for t in tiers[:first_hw]),
                            "SILENT ranks ahead of HALF_WIRED")
            self.assertIn("wire it", by_id["P-ONE003"]["why"],
                          "a DEEP row's hint says wire the named mother")
            self.assertIn("declare", by_id["P-ONE001"]["why"],
                          "a SHALLOW row's hint offers the declaration too")
        finally:
            ef.rows_with_bodies, be.half_wired_rows = real_rows, real_hw

    def test_lane_target_is_never_capped_to_lane_size(self):
        """** THE TARGET IS NOT CAPPED TO THE LANE SIZE ** (operator, 31 JUL 2026: "I don't
        see any value in the cap").

        main() used to print `min(lane_target, lane_size)`, which turned an EMPTY LANE into
        a met goal: with 1 candidate it printed "LANE TARGET: 1", so any work at all was a
        full-strength hit. Same "an arm that never loses carries no signal" defect the arms
        reset was called to fix. It had already fired -- IMPROVE was drawn twice under the
        new hit rule and capped BOTH times (5 of 21, then 1 of 21), so the configured target
        had never once been tested.

        Every case carries its negative control, because the risk of this change is
        over-reporting dryness on a healthy lane.
        """
        # the case that motivated it: lane far smaller than target
        self.assertEqual(sp.target_and_dryness(21, 1), (21, True),
                         "a 1-row lane must still report the full target, and flag dryness")
        # NEGATIVE CONTROL: a lane bigger than target is NOT dry and must not be flagged
        self.assertEqual(sp.target_and_dryness(21, 305), (21, False),
                         "a healthy lane is not dry")
        # boundary: exactly enough is NOT dry
        self.assertEqual(sp.target_and_dryness(21, 21), (21, False),
                         "lane_size == target is reachable, not dry")
        self.assertEqual(sp.target_and_dryness(21, 20), (21, True),
                         "one short IS dry")
        # an empty lane reports the target and is dry -- it never reports 0
        self.assertEqual(sp.target_and_dryness(21, 0), (21, True),
                         "an empty lane must not print a target of 0")

    def test_per_lane_epoch_retires_only_that_lane(self):
        """** A LANE WHOSE DEFINITION CHANGES NEEDS ITS OWN RESET ** (deferred 24,
        31 JUL 2026). IMPROVE was redefined from keystone LOAD x THIN to the
        SOURCE_GAP harvest worklist, so its old observations describe a population
        the lane no longer draws from -- while EXPAND/VERIFY/ROTATE observations
        stay perfectly valid.

        A GLOBAL reset would have thrown away three good arms to fix one, which is
        why `lane_epochs` exists and why it COMPOSES with `arms_reset.date` instead
        of replacing it.
        """
        st = {"history": [
            {"date": "2026-07-30", "lane": "IMPROVE", "outcome": "hit"},
            {"date": "2026-07-30", "lane": "VERIFY", "outcome": "hit"},
            {"date": "2026-08-02", "lane": "IMPROVE", "outcome": "miss"},
            {"date": "2026-08-02", "lane": "VERIFY", "outcome": "hit"},
        ]}
        # no epochs at all -> everything is visible (the pre-existing behaviour)
        self.assertEqual(len(sp.since_epoch(st)), 4, "absent epochs must change nothing")

        # a PER-LANE epoch retires only that lane's older rows
        st["lane_epochs"] = {"IMPROVE": "2026-08-01"}
        seen = sp.since_epoch(st)
        improve = [h for h in seen if h["lane"] == "IMPROVE"]
        verify = [h for h in seen if h["lane"] == "VERIFY"]
        self.assertEqual(len(improve), 1, "IMPROVE's pre-epoch row is retired")
        self.assertEqual(improve[0]["date"], "2026-08-02")
        # NEGATIVE CONTROL: the other lane is untouched. If this ever drops to 1 the
        # per-lane epoch has become global again, which is the whole thing it avoids.
        self.assertEqual(len(verify), 2, "a per-lane epoch must NOT touch other lanes")

        # it COMPOSES with the global epoch rather than overriding it
        st["arms_reset"] = {"date": "2026-08-02"}
        seen = sp.since_epoch(st)
        self.assertEqual(len(seen), 2, "the global epoch still applies to every lane")
        self.assertTrue(all(h["date"] >= "2026-08-02" for h in seen))

        # and the history itself is never mutated -- the record is kept, only the
        # FLOORS' view narrows
        self.assertEqual(len(st["history"]), 4, "since_epoch must not drop rows from history")

    def test_harvestable_pid(self):
        """IMPROVE only offers entries a Recipe-S harvest can actually run against."""
        # Placeholders, never real PIDs: this is the PUBLIC repo, and a record
        # identifier is a pointer to a person even with no name beside it.
        for good in ("ABCD-123", "  EFGH-4JK "):
            self.assertTrue(sp.harvestable_pid(good), good)
        # NEGATIVE CONTROLS: the placeholders the vault uses for "not looked up yet"
        # and "looked, none exists" are NOT harvestable and must never enter the lane.
        for bad in (None, "", "   ", "TBD", "tbd", "none", "NONE", "-"):
            self.assertFalse(sp.harvestable_pid(bad), repr(bad))

    def test_record_rejects_unknown_lane_and_outcome(self):
        with self.assertRaises(SystemExit):
            sp.record({"arms": {}, "history": []}, "NOPE", "hit")
        with self.assertRaises(SystemExit):
            sp.record({"arms": {}, "history": []}, "EXPAND", "maybe")


class ImproveSplitTests(unittest.TestCase):
    """** deferred_decisions 34, option 1 (operator-directed 02 AUG 2026). **

    IMPROVE's two dispositions cost wildly differently and only one serves the
    biography goal, but they scored identically and nothing recorded which had
    happened -- so #128's all-FamilySearch draw read as a clean 17-of-21 while
    SINGLE_SOURCED went UP by 16 and MULTI_SOURCED did not move.

    The split is REPORTING ONLY. The negative control below is the load-bearing
    test: recording a split must leave the bandit arithmetic byte-identical, because
    the floor is "the same in every lane, counted in PEOPLE" and weighting it was
    rejected on sight.
    """

    def _st(self):
        return {"arms": {}, "history": [], "pending": None}

    def test_split_is_recorded_on_the_history_row(self):
        st = sp.record(self._st(), "IMPROVE", "hit", today="2026-08-02",
                       sourced=13, corroborated=8)
        self.assertEqual(st["history"][-1]["split"],
                         {"sourced": 13, "corroborated": 8, "verified": 0})

    def test_one_half_alone_is_enough_and_the_other_defaults_to_zero(self):
        st = sp.record(self._st(), "IMPROVE", "miss", today="2026-08-02", sourced=4)
        self.assertEqual(st["history"][-1]["split"],
                         {"sourced": 4, "corroborated": 0, "verified": 0})

    def test_zero_corroborated_is_RECORDED_not_dropped(self):
        """An explicit 0 is the #128 signal itself -- it must survive, not vanish
        into 'no split reported'."""
        st = sp.record(self._st(), "IMPROVE", "hit", today="2026-08-02",
                       sourced=17, corroborated=0)
        self.assertEqual(st["history"][-1]["split"]["corroborated"], 0)
        self.assertEqual(sp.last_improve_split(st)["corroborated"], 0)

    def test_no_split_leaves_no_key(self):
        st = sp.record(self._st(), "IMPROVE", "hit", today="2026-08-02")
        self.assertNotIn("split", st["history"][-1])

    def test_split_is_IMPROVE_ONLY(self):
        for lane in ("EXPAND", "VERIFY", "ROTATE"):
            with self.assertRaises(SystemExit, msg=lane):
                sp.record(self._st(), lane, "hit", sourced=1)

    def test_NEGATIVE_CONTROL_the_split_does_not_change_scoring(self):
        """Same two draws, one pair recorded with a split and one without: the arms
        must be identical. If this ever fails, the split has become a weight."""
        plain = self._st()
        plain = sp.record(plain, "IMPROVE", "hit", today="2026-08-02")
        plain = sp.record(plain, "IMPROVE", "miss", today="2026-08-02")
        split = self._st()
        split = sp.record(split, "IMPROVE", "hit", today="2026-08-02",
                          sourced=0, corroborated=21)
        split = sp.record(split, "IMPROVE", "miss", today="2026-08-02",
                          sourced=21, corroborated=0)
        self.assertEqual(plain["arms"], split["arms"])
        self.assertEqual(plain["arms"]["IMPROVE"], {"iterations": 2, "wins": 1})

    def test_last_improve_split_is_None_before_any_is_recorded(self):
        self.assertIsNone(sp.last_improve_split({"history": []}))
        self.assertIsNone(sp.last_improve_split({}))

    def test_last_improve_split_takes_the_NEWEST(self):
        st = self._st()
        st = sp.record(st, "IMPROVE", "hit", today="2026-08-01",
                       sourced=1, corroborated=1)
        st = sp.record(st, "IMPROVE", "hit", today="2026-08-02",
                       sourced=9, corroborated=12)
        self.assertEqual(sp.last_improve_split(st),
                         {"date": "2026-08-02", "sourced": 9, "corroborated": 12})

    def test_a_later_IMPROVE_row_WITHOUT_a_split_does_not_mask_the_last_one(self):
        """'not reported' and 'reported as none' are different facts; only the first
        is silent, so an unsplit row is skipped rather than read as zeroes."""
        st = self._st()
        st = sp.record(st, "IMPROVE", "hit", today="2026-08-01",
                       sourced=5, corroborated=6)
        st = sp.record(st, "IMPROVE", "hit", today="2026-08-02")
        self.assertEqual(sp.last_improve_split(st)["sourced"], 5)

    def test_other_lanes_never_supply_the_last_improve_split(self):
        st = self._st()
        st["history"] = [{"date": "2026-08-02", "lane": "VERIFY", "outcome": "hit",
                          "split": {"sourced": 99, "corroborated": 99}}]
        self.assertIsNone(sp.last_improve_split(st))


class LaneCollapseTests(unittest.TestCase):
    """** deferred 39 + 40 (operator-directed, 02 AUG 2026): VERIFY collapsed into
    IMPROVE, asymmetrically. **

    40 measured that the two lanes drew from mostly the same people (694 in both).
    39 measured that VERIFY's edge pool was keyed on a SELF-ASSIGNED mark covering
    3.2% of edges, and could not see ANY of the 8 children carrying an unexplained
    PARENT-GEN MISMATCH.

    The load-bearing part is the ASYMMETRY: PID liveness must not become a scoring
    unit, or the cheapest action in the system satisfies a floor that sourcing has
    never met.
    """

    def test_VERIFY_is_no_longer_a_lane(self):
        self.assertNotIn("VERIFY", sp.LANES)
        self.assertEqual(sp.LANES, ("EXPAND", "IMPROVE", "ROTATE"))

    def test_recording_VERIFY_is_REJECTED_not_silently_accepted(self):
        """A stale prompt or a habit must fail loudly, not write an orphan arm."""
        with self.assertRaises(SystemExit):
            sp.record({"arms": {}, "history": []}, "VERIFY", "hit",
                      today="2026-08-02")

    def test_verified_is_a_THIRD_split_slot_not_a_replacement(self):
        st = sp.record({"arms": {}, "history": [], "pending": None}, "IMPROVE",
                       "hit", today="2026-08-02",
                       sourced=3, corroborated=2, verified=6)
        self.assertEqual(st["history"][-1]["split"],
                         {"sourced": 3, "corroborated": 2, "verified": 6})

    def test_an_ALL_DEFECT_draw_is_recordable_and_visible(self):
        """A draw spent adjudicating edges must not read as 'achieved nothing'."""
        st = sp.record({"arms": {}, "history": [], "pending": None}, "IMPROVE",
                       "hit", today="2026-08-02", verified=21)
        sp_split = st["history"][-1]["split"]
        self.assertEqual(sp_split["verified"], 21)
        self.assertEqual((sp_split["sourced"], sp_split["corroborated"]), (0, 0))

    def test_the_split_still_does_NOT_change_the_arithmetic(self):
        """NEGATIVE CONTROL, inherited from deferred 34: reporting is not scoring.
        Adding `verified` must leave the bandit byte-identical."""
        a = sp.record({"arms": {}, "history": [], "pending": None}, "IMPROVE",
                      "hit", today="2026-08-02")
        b = sp.record({"arms": {}, "history": [], "pending": None}, "IMPROVE",
                      "hit", today="2026-08-02", sourced=1, corroborated=1,
                      verified=99)
        self.assertEqual(a["arms"], b["arms"])

    def test_verified_is_IMPROVE_only(self):
        with self.assertRaises(SystemExit):
            sp.record({"arms": {}, "history": [], "pending": None}, "EXPAND",
                      "hit", today="2026-08-02", verified=1)

    def test_pid_staleness_is_NOT_one_of_the_scoring_slots(self):
        """The asymmetry, pinned. There is deliberately no --probed/--pid slot: a
        PID confirmation is step 0 of prompt 1009 and scores nothing at all."""
        st = sp.record({"arms": {}, "history": [], "pending": None}, "IMPROVE",
                       "hit", today="2026-08-02", verified=1)
        self.assertEqual(set(st["history"][-1]["split"]),
                         {"sourced", "corroborated", "verified"})

    def test_IMPROVE_unit_text_says_a_PID_CHECK_SCORES_NOTHING(self):
        """The prompt and the plan must state the same rule; this is the plan half."""
        unit = sp.LANE_UNITS["IMPROVE"]
        self.assertIn("SCORES NOTHING", unit.upper())
        self.assertIn("DEFECT", unit.upper())


class ExpandDirectShareTests(unittest.TestCase):
    """EXPAND weights DIRECT ancestors over COLLATERALS by a reserved share, never by
    exclusion (operator, 18 SEP 2026), and a lane change can be dated WITHIN a day."""

    def _rows(self, prefix, n, direct):
        return [{"id": f"P-{prefix}{i:04d}", "name": f"{prefix}{i}", "gen": 5,
                 "direct": direct, "why": ""} for i in range(n)]

    def test_share_reserves_direct_first(self):
        d, c = self._rows("D", 20, True), self._rows("C", 20, False)
        out, dq, cq = sp.compose_share(d, c, 8, sp.EXPAND_DIRECT_SHARE)
        self.assertEqual((dq, cq), (6, 2))
        self.assertEqual(sum(r["direct"] for r in out[:8]), 6)
        self.assertEqual(len(out), 40, "composition reorders, never filters")

    def test_collateral_fills_when_direct_runs_short(self):
        d, c = self._rows("D", 2, True), self._rows("C", 20, False)
        out, dq, cq = sp.compose_share(d, c, 8, sp.EXPAND_DIRECT_SHARE)
        self.assertEqual(dq, 2)
        self.assertEqual(sum(not r["direct"] for r in out[:8]), 6,
                         "an unfilled direct quota must flow to collaterals")

    def test_direct_ancestor_walk_includes_question_edges(self):
        class R:
            def __init__(s, i, parents): s.id, s.parents = i, parents
        people = [R("P-A00001", ["P-B00001", "P-B00002?"]), R("P-B00001", ["P-C00001?"]),
                  R("P-B00002", []), R("P-C00001", []), R("P-S00001", ["P-B00001"]),
                  R("P-X00001", [])]
        o_iter, o_anchor = sp.person_store.iter_people, sp.vault_config.get_anchor
        sp.person_store.iter_people = lambda v: people
        sp.vault_config.get_anchor = lambda v: {"people": [{"id": "P-A00001"}]}
        try:
            got = sp.direct_ancestor_ids("x")
        finally:
            sp.person_store.iter_people, sp.vault_config.get_anchor = o_iter, o_anchor
        self.assertEqual(got, {"P-A00001", "P-B00001", "P-B00002", "P-C00001"})
        # NEGATIVE CONTROLS: a sibling (shares a parent) and an unlinked row are collateral
        self.assertNotIn("P-S00001", got)
        self.assertNotIn("P-X00001", got)

    def test_intraday_epoch_by_session(self):
        st = {"history": [
            {"date": "2026-09-18", "lane": "EXPAND", "outcome": "miss", "session": 203},
            {"date": "2026-09-18", "lane": "EXPAND", "outcome": "hit", "session": 205},
            {"date": "2026-09-18", "lane": "EXPAND", "outcome": "hit"},
            {"date": "2026-09-19", "lane": "EXPAND", "outcome": "miss", "session": 206},
            {"date": "2026-09-18", "lane": "IMPROVE", "outcome": "hit", "session": 203},
        ], "lane_epochs": {"EXPAND": {"date": "2026-09-18", "after_session": 204}}}
        seen = sp.since_epoch(st)
        self.assertEqual(sorted(h.get("session") or 0 for h in seen if h["lane"] == "EXPAND"),
                         [205, 206], "same-day rows count only after the sitting; a "
                         "session-less same-day row cannot prove it came after")
        self.assertEqual(len([h for h in seen if h["lane"] == "IMPROVE"]), 1,
                         "another lane is untouched")

    def test_set_lane_epoch_zeroes_arm_and_keeps_prior(self):
        st = {"arms": {"EXPAND": {"wins": 3, "iterations": 105}}, "history": []}
        sp.set_lane_epoch(st, "EXPAND", 204, "weighted draw", today="2026-09-18")
        self.assertEqual(st["arms"]["EXPAND"], {"wins": 0, "iterations": 0})
        self.assertEqual(st["lane_epochs"]["EXPAND"],
                         {"date": "2026-09-18", "after_session": 204})
        self.assertEqual(st["lane_resets"][-1]["prior"], {"wins": 3, "iterations": 105})

    def _stale_improve(self):
        """IMPROVE's epoch moved by hand, its arm left holding pre-epoch rows: the
        29 OCT 2026 shape (a 0/n EXPAND out-drawing an IMPROVE that hits)."""
        old = [{"date": "2026-08-10", "lane": "IMPROVE", "outcome": "miss", "session": 150}
               for _ in range(40)]
        # two sittings, so the bootstrap floor is clear and the EXPLOIT branch decides
        new = [{"date": "2026-09-20", "lane": "IMPROVE", "outcome": o, "session": s}
               for o, s in (("hit", 210), ("hit", 210), ("miss", 212), ("miss", 212))]
        exp = [{"date": "2026-10-20", "lane": "EXPAND", "outcome": "miss", "session": s}
               for s in (230, 231, 232)]
        sup = {"date": "2026-09-21", "lane": "IMPROVE", "outcome": "hit", "session": 211,
               "superseded": True}
        return {"arms": {"IMPROVE": {"wins": 2, "iterations": 44},
                         "EXPAND": {"wins": 0, "iterations": 3}},
                "history": old + new + [sup] + exp,
                "lane_epochs": {"IMPROVE": "2026-09-17",
                                "EXPAND": {"date": "2026-10-15", "after_session": 229}},
                "pending": None}

    def test_arm_from_history_reads_the_epoch_and_skips_superseded(self):
        st = self._stale_improve()
        self.assertEqual(sp.arm_from_history(st, "IMPROVE"), {"wins": 2, "iterations": 4})
        self.assertEqual(sp.arm_drift(st, sp.BANDIT_LANES),
                         {"IMPROVE": ({"wins": 2, "iterations": 44},
                                      {"wins": 2, "iterations": 4})})

    def test_a_stale_arm_draws_the_wrong_lane_and_rebase_fixes_it(self):
        st = self._stale_improve()
        sizes = {"EXPAND": 5, "IMPROVE": 5}
        self.assertEqual(sp.draw_lane(st, sizes, stale_after=99)[0], "EXPAND")
        st, changed = sp.rebase_arm(st, "IMPROVE", "epoch moved by hand", today="2026-10-29")
        self.assertTrue(changed)
        self.assertEqual(st["arms"]["IMPROVE"], {"wins": 2, "iterations": 4})
        self.assertEqual(st["lane_epochs"]["IMPROVE"], "2026-09-17", "epoch untouched")
        r = st["lane_resets"][-1]
        self.assertEqual((r["kind"], r["prior"], r["rebased_to"]),
                         ("rebase", {"wins": 2, "iterations": 44}, {"wins": 2, "iterations": 4}))
        self.assertEqual(sp.arm_drift(st, sp.BANDIT_LANES), {})
        self.assertEqual(sp.draw_lane(st, sizes, stale_after=99)[0], "IMPROVE")

    def test_rebase_is_a_noop_when_the_arm_already_matches(self):
        st = self._stale_improve()
        n = len(st["history"])
        _, changed = sp.rebase_arm(st, "EXPAND", "check")
        self.assertFalse(changed)
        self.assertNotIn("lane_resets", st)
        self.assertEqual(len(st["history"]), n, "history is never touched")

    def test_rebase_needs_a_reason(self):
        with self.assertRaises(SystemExit):
            sp.rebase_arm(self._stale_improve(), "IMPROVE", "  ")


if __name__ == "__main__":
    unittest.main()
