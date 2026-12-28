---
name: session-loop
description: Run a research sitting end to end — the four phase prompts (session start, research iterations, session review, session close), the three lanes and how they are drawn, what counts as a hit or a miss, and the order in which outcomes must be recorded. Use when starting or closing a session, drawing a lane, recording an iteration outcome, or deciding what work a sitting should do.
---

# The session loop

Four phase prompts, in order. The loop is the phases, not an ad-hoc sitting.

| Phase | Prompt | What it does |
|---|---|---|
| 1 | `prompts/1005-session-start.md` | Gate state vs baseline, vault confirmed, handoff read, operator items surfaced |
| 2 | `prompts/1006-research-iterations.md` | **The only loop.** `Iterations: N` lane draws |
| 3 | `prompts/1007-session-review.md` | Reconcile against the tools, re-measure every lane metric, assemble the write-back queue |
| 4 | `prompts/1008-session-close.md` | File the sitting and set up the next draw |

**Where a sitting pauses (operator, 22 DEC 2026).** One go-ahead at the end of phase 1
covers all of phase 2: the question slice, the biography slice, the lane iterations, then
the profile-review slice. Do not ask between them. Stop and report before phase 3, closures
first and decisions for the operator in one list. An unattended run continues instead.
Purchases and outward writes always wait for approval.

The default unit of research work inside phase 2 is
`prompts/1009-person-research-sweep.md`.

## The three lanes

**What each lane is FOR** (operator, 07 AUG 2026 — this is the definition; the pool a
builder happens to compute is an approximation of it):

| lane | purpose |
|---|---|
| **EXPAND** | Extend the tree. Review all **leaf nodes** on a regular basis — especially those with **0 or 1 parents**, or **0 spouses**. |
| **IMPROVE** | Review people who are **thinly sourced**, to see whether more can be gathered about them. |
| **ROTATE** | Re-visit **all** people periodically, to see whether new information has appeared. |

⭐⭐ **ROTATE IS THE EXPLOITATION ARM; EXPAND AND IMPROVE ARE THE EXPLORATION ARMS**
(operator, 07 AUG 2026). That is a statement about what the lanes ARE, not about how
they have scored. It matters because a bandit that maximises hit-rate will always
prefer the exploit arm: re-polling a known person is cheap and reliably "succeeds",
while extending and sourcing are slow and often fail. **Measured on this vault:
ROTATE 0.75, EXPAND 0.38, IMPROVE 0.06, and 8 of the last 12 draws went to ROTATE.**
A lane being cheap is not evidence that it is the valuable one. See
`deferred_decisions.md` for the open question about the mechanism.

`python3 scripts/session_plan.py` prints one ranked worklist across the three, and a
bandit picks the recommended one and prints the lane target.

⭐ **EXPAND WEIGHTS DIRECT ANCESTORS OVER COLLATERALS (18 SEP 2026, operator).** The pool is
split into DIRECT (reachable from a Gen 1 anchor by walking parent edges up, `?` edges
included) and COLLATERAL; each is rotated on its own and `compose_share` reserves
`expand_direct_share` (default 0.75: 6 of a floor of 8) for DIRECT. A weight, never an
exclusion: an unfilled quota flows to the other side. Each row's `why` ends `[direct
ancestor]` or `[collateral]`, and the plan prints the split. A new EXPAND epoch was started
after sitting #204 (`session_plan.py --set-epoch LANE --session N --reason ...`, which zeroes
the arm, keeps the prior in `lane_resets`, and dates the change within the day).

⭐ **EXPAND DEMOTES ROWS WHOSE ONLY ROUTE IS OFFLINE (15 OCT 2026, operator, deferred 74).** A
row whose declared `route` is in `.maintenance.json session_plan.offline_routes` (undigitised
archives reached only in person or by letter) is placed behind every workable row, before the
cooled ones, and is NEVER removed: the lane count is unchanged, the row's `why` says
`[offline route …: demoted]`, and when nothing else is left it is offered as before. The
framework default list is empty; changing the vault's list changes what EXPAND offers, so it
takes a `lane_epochs` entry (one was set after sitting #237). Pinned:
`scripts/test_offline_route_demotion.py`.

✅ **EXPAND's builder was WIDENED to the definition on 07 AUG 2026** (deferred 50).
It now draws **two tiers**: the SILENT 0-parent frontier, then **`HALF_WIRED`** rows
naming exactly one parent with no `no-second-parent` declaration (97 of them).
SILENT ranks first — a 0-parent row is unambiguously open, while a 1-parent row may
be perfectly correct.
- ⛔ **The frontier METRIC did not move.** SILENT/DECLARED still count only 0-parent
  rows, so nothing in the banner changed; the rows became DRAWABLE without any
  declaration being made on their behalf.
- ⚠ **Still drawn by NOTHING: the 535 rows with no spouse edge.**
- ⚠ Neither pool is a defect count: one parent is often correct, and many people
  never married. They are candidates, and they need read-before-acting care —
  **16 of 35 keyword matches were false**, the sentence being about the WIFE.

`--lane VERIFY` is rejected; that lane was collapsed into IMPROVE.

## Two rules that are easy to get wrong

**The lane target is a floor, and since 17 SEP 2026 it is PER-LANE** — a percentage
of the vault counted in PEOPLE, on every draw, set separately for each lane in
`.maintenance.json` `session_plan.lane_target_percent` (a number there still floors
every lane, which is the default). Cost per person and value of the person are not
inputs; what differs per lane is the RATE at which the lane can deliver people at
all. If the floor is missed, report what blocked it rather than arguing the floor.

The percentage is OF a pool: every person record by default, the profile-review pool
for ROTATE, and, when a vault sets `session_plan.lane_pool: {"EXPAND": "frontier"}`,
EXPAND's own frontier rows (07 DEC 2026), so EXPAND's floor tracks the work it can
draw instead of rising with every record the lane itself adds.

⚠ **A floor is the definition of a win, so hit rates compare WITHIN a lane, never
across lanes**, and wins earned under an older floor are not comparable to newer
ones — change a floor and register a `lane_epochs` entry in the same edit.

**Order: record, THEN plan.** `--record` clears the pending draw, so running
`session_plan.py` before the close is wiped by it. Use `session_close.py
--next-plan`, which runs the checklist in order so this cannot be got wrong.

```bash
python3 scripts/session_plan.py                              # the draw
python3 scripts/session_plan.py --record --lane <L> --outcome hit|miss
python3 scripts/session_close.py --log ... --summary ... --next-plan
```

**A wrong outcome is CORRECTED, never re-recorded or hand-edited** (21 SEP 2026):
`--record --lane <L> --outcome <right> --session N --supersede` marks the most recent
row for that lane and sitting `superseded` (kept as the audit trail), rolls it out of the
arm, and appends the correction with the original's date. A plain second `--record` is
NOT refused, because several iterations of one lane in one sitting are normal, so it would
silently add an observation: ask for the correction explicitly.

**A hit is the lane target met, or the lane ran dry. Short of target is a MISS.** An
arm that never loses carries no signal.

**A miss is a result, not wasted effort, and never a reason to skip an iteration**
(operator, 07 AUG 2026). Run the requested number of iterations. Expecting to miss
is not grounds for not drawing; an expensive or thin lane is not grounds for stopping
early. **Prefer a worked miss to an unrun iteration** — one is an observation, the
other is nothing. The only forbidden thing is recording a cycle that was *not worked*;
that has never meant a cycle with a *small yield*.

## The question slice (every sitting, since 18 SEP 2026)

The Open_Questions register is worked **every sitting**, not only when a lane runs dry
(that rule almost never fired: one measured month raised 36 and closed 3). Like the
profile-review slice, it is drawn, worked and recorded:

```bash
python3 scripts/question_drain.py --session N --draw          # 10 questions, ranked for closability
python3 scripts/question_drain.py --session N --record Q185 --outcome resolved --note "..."
python3 scripts/question_drain.py --heartbeat                 # net flow: raised vs closed
```

- **Located-but-unread sources first.** The draw skips BIG and op-gated questions, which is
  where most `UNREAD-SRC` rows sit. List them with `gen_question_index.py --tag UNREAD-SRC`
  and swap readable ones in with `--swap ... --with ...`, up to half the slice. Then prefer
  images recorded as illegible or uncertain. Detail in prompt 1006.
- **resolved**: write the terminal heading first (`question_store.py --resolve`); the
  script refuses `resolved` on a live question.
- **advanced**: the next document is now named. Real work, but the register does not shrink.
- **blocked**: an access limit; the question cools off for three sittings.
- **swap** a drawn question that is not closable before working it:
  `question_drain.py --session N --swap Q202 --note "why" [--with Q378]`. The next-ranked
  question (or the named one) takes the slot and counts as drawn; the swapped one cools off.
- The close command FAILS if the slice was not drawn or not recorded, and warns when the
  slice closed nothing. Ten is a floor (raised from three and five by operator rulings of 19
  and 21 SEP 2026): work more when they close fast.
- ⭐ **Judged by closures, not movement (operator, 22 SEP 2026).** Work each drawn question
  to a terminal status; `advanced` is what you record when the sitting cannot continue, not
  a unit of progress. Each earlier `advanced` costs a question one rank point (the draw shows
  `adv xN`), so long chains stop crowding out closable questions. The heartbeat prints the
  slice closure rate.

## The biography slice (every sitting, since 22 SEP 2026)

No lane's unit credits writing a life: IMPROVE credits citations, ROTATE credits external
finds. So a script draws a biography slice, like the question slice:

```bash
python3 scripts/bio_slice.py --session N --draw               # 5 entries: direct first, cited first
python3 scripts/bio_slice.py --session N --record P-XXXXXX --outcome written --note "..."
python3 scripts/bio_slice.py --heartbeat                      # BIO_COMPLETE + what slices wrote
```

- **written**: MEASURED. The script re-reads the entry and refuses the outcome unless a facet
  was gained or 3+ lines of biography were added since the draw.
- Before recording `written`, a **fresh subagent checks the life once** against its sources
  and edits nothing; you verify each point, then fix or remove what does not hold.
- **nothing-to-add**: the cited sources hold nothing more; the note names what was read.
- **blocked**: an access limit.
- Write the life in the entry's biography order (lede, origin, parents, occupation,
  residences, marriages, children, death, burial), promote cited dates into `born`/`died`,
  and move process narration to the log. A missing parent is EXPAND's gap, not this slice's.
- The close command FAILS if the slice was not drawn or not recorded, and warns when
  nothing was written.

## The FamilySearch link sample (each sitting until its target, since 28 DEC 2026)

Only in a vault with a `link_sample` block in `.maintenance.json`. It measures how many
cited FamilySearch links have died, from a few random links a sitting:

```bash
python3 scripts/link_sample.py --session N --draw
python3 scripts/link_sample.py --session N --record fs:1:1:XXXX-XXX --outcome works --note "..."
python3 scripts/link_sample.py --report
```

- Open each link as a normal page, one at a time. The script never contacts FamilySearch.
- **works / dead / different** are readings. **refused** (sign-in, human check, error,
  restricted) is not, and the link comes back next sitting.
- At the target it draws nothing more. Give the operator the result and let them decide.

## The link review (before recording or committing, since 24 DEC 2026)

Whenever the work wired a new `parents` edge, dropped the `?` from one, or raised an
`evidence_tier`, one **fresh subagent tries to disprove the batch** before it is recorded
or committed. The biography check asks whether a life matches its sources; this asks
whether the person belongs in the tree at all, since everyone above a wrong link is wrong
with it. The questions to give it and what to do with each answer are prompt 1006 step 3b.

- It quotes the words that state each link, or says that no record does.
- It edits nothing, and you check each objection against the record yourself.
- Passing the review never removes a `?` (a parent `?` needs a blind reading,
  `edge_reading.py`, which this does not replace); failing it puts back a dropped `?` or a raised tier.

To see which unproven steps matter most, run `python3 scripts/weakest_link_report.py`
(read-only): it ranks weak people and `?` parent links by how many ancestors each holds back.

## Recording work

- **Research_Log session index**: `python3 scripts/log_session.py`, never the Edit
  tool — the file is append-only and must never be read into context whole.
- **Anything needing further research** gets an `Open_Questions.md` entry *as well as*
  the narrative bullet. An entry states current state; the register is what is
  unresolved. Say what would settle it — a question with no named resolver is a
  complaint, not a research task.
- **A disposition is required to remove a row from a lane pool.** Prose alone is not
  a disposition.

## Related

- `audit-gates` skill — reading the phase-1 banner.
- `source-harvest` skill — the work phase 2 usually does.
- `person-entry` skill — writing what phase 2 finds.
