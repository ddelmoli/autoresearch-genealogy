# Method case law: the full narratives behind CLAUDE.method.md's rules

This file is the historical record: every rule's originating incident, its
measurements, worked examples, superseded texts preserved for the record, and
dated operator rulings. It is NOT loaded into sessions. Read the section you
need on demand (grep by rule name, script name, or date). The operative rules
are in `CLAUDE.method.md`; when the two disagree, the RULES file wins and this
file explains where the rule came from.

Split 15 AUG 2026 (operator-approved): the method file had grown to roughly
37k tokens of mostly incident narrative, loaded every session; a rule file
nobody can hold is a rule file nobody follows. Everything below is the method
file as it stood at the split, verbatim.

---

# Method: portable genealogy-vault methodology

The reusable "how" of an autoresearch genealogy vault — conventions, the person
meta-block grammar, integrity rules, and operational style. This file is **vault-
agnostic**: nothing here names a real person, and it is meant to be reused
verbatim across vaults. It is tracked, and `CLAUDE.md` `@import`s it, so a clone
loads it automatically.

**The private half stays local.** Per-client facts — the subject, the
generation-anchor table, a given vault's lineage→file layout — are real family
data, so they live in a `CLAUDE.instance.md` that is gitignored. The convention
is a thin, also-gitignored `CLAUDE.local.md` that `@import`s your instance file;
create one if you want per-vault facts in context. Nothing in this file depends
on either existing. See CONTRIBUTING.md "The framework/private boundary".

## Project Structure

The generic dir roles (`prompts/`, `reference/`, `workflows/`, `vault-template/`) are in **CLAUDE.md** (loaded alongside this file). A working install adds:
- A **vault directory** — the live, populated working tree (Family_Tree files + data). `vault-template/` is the empty starter you copy from; the vault is the instance. Keep it as its own repo (or at least gitignored): it holds real people and must never be committed to the framework repo.
- **Per-vault instance constants live in the vault's `.autoresearch.json`, read via `scripts/vault_config.py` (zero-dependency JSON loader) — NOT hard-coded in the scripts** (extracted 06 JUL 2026 for multi-vault / contract reuse). Covers: the GEDCOM filename (`gedcom`; falls back to the single `*.ged`), and the "structurally unsourceable" rules (`structural_gap`: `deep_gen_threshold` + region-scoped rules) consumed by `harvest_sources.py` and `build_edges.py` — **prefer `before_year`, which states the CRITERION, over the `pid_prefixes`/`pids` enumerations, which drift** (operator ruling 05 AUG 2026, Q157/Q144: the reference vault's rule keyed on FS-PID prefixes, an opaque external key, and had fallen 16 entries short of the cluster it describes; an entry with NO dated vitals never satisfies a `before_year` rule). Also: `anchor` (`kind: individual|couple` + `people[]` = the Gen-1 set; empty `people` synthesizes one person from `subject`; read via `vault_config.get_anchor`), `repositories` (id → read/write auth + `write.visibility`, default FamilySearch-only, a write target ships `enabled:false` unless opted in; `get_repositories`), and `hosts` (source-host registry, `locator_kind: ark|url|id`; `get_hosts`). Also: `person_model` (`file` default | `narrative`) selects how person records are stored on disk — one Markdown file per person (upstream/legacy) vs many people per lineage file, each a bold-name entry with an inline `- meta:` block; read via `vault_config.get_person_model` (an unrecognized value is a hard error, not a silent fallback). **Omit a block to accept its default — do NOT copy the default `repositories`/`hosts` into a vault config just to have them; write only what deviates.** Shape reference: `vault-template/.autoresearch.example.json`. An absent file/key falls back to generic defaults, so a fresh vault runs with zero config. When adding a new per-family constant to a script, put it here behind the loader instead of inlining it. (`session_audit.sh` similarly externalizes its advisory baseline to the vault's `.audit_baseline.txt`.) **Which vault the toolkit operates on** is resolved centrally by `vault_config.resolve_vault()` — precedence `AUTORESEARCH_VAULT` env var → a script's `--vault` arg → (a `../vault` sibling **only if one exists**, else a clear error). **There is NO implicit default vault** — you must say which vault you mean, so one toolkit install drives many vaults: `AUTORESEARCH_VAULT=~/vaults/<name> python3 scripts/gen_person_index.py --integrity`. Export `AUTORESEARCH_VAULT` before launching so the SessionStart audit + pre-commit run against the right vault (the pre-commit auto-points at the vault it is committing). **ONE narrow exception, and only for the read-only SessionStart banner** (widened 29 JUL 2026): requiring the env var meant that forgetting to export it produced a session with no gate values, no census and no frontier count, and *no error to notice* — the failure the rule was meant to prevent traded for a silent one. So `session_audit.sh` resolves in four steps — env → `.claude/last_vault` (which it writes on every success) → the sole vault-looking dir in the project → **ask** — and **always names the source in the banner**, because a hook runs non-interactively and cannot confirm anything itself: an `env` resolution is an explicit choice, an inferred one must be confirmed by the agent before any write, and 2+ candidates are never guessed. Point it elsewhere with `bash scripts/session_audit.sh --set-vault /path/to/vault`. `resolve_vault()` itself — the path every MUTATING script takes — stays strict, because a labelled read is safe where a silent write is not. A new per-script `--vault` arg should be wired as `vault_config.resolve_vault(args.vault)`.

## Prompt Format

The 7-field prompt structure (Goal / Metric / Direction / Verify / Guard / Iterations / Protocol) and the `Inputs To Replace` requirement are in **CLAUDE.md**. Addition: prompts use placeholder names `[SURNAME]`, `[ANCESTOR]`, `[LOCATION]`, `[DATE]`, `[VAULT_PATH]`.

## Vault Template Conventions

The **generic** file-frontmatter conventions — the `type`/`created`/`tags` minimum, the person/transcription/region/surname frontmatter fields (incl. `life_status` / `evidence_tier` / `profile_status`), the underscore-filename rule, the wikilink convention, and the `reference/vault-file-manifest.md` core-file names — live in **CLAUDE.md**, which Claude loads alongside this file. They are deliberately NOT restated here, so they cannot drift. (An earlier copy in this file had gone stale at `confidence` vs upstream's `evidence_tier`/`profile_status`; deferring to CLAUDE.md is the fix.)

**Deltas** for a vault on the `narrative` person model (the model this file documents):
- **People are recorded as bold-name NARRATIVE entries with a `- meta:` block** inside `Family_Tree*.md` (see "Person entry meta block" below) — NOT as per-person files. The template is [vault-template/templates/person_narrative.md](vault-template/templates/person_narrative.md); the per-person YAML *file* ([vault-template/templates/person.md](vault-template/templates/person.md)) is the other supported model, and the framework default.
- **Region / surname content is inline** ("Origins and Toponymy" sections within the lineage file), not separate `type: region` / `type: surname` files. **Size exception:** when a lineage file crosses the shard threshold and the Origins prose is the growth, the essay moves to a `Family_Tree_<Region>_Origins.md` companion (a 2-line pointer stays inline in the lineage file).

## Style

The generic style rules (no hyphens-as-punctuation, no emojis, source-first, log negative results, confidence tiers Strong/Moderate/Speculative, living-person privacy) are in **CLAUDE.md**. This vault's additional operational rules:

- **The session loop is FOUR PHASE PROMPTS and two commands (mechanized 29 JUL 2026; split into phases 31 JUL 2026).** A session runs `1005-session-start` (initialize: gate state vs baseline, vault confirmed, session number, Handoff read, operator items surfaced), then `1006-research-iterations` (**the only loop**, `Iterations: N` lane draws), then `1007-session-review` (reconcile against the tools, re-measure every lane metric, assemble the FS write-back queue), then `1008-session-close` (file it). The two commands sit inside phases 2 and 4. `python3 scripts/session_plan.py` prints ONE ranked worklist across **THREE** lanes — EXPAND (parentless SILENT frontier), IMPROVE, ROTATE (the profile-review draw)

  - **⛔ VERIFY WAS COLLAPSED INTO IMPROVE, 02 AUG 2026 (operator; deferred 39 + 40). There are THREE lanes.** The two already drew from mostly the same people — **694 in both, 72% of IMPROVE and 71% of VERIFY-PID** — and the two jobs are ONE ACTION: `1009-person-research-sweep` cannot harvest a person's FamilySearch sources without loading the profile, which *is* the liveness check. Stale-PID work had been justified as protection for IMPROVE's own harvest, i.e. it was a **precondition wearing a lane's clothes**.
  - **THE COLLAPSE IS ASYMMETRIC, AND THAT IS THE WHOLE DESIGN.** IMPROVE stood at 0 wins / 9 and VERIFY at 11 / 13, latterly on PID checks alone; a naive merge would hand the expensive lane a cheap way to meet a floor it had never met, so every honest miss would become a hit and the vault would stop seeing that six-source sweeps are slow. Therefore **confirming an FS PID is live SCORES NOTHING** — it is **step 0 of prompt 1009**, annotated on drawn rows, never a unit.
  - **AND `?` STOPPED DEFINING A POOL (deferred 39).** Keying the lane on a mark the vault puts on ITSELF meant it saw **76 of 2,393 edge tokens (3.2%)**, never re-examined the other 96.8%, and could not see **any** of the 8 children carrying an unexplained PARENT-GEN MISMATCH — the vault's own strongest "this edge is wrong" signal, drawn by nothing. IMPROVE now carries a third population, **DEFECT** = gate findings + unadjudicated `?` edges, with a reserved share of every draw (`IMPROVE_DEFECT_SHARE`). `build_edges.gen_mismatches()` is the SHARED computation behind both the gate line and the worklist, so the banner and the lane cannot drift.
  - IMPROVE proper is SOURCE_GAP + SINGLE_SOURCED entries (**redefined 31 JUL 2026, deferred 24** — it was keystone LOAD×THIN, which measures whether an entry was WRITTEN UP rather than whether it is SOURCED, and the two populations measured disjoint; `keystone_report` remains as a report). Its dispositions are recorded split three ways: **`--sourced`** (0 records → cited), **`--corroborated`** (1 host → 2+), **`--verified`** (a DEFECT row settled). A draw that was all-defect is legitimate and is visible as such, instead of reading like a draw that achieved nothing.
  - Each lane is fed by the owning tool's own candidate-builder; `session_plan` draws the recommended one with a **bandit over lanes** (state in the vault's `session_plan_snapshots.json`; bootstrap floor, staleness floor, then exploit) and prints the **Lane target**. ⚠ **A lane whose DEFINITION changes must get a `lane_epochs` entry**, which retires its old observations from the floors while keeping them in `history` — IMPROVE got one on 02 AUG 2026 for exactly this reason, and the retired VERIFY arm moved to `retired_arms` rather than being deleted.
  - **⚠ CANDIDATES ROTATE; THE HEAD OF A LANE IS NO LONGER FIXED (operator-directed, 01 AUG 2026).** Three of the four lanes ranked candidates with a DETERMINISTIC sort and took the top N, so a row that was open but merely HARD sat at the head of its lane every session for ever: on the reference vault one parent edge was walked and classified a permanent FS-GAP in **three separate sittings**, by three sessions that each reached the same answer unaided, and it still ranked FIRST in the next draw. `adjudicated` (deferred 32) fixed only the SETTLED half of that. Two mechanisms now sit on top, both in `session_plan.py` and pinned by `scripts/test_candidate_rotation.py`: (a) a per-lane **cooldown** — a row offered and not disposed of goes to the BACK for `offer_cooldown` sittings (default 3, `.maintenance.json`); (b) a **seeded stratified sample** — the first `1/HEAD_FRACTION` of the target is still taken strictly by priority, the rest is sampled from the pool, seeded so the list is STABLE across the several plan runs inside one iteration and resamples for the next. **Cooldown, not randomisation, is what stops the repetition**: a shuffle makes repetition unpredictable rather than rare, and pure randomisation would discard the real priority gen-ascending encodes. **A cooled row is DEPRIORITISED, never removed** (the lane size stays honest, and if everything is cooling the plain order is returned). **Offers are stamped at `--record`, not at plan time** — the plan writes them to `pending.offered` and `record()` stamps them only when the recorded lane MATCHES the drawn one, so overriding the draw cools nothing, and the SessionStart hook's own plan run cannot cool rows nobody looked at. Keyed on the **vault `id`**, never an external PID — keying those two differently is exactly what broke the ROTATE cooldown on 30 JUL 2026.: a percent of the vault counted in PEOPLE, per ITERATION. **Each iteration records its own outcome** (`session_plan.py --record --lane <L> --outcome hit|miss`), where **hit = the lane target was met, or the lane ran dry; short of target is a MISS** (the older "the metric moved at all" produced sixteen straight hits, and an arm that never loses carries no signal). `python3 scripts/session_close.py [--log ... --summary ...] --next-plan` then runs the close checklist in order (plan outcome, rotation clock, Research_Log row, handoff lint, ascii, handoff archive, next draw) and reports every step rather than letting one be silently skipped; **it takes no `--lane/--outcome` by default**, because phase 2 already recorded each iteration and a second record double-counts one sitting. ⚠ **ORDER: record, THEN plan.** `--record` sets `pending: null`, so a `session_plan.py` run BEFORE the close is wiped by it — a Handoff announced a pending EXPAND draw over a state file holding none, and the next session drew a different lane. `--next-plan` runs it last so this cannot be got wrong (pinned by `scripts/test_session_close.py`). The SessionStart banner's `plan ->` line is state-only and cheap; the full plan is phase 2's first COMMAND, not hook work.
- **THE GOAL IS A COMPLETE BIOGRAPHY PER PERSON, AND FAMILYSEARCH IS ONLY THE SYNC POINT (operator, 01 AUG 2026).** *"The eventual goal is for every person in the vault to have as complete a biographical entry as possible. When we're researching an individual we should visit as many resources as possible to gather as many primary sources as possible... We shouldn't rely just on FamilySearch -- that's just the online place we've chosen to sync with."* Measured when this was written: **660 of the 691 entries citing any source cited FamilySearch, and only 26 people in the whole vault cited two or more hosts** -- and the IMPROVE lane was literally *defined* as "SOURCE_GAP entries with a harvestable FS PID", so a person with no FS profile could not enter the improvement lane at all. Four things now hold the goal in place, none of them an intention: (a) **`1009-person-research-sweep`** is the default unit of research work -- FS Sources *and* Research Help hints *and* the discussions tab, then Ancestry, WikiTree and what it CITES, the region's own archive, newspapers/obituaries and the library surfaces, logging every resource including the empty ones; `1003-fs-source-harvest` is now just its FamilySearch leg. (b) **IMPROVE is un-gated from `harvestable_pid()`** and each row prints a non-FS route hint for its region. (c) **`SINGLE_SOURCED` / `MULTI_SOURCED`** in the census heartbeat -- a CROSS-CUTTING count, deliberately not a category, because a person with 30 FS ARKs and nothing else is `WELL_SOURCED` and single-sourced at the same time. (d) **`bio_completeness.py`** measures whether a LIFE HAS BEEN WRITTEN (born/died/parents/spouse-or-children/sources as core; occupation/residence/migration/military/probate/narrative as enrichment) -- a different axis from the record census, and the one the goal is actually about. ⚠ Its LIFE facets are keyword-detected, so they are a FLOOR and never a total. **A record count is not a biography: thirty ARKs and no prose is not finished work.**
- ⭐⭐ **AND THE LINEAGE POINTS AT ITS OWN TRIED ROUTES — the `ROUTES ALREADY TRIED IN THIS LINEAGE` block at the head of every `Family_Tree*` file (operator-directed 03 AUG 2026).** *"In the entry for a person you should know what routes have already been tried — or at least the routes checked by others in the file."* Regenerate with `python3 scripts/route_digest.py --apply` (idempotent; report-only by default).
  - ⭐ **ROUTES ARE REGIONAL, NOT PERSONAL, which is why the per-person pointer does not catch them.** The worked failure: a session proposed an archive for a comune while working in one shard, and the measured answer — *that archive's holdings for that comune BEGIN in a stated year; do not re-run* — sat in a DIFFERENT PERSON'S entry in a SIBLING SHARD, recorded six weeks earlier. Two further route re-proposals in the same sitting had the identical shape.
  - **Scope is the LINEAGE** — a root file plus every file whose name extends it (`_Collateral`, `_Deep`, `_Origins`, …), derived from the filenames, which is the same boundary the content-routing policy splits on. ⚠ The bare `Family_Tree` stem is excluded from root candidacy: it prefixes every shard, and leaving it in collapsed the whole vault into ONE lineage (measured: 50 files, 184 statements, 1 group).
  - **CLOSED routes sort above OPEN ones**, because re-proposing a closed route is the expensive error and re-proposing an open one is harmless. Both are grouped **per shard** so the alphabetically-first file cannot eat the cap — which is exactly how the finding this tool exists for got truncated out of its own first draft.
  - ⚠ **THE BLOCK IS BLOCKQUOTED, AND THAT IS LOAD-BEARING.** A bold span at line start IS the person-entry grammar; an un-quoted digest would mint a phantom entry and silently steal the following lines from a real one (integrity rule 8, spec/entry-boundary). Every emitted line carries `> `.
  - ⚠ **Extract the WHOLE bullet, not one sentence.** The first draft cut at the first full stop and kept the alarm while dropping the fact — the boundary YEAR was in the second sentence. Verified to move **no census count** (0 of 1,382 rows) and to leave frontmatter, entry-boundary, META_PRESENCE and GEN_HEADING at baseline.
- ⭐⭐ **THE ENTRY POINTS AT ITS OWN PRIOR RESEARCH — read the `- **Prior work**` bullet FIRST (standing rule, operator-directed 03 AUG 2026).** Every person entry whose identifiers appear in `logs/` carries, immediately under its `- meta:` line, a bullet listing those sessions newest-first. **Read it before doing anything to that person.** Regenerate with `python3 scripts/log_backlinks.py --apply` (idempotent; report-only by default).
  - **WHY IT EXISTS, and the reason is a measured failure, not a nicety.** The dominant failure across ~20 sittings was **re-deriving work already done**. Session #137 lost two findings that way and wrote a bolded warning into `Handoff.md` — *"BEFORE RESEARCHING ANY QUESTION, GREP logs/"*. Session #138 **read that warning during phase 1 and then made the same mistake four more times**: it retracted a whole "conflation cluster" (Q142) that was four ordinary parent-named-on-a-child's-record attachments, and re-proposed three research routes this vault had already measured and closed. **The rule was delivered, read, and ineffective** — which is this vault's standing evidence that an un-mechanized rule drifts.
  - ⭐ **The mechanism is placement, not discipline.** A coverage ledger or a lookup script needs somebody to REMEMBER it; the entry does not, because it is impossible to work a person without opening it. **Put the pointer where the reader already is.**
  - **Measured at adoption:** 443 logs, **1,073 people identifiable in them, 101 entries linking any log, 995 entries with prior work and no pointer** (2,682 pairs). Worst: one ancestor with **19 prior sessions and no pointer**; another whose 30 attached sources were being audited in that very sitting had **12**.
  - ⚠ **Matched on IDENTIFIERS, never on names** — a log is credited only when it cites the person's vault `id` or an external id that resolves to exactly ONE entry. Name matching would attach the wrong [ANCESTOR] to the wrong entry in a village where three generations share a forename. A token claimed by two people is DROPPED, not guessed.
  - ⚠ **"This log discussed this identifier" is NOT "this log is about this person."** A log that considered and REJECTED a PID still cites it — and that rejection is precisely the prior work a later session must not redo.
  - ⚠ The bullet goes **directly under `- meta:`**, never above it (a bullet above makes the roster and `prose_audit` read the wrong display name). Verified at adoption to move **no census count**: 995 bullets, 0 of 1,382 CSV rows changed.
- Check before searching. Before researching an ancestor, grep `vault/logs/` and `vault/Open_Questions.md` for their name to see what has already been tried. Do not repeat prior negative searches unless using a new source or strategy. ⭐ **The `- **Prior work**` bullet above is the cheap version of this check and should be read first; the grep remains the thorough version, and is still required for a person the bullet does not cover (no identifier in any log) and for PLACES, REPOSITORIES and ROUTES, which the bullet does not index at all.**
- **Check FS source citations before launching gap-fill scans.** Before running repeated scans of archive registers (Antenati, FamilySearch image collections) for a known person, open that person's FamilySearch profile, click the **Sources** tab, toggle **Detail View** on, and check each source for a "**Web Page (Link to the Record)**" field. Community contributors often paste the direct Antenati ARK to the source image. That image may sit in an adjacent fascicolo (e.g., a matrimoni processetti bundle) containing additional documents (estratti, marriage atti, consent docs) that resolve the question in one drill. Worked example: one ancestor's death date was resolved by a single FS source-link trace after ~1,200 gap-fill register scans had already been run on the wrong hypothesis — check the citations first.
- **Downsize register images before reading them with the Read tool.** Files saved from FamilySearch (`3Q9M-*.jpg`), Antenati, Geneteka, etc. are typically 3000-4500 px wide. The Anthropic API auto-downsizes images to about 1.15 MP for the model but still transmits the full base64 payload, so a 4218×3007 page costs roughly 10× more request bytes than the model actually uses. Multiple Reads of one large image over a long session can push the total request past the 32 MB API ceiling (`request_too_large: 413`). Before Read, run `sips -Z 1500 input.jpg --out /tmp/input-small.jpg` and Read the small copy. **To read a *specific* atto/entry at full cursive detail, crop just that region instead of downsizing the whole page: `magick input.jpg -crop WxH+X+Y /tmp/atto.png` (offset is +X+Y from top-left; optionally add `-resize 180% -normalize -sharpen 0x1` to aid 19th-c cursive), then Read the small crop — full detail for the region of interest at low payload.** ImageMagick 7 is installed at `/opt/homebrew/bin/magick` (PIL/Pillow is NOT installed — use ImageMagick, not Python PIL). If full resolution is genuinely needed across a whole page or for interactive locating, use the localhost-HTTP + browser zoom path instead, which keeps the full-res image out of the conversation context entirely. Incident to avoid: a 4218×3007 jpg Read 10× over one long session pushed the payload past 32 MB and blocked all further prompts with 413 until the file was removed.
- **Declarant-age estimates are ESTIMATES, not facts.** When a vault row's birth year is derived from an Italian (or other) 19th-century atto declarant-age field ("age 47 in 1879" → b.~1832), mark it as an estimate and expect ±2-12 yr outlier from any FS-corroborated birth year. Multiple datapoints across 19th-c Italian collateral rows have shown a consistent ±2-12 yr range, weighted toward 8-12 yr for older collaterals. Always prefer FS-precise birth years over declarant-age-derived estimates when both exist. When matching a declarant-derived vault row against FS Family-tab siblings, expand the age-window match tolerance to ±12 years rather than the usual ±2.
- **Append to the Research_Log "## Session Index" via `scripts/log_session.py`, NEVER via the Edit tool.** The prompts say "append a one-line summary entry to the session index" but name no tool; an Edit forces a full Read of the ~35k-token append-only file just to add one row. Use `python3 scripts/log_session.py --log "logs/YYYY-MM-DD-slug" --summary "..."` (structure-aware: inserts at the bottom of the table, before any trailing section; appends by default, `--dry-run` to preview). This file is append-only — nothing should ever full-read it into context.
- **A person entry states CURRENT state; the sequence of how it was learned lives in `logs/` (rule added 29 JUL 2026).** The dominant failure mode in prose quality is append-only supersession: a dated bullet is added, a later bullet corrects or completes it, and BOTH remain — so an entry reads as 16 bullets of session history in which a superseded research plan still looks live ("This note stood for seven weeks reading as an open task after it had been completed within hours", as one entry's own retraction puts it; the worst file measured 6,700 tokens per person against a corpus median of ~500). The rule: when a bullet supersedes an earlier one, the superseded bullet MOVES to the session log that documents the work (or a dated supersession log), and the entry keeps one current-state bullet plus the log pointer. Dated bullets are for FACTS with dates (a record, a negative search), not for narrating the entry's own revision history. The same applies to hand-`~~strikethrough~~` inside entries: a struck claim with a `SUPERSEDED` continuation is history — move it to the log. (Deliberate discrepancy MARKERS on a bold name being tracked as a known same-name hazard are the exception, and should never sit at line start where they read as entry grammar.)
- **⭐ ANYTHING THAT NEEDS FURTHER RESEARCH TO RESOLVE GETS AN `Open_Questions.md` ENTRY, IN ADDITION TO THE NARRATIVE (standing order, operator-directed 02 AUG 2026).** The narrative bullet is not enough and never was. **A person entry states CURRENT STATE; `Open_Questions.md` is the register of what is UNRESOLVED** — so a discrepancy written only into an entry is invisible to every mechanism that picks work, and simply waits for someone to re-read that entry by chance.
  - **The evidence for the rule.** One sitting's harvests surfaced: **a Gen-9 ancestor's MATERNITY** — his father had two wives, the child's 1767 birth fell in range for both, and the answer decides an entire Gen-11 branch — walked and adjudicated two sessions earlier, written into the entry (correctly, with the `adjudicated:` key), and **never raised as a question**; three competing marriage dates for one couple; three vault-vs-record date conflicts; and three children left unnamed because their registrations index under the father. **Every one was in an entry and none was in the register**, and the maternity case had been sitting that way for weeks.
  - **The threshold — a question is owed when RESOLVING IT NEEDS WORK NOT YET DONE**: a source located but not read, a record not yet found, a choice between candidates, a contradiction between a vault value and a record. **NOT owed** for something you actually settled, and NOT for a closed negative with no remaining route — that is a **declaration** on the entry (and, if it should leave a worklist, a `structural_gap` rule).
  - **Batch the thin ones.** Several low-stakes findings of the same shape belong in ONE numbered question with a table, not three. Proliferating near-empty questions makes the register unreadable, which defeats it.
  - **Cross-link both ways**: the entry names the question (`tracked as [[Open_Questions]] Q114`), the question names the ids and the locators. The entry then keeps ONE current-state bullet, per the supersession rule above.
  - ⚠ **Say what would settle it.** A question without a named resolver — a specific record, register, or repository — is a complaint, not a research task.
- **Resolve an Open_Question with a PLAIN heading + terminal status; do NOT hand-strikethrough it.** When a question is fully resolved, change its heading to `### N. Title — RESOLVED <date> (note)` (terminal status — `RESOLVED` / `RULED OUT` / `CLOSED` / `CONFIRMED FAIL` / `FULLY RESOLVED` — must be the FIRST word *after the last em-dash*, so put any qualifier in parens AFTER it: `— RESOLVED 30 JUN 2026 (pirate detach)`, never `— pirate detach RESOLVED`). Leave the resolution write-up in the body. **Do NOT manually wrap the heading in `~~strikethrough~~`.** When the archiver migrates the block it now **removes the block entirely** and records ONE terse line in a single **`## Resolved & Closed — Index`** section (compact-index model adopted 01 JUL 2026, replacing the old per-question inline struck-heading tombstones — 0 wikilinks depended on the in-file anchors, and 45 scattered struck headings were more clutter than the breadcrumb was worth). A hand-struck heading still migrates fine (detection keys on terminal status, not the `~~`). To sweep resolved entries into `Open_Questions_Resolved.md` (when the file is over its `.maintenance.json` token threshold): `python3 scripts/archive_sections.py --target open-questions` (dry-run) then `--apply` (versioned snapshot to `Open_Questions_Archive/`, idempotent; full text -> Resolved file + one index row -> live file). One-time back-fill of legacy inline tombstones: `--migrate-tombstones` (done 01 JUL 2026: 48 converted).
  - ⚠⚠ **THE TRAILING-PROVENANCE TRAP, AND IT IS WHY THIS RULE IS NOW MECHANIZED (11 AUG 2026).** The "first word after the LAST em-dash" clause above is not a style preference — it is load-bearing, and it was violated **28 times in 144 questions (19%)** by a single natural habit: keeping a stable `— raised <date> (session #N)` suffix on the heading and INSERTING the status before it. The status slot then holds the provenance, no terminal keyword matches, and **the block silently stops being archivable** while the archiver truthfully reports "nothing to archive". Measured: Q188 and Q219 were both fully resolved on 09 AUG 2026 and both sat live for this reason; 26 more were latent. Same class as the 30 JUN 2026 backlog (12 resolved entries stuck inline, file 24k over threshold, engine reporting nothing to do).
  - **Write the provenance INTO THE TITLE, never after the status:** `### N. Title (raised 05 AUG 2026, session #144) — RESOLVED 09 AUG 2026 (note)`.
  - **Gated by `archive_sections.py --lint-headings`** (advisory, baseline 0, in the SessionStart banner as `oq-headings`). A non-zero is a FUTURE silent backlog, not a present error.
  - ⛔ **Do NOT "fix" this by widening the detector to accept a terminal status in any em-dash segment.** That was measured and rejected: it archives **live** questions whose headings cite ANOTHER question's status (`split out of the RESOLVED Q195` — Q134 and Q254 both). The last-em-dash rule is correct; the authoring end is what needed the guard.

### Route knowledge filed where nobody will be standing (28 NOV 2026, session #262, post-close)

An operator question about two direct ancestors in two different shards turned up a reusable
route fact, and the rows recording it were filed three different wrong ways in one sitting. None
of the three was caught by a gate; all three were caught by grepping the row's own text to see
where the digest had actually put it. **That grep is the discipline this case establishes.**

**First: the master section reaches exactly one file.** Both rows went under `## Family_Tree`,
which looked obviously right because both people are direct ancestors and both entries descend
from that master file. But `route_digest.py` scopes per root STEM, and the method file's own
parenthesis is the reason: the bare `Family_Tree` stem is excluded from root candidacy. So each
shard is its own root, each digest says *"across all 1 file(s)"*, and a row under `## Family_Tree`
rendered into `Family_Tree.md` alone. **Both rows were invisible to the two files holding the two
people they were about.** Fixed by adding a section per worked root.

**Second: appending is the one placement that can hide a row.** A third row went at the END of a
112-row section and rendered nowhere. The arithmetic is `per_shard = max(2, cap // n_shards + 1)`,
and because register rows carry an empty shard slot they all share ONE bucket, so `n_shards` is 1
and the limit is `--cap` + 1 = **19 per kind** at the default: the row was closure **#75 of 75**.
Moving it to the top of its section put it into **18 shard files**. ⚠ Measured at the same time:
only **3 of 17 sections** are over the limit at all, so the cap is not the usual problem and
raising it was not the fix. ⚠ The row it displaced was uncurated `--seed` residue, a person-scoped
frontier declaration that is not a route fact: **a displacement is a cue to curate the section,
not to widen the window.**

⛔ **And two claims written into the rule before measuring were wrong, which is the real lesson.**
"`⊘` is never truncated and `⏭` is" is false: `render()` caps both kinds at the same `per_shard`.
The row that appeared after being re-marked `⊘` appeared for a different reason entirely, since
its section holds 11 closures and 7 open routes and **is not capped in either direction** — the
marker change was correct on accuracy grounds (a field that exists only on the image is a coverage
boundary) and irrelevant to visibility. The inference "I changed X and then Y rendered, so X
caused Y" was made without ever reading the file before the change. Same shape as the standing
instrument rule: **a before-and-after with no "before" measurement is not a measurement.**

**Third, the inverse direction: `CLOSURE_PAT` phrases are reserved in entry prose.** The first
version of the person bullet said a record was "cited index-only", and `index-only` is in the
closure vocabulary, so the digest scraped that PERSON fact into the lineage digest as a regional
route, displacing a real one. The extractor was behaving exactly as designed. Reworded to "never
opened at the image". **Route vocabulary in an entry bullet is load-bearing in both directions:
it can fail to file a route fact, and it can file a person fact as a route.**

### A manifest cited index-only has not been read (28 NOV 2026, session #262)

Two men of one vault, worked a few hours apart, each turned out to have spent years in
America before the arrival their entries called their first. **Both facts came off the
same column of the same form, and neither was reachable by any search.**

**The structure.** A post-1906 US passenger manifest is a two-page spread held as TWO
images. The LEFT page carries columns 1-13 — name, age, occupation, last permanent
residence, nearest relative in the country left behind, final destination — and is what
every index on every host is built from. The RIGHT page carries **columns 14-33**, and
the FamilySearch viewer states its status in terms: *"No Names. This image has not been
indexed."* ⛔ So **column 18, "whether ever before in the United States; and if so, when
and where", cannot be reached by a search on any host, for any passenger.** It exists at
the image, at the image number one higher than the indexed one, together with column 19
(whom the passenger is going to join, with their AMERICAN street address) and the money
columns.

**What it cost.** One man's 1905 sheet answers *"1893-1902, at Brookville"* — nine years.
The other's 1921 sheet answers `yes / 906-13 / Mass.` — seven years, declared by a man
whose entry had him first arriving at thirty when he had in fact first come at about
fifteen. **Both records had been cited in the vault for months**, one of them for five,
as index locators nobody had opened. The reading is not delicate: the sheets write other
passengers' periods the same way (`906-15`, `914-19`), so the only skill required was
opening the facing page.

⭐ **The rule this produces is operational, not descriptive: a manifest cited index-only
has not been READ**, however many locators the entry carries and however confident the
index extract looks. It is the transcription rule with a new face — the index is a
finding aid built from half the document.

⛔⛔ **The companion error, made on BOTH men, in the same two columns.** Each entry said
the man "travelled with" relatives who were not aboard. **Column 12 is the nearest
relative in the country LEFT BEHIND**, so that person is at HOME: one entry's "travelling
companion" was a wife who did not emigrate for another fourteen months, and the other's
was a wife who never emigrated at all. **Column 19 is whom the passenger is GOING TO
JOIN**, so that person is ALREADY in America: both entries' other "companion" was a
brother-in-law at a named American address. ⚠ The mechanism is worth stating because it
will keep happening: **FamilySearch mints index personas from the relative columns as
well as from passenger lines**, so the record page shows a cluster of names that reads
like a travelling party and is not one. The viewer's own Names panel on an unrelated row
of the same sheet lists a wife named only in column 12, which is how the pattern was
confirmed rather than guessed. **Check which COLUMN a name sits in before writing that
anyone travelled together** — and note that column 19 hands you a street address, which
is a research route the index never surfaces either.

### The worked example is where vault data crosses into the public repo (24 AUG 2026, session #181)

Two new framework files were written the same sitting and **both carried real vault surnames into
`scripts/`**, in the docstring paragraph explaining why the code exists.

`persona_dup_audit.py` opened with the row that proved the defect — the person's name, her `P-` id
and both real ARKs — because that is what made the rationale concrete. `privacy-audit-repo` returned
**4 finding groups** (one 4-char denylist term across two files, two record identifiers) and the
commit did not happen. Scrubbed to "an entry cited one 1911 marriage twice".

Hours later `session_plan.py` and `test_question_labels.py` did it again, in the paragraph
justifying the Q-number tags: two surnames used to show the measurement was real. The audit caught
it again, on a 5-char term.

**The pattern is not carelessness about the rule — it is that the rule's target moves.** Nobody
puts a family into a public repo on purpose; they put in *the example that proves the code was
needed*, and in this project every such example is a real person. The gate is the only thing that
distinguishes the two, which is why it must run at docstring-writing time and not only at push.

⭐ **The fix that costs nothing:** the measurement carries the argument, the name does not.
*"The register named 359 people and 28 entries carried a flag"* is more persuasive than any
surname, and it is publishable. The named version belongs in the vault's session log, and the
cross-reference points framework -> vault only.


### A biography facet earned by a word about somebody else (03 DEC 2026, session #265, biography slice)

The slice drew a thirteenth-century woman whose entry was the thinnest of the five. The work done on
her was real and came entirely out of her own footnotes: the authority already cited on the entry
**named her second husband**, where her own prose had left him as a bare surname; a floruit was added
from the one dated event in her life; and the fine she paid was read for what it showed rather than
merely reported.

`bio_slice.py --record ... --outcome written` then came back **"facets gained: occupation"**.

She had no occupation, and none had been claimed for her. The trigger was a phrase in the sentence
hedging the marriage order — *"the style a clerk used"* — describing **the scribe who wrote the roll**.
`bio_completeness.OCCUPATION_RE` matches `clerk` anywhere in the entry text, and the entry is the unit.

⚠ **This is wider than the variant the previous sitting recorded.** That one was a sentence DENYING
the facets (*"his occupation, probate and residence are unread"*), which at least concerned the
subject. This one concerns **a third party who appears only as the mechanism of the record** — and
scribes, witnesses, informants, midwives, declarants and neighbouring householders are exactly the
people a well-cited entry mentions. The richer the apparatus, the more occupation nouns it carries,
so **the defect gets likelier as the entry gets better.**

⭐ **The fix, and why it is cheap.** The script PRINTS the facets it credited. Reading that line back
and pointing at each gained facet in the person's own life takes seconds, and a facet that cannot be
pointed at is false. Here the sentence was reworded, the genuine additions were split into their own
bullets so the growth was real rather than packed inside existing long lines, and the row was
re-recorded with `--supersede`: **written on +4 narrative lines, 0 facets gained**, which is the
honest reading and the stronger one. A line count cannot be earned by somebody else's trade.

⛔ Do NOT widen the regex to exclude these words. `clerk`, `servant` and `smith` are real occupations
for real subjects, and the vault holds people who were all three; narrowing the detector to dodge one
false positive would lose true ones. The metric is a FLOOR and is documented as credulous — the
remedy is the read-back, not the pattern.


## The entry is a biography (entry shape; operator goals, 15 AUG 2026)

**The target for a person entry is a Wikipedia-style biographical article**, and the
order of an entry is the order of that article:

1. **Header + `- meta:`** — the title and infobox (machine layer; grammar below).
2. **`- **Prior work**`** — the generated pointer, directly under the meta.
3. **The biography** — a lede (who this person was, in a sentence), then the life in
   chronological order: origin, parents, occupation, residences, migration,
   marriage(s), children, death, burial. Prose or fact bullets; this is the axis
   `bio_completeness.py` measures and the part a human reads. Narrative prose is
   WANTED here — "thirty ARKs and no prose is not finished work."
4. **`- **Sources**`** — the references (Spec 03 grammar, rule 8).
5. **Compact apparatus, LAST** — `Named-in` / `Sibling records` / negated locators /
   `FS write-back` bullets.

**Process narration is the TALK PAGE and stays off the article.** How a fact was
found, corrected, retracted or re-counted is session history: it belongs in the
session log (which `Prior work` points at) — or, when it is reusable, in the route
register. Measured 15 AUG 2026, and it is why this rule exists: the worst audited
entry held 9,952 bytes of which **46 stated the person's life (0.5%)**, and across
the six busiest files the first plain life fact sat a median of 5-19 bullets below
the audit stack, under headline-bolded process history.

- **Emphasis marks live hazards, not history.** `⛔`/`⚠` on an entry is for a
  same-name trap, a refuted identity, a privacy constraint — something the next
  reader must not miss. A corrected count or a superseded estimate is not shouted;
  it moves to the log with the rest of the chronology.
- **Burn down on touch, never in bulk.** When a lane draws a person, part of the
  disposition is triaging the entry toward this shape: conclusions into the
  biography, source/route facts into the route register, chronology into the log.
  ⚠ Diff the census by row whenever moved prose carries locators — negation scope
  is the ENTRY, and moving a quoted token can silently negate or credit it.

## Knowledge routing: three kinds, three homes (operator goals, 15 AUG 2026)

Everything a session learns is one of three kinds. **File it where the next session
will already be standing** — the same placement principle as the `Prior work`
bullet:

| kind | test | home |
|---|---|---|
| person fact — including a person-scoped negative ("no [SURNAME] death in the printed town VR 1710-1720") | about ONE life | the entry: biography, `Sources`, negated apparatus |
| route/source fact ("FreeREG Droitwich coverage is 1929-1948 only"; "England Marriages 1538-1973 has no widow field on any record") | true whichever person you research | the **route register** — `Route_Register.md`, one `##` section per lineage; `route_digest.py --apply` renders the per-file digest view from it, `--candidates` lists prose statements not yet moved |
| method/tooling ruling | about how the vault itself works | a rule in this file, its incident narrative in the case-law companion |

A route fact written into one person's entry is findable only by accident — that is
the misfiling the old digest scraped around, and it is how one archive's coverage
boundary was re-derived in three separate sittings. The routing decides where the
KNOWLEDGE lives; `Open_Questions` still decides what is OWED (an unresolved item of
any kind gets its register entry, per the standing rule).

## Person entry meta block (the machine-readable person record; v3 YAML-flow grammar adopted 24 JUN 2026)

**This section describes the `narrative` person model** (`person_model: narrative` in `.autoresearch.json`) — many people per lineage file, each a `- meta:` entry. The framework also supports the default **`file`** model (one `type: person` Markdown file per person, YAML frontmatter); the two encode the SAME `PersonRecord` fields and are inter-convertible (`scripts/convert_person_model.py`, runbook [workflows/switch-person-model.md](workflows/switch-person-model.md)). All record-consuming tooling reads/writes through the model-agnostic seam `scripts/person_store.py` (`iter_people`/`write_person`, dispatched by `vault_config.get_person_model`); the meta-block grammar below is how the narrative backend spells each field. See spec `optional-person-model`. The file-model spelling of the same fields is the person-file frontmatter (the optional `id`/`generation`/`parents`/`spouse`/`flags` keys added upstream), per the field-map at the end of this section.

The narratives are the single source of truth for people; **`Person_Index.md` was RETIRED and deleted on 24 JUN 2026**. Each person entry in a `Family_Tree*.md` file carries a **machine-readable meta block** as its **first body bullet**, directly under the bold-name header. The gen-sorted roster the old index provided is produced ON DEMAND: `python3 scripts/gen_person_index.py --write /tmp/roster.md`. See `scripts/gen_person_index.py` (generator / `--integrity` gate / `--gap-report`), `scripts/mint_ids.py` (id minter).

Copy-paste template: **[vault-template/templates/person_narrative.md](vault-template/templates/person_narrative.md)** (the narrative-entry + meta-block shape; [vault-template/templates/person.md](vault-template/templates/person.md) is the standalone per-person-file model).

**v3 grammar = a VALID YAML flow-mapping** (adopted to maximize compatibility with the upstream `templates/person.md` frontmatter vocabulary — see the field-map below). It is parseable by `yaml.safe_load` *and* by the zero-dependency reader in `gen_person_index._parse_flow_mapping` (PyYAML is optional). The format can't be file-frontmatter (that's per-file; the narrative model packs many people per file), but the inline flow-mapping is real YAML with upstream's exact field names + values.

```
**Jane Example Ancestor** (b. Dec 1840, Somewhereton; d. 1873; FS PID XXXX-XXX)
- meta: {id: P-7K3QM2, evidence_tier: strong_signal, profile_status: complete, life_status: deceased, generation: 6, fs: XXXX-XXX}
- **FS-attached sources** (...)
```

**The meta block — NOT the bold name — is the identity and detection anchor.** `gen_person_index` finds entries by their `- meta:` line and keys identity on `id`; it reads the bold name from the line above purely for DISPLAY + vitals. So a bold name with parens, quotes, commas, or lowercase words is fine — it can no longer make an entry invisible or duplicate it. Format the bold name for human readability; the machine never depends on it.

Grammar (YAML flow-mapping `{k: v, k: v}`; conventional field order below):
- `id` — the **vault-owned primary key**: `P-` + 6 Crockford base32 chars (no I/L/O/U), e.g. `P-7K3QM2`. **REQUIRED, unique, NEVER reused or hand-edited.** The ONLY identity key — dedup, matching, and Phase-2 `parents`/`spouse` edges reference `id`, never names/dates/external PIDs. Mint with `python3 scripts/mint_ids.py --apply` (idempotent; handles both grammars). A deleted entry's id is retired, not reused.
- `evidence_tier` — `strong_signal` / `moderate_signal` / `speculative` (upstream's claim-quality vocabulary). **OPTIONAL: absence = unassessed** (pair with `profile_status: stub`). There is NO `unknown`/`U` tier — "haven't assessed" is expressed by omitting the field, not by a fourth value.
- `profile_status` — `stub` / `partial` / `complete` (upstream's file-completeness vocabulary, **orthogonal to evidence_tier**: a well-sourced record can be `complete` with no `evidence_tier`, and a `strong_signal` claim can still be a `stub`). `complete` = the entry carries a **`- **Sources**` bullet**; `partial` = tiered but unsourced; `stub` = thin/unassessed collateral.
  - **AMENDED 23 JUL 2026 — a RECORD ARK is not the only thing that earns `complete`.** The old wording made `complete` mean "has an FS-attached-sources bullet", which silently tied a *documentation* judgement to one *evidence class*. For record-era ancestors that is harmless. For medieval, peerage and colonial-book lines it is simply wrong: those people are documented by charters, chronicles and scholarly compilations, and the Recipe-S policy **deliberately excludes** book/journal citations from the ARK metric (invariant 8, class (c)) so that coverage cannot inflate on bibliography. The two rules composed into an absurdity — a Carolingian cited to Cawley, Richardson and the *Monumenta Germaniae Historica* could never be better than `stub`, which reads as "nobody has researched this" about some of the best-documented people in the vault.
  - **The rule now:** `complete` is earned by a `- **Sources**` bullet citing EITHER (a) independent primary **records** (`host:locator` per Spec 03 — the ARK path), OR (b) **scholarly apparatus**: FMG Medlands (Cawley), Richardson *Royal Ancestry* / *Magna Carta Ancestry*, Complete Peerage, ODNB (with DOI), the Henry Project, MGH / named chronicles, Great Migration, NEHGR / TAG, published town Vital Records. Cite (b) with page or section refs in the bullet, the same way (a) cites locators. **This does NOT change the ARK coverage metric** — `harvest_sources` still counts only records, so the census stays honest. It changes only what the per-entry status field is allowed to claim.
  - **Not everything counts.** User trees (Geni, Ancestry, RootsFinder, copied WikiTree assertions) earn nothing under either limb — they copy each other, and often copy your vault. WikiTree's *cited sources* remain a separate corroboration layer, not a status upgrade.
  - **The matching census split:** `harvest_sources` now reports **`BOOK_SOURCED`** (0 ARKs, structurally unsourceable, but cites scholarly apparatus — finished work) and **`UNCITED`** (0 ARKs and no citation of any kind — the real worklist) in place of the single `STRUCTURAL_GAP`. At the split this vault's 186 structural entries were 101 / 85, so nearly half of what the census described as "cited in prose" was not cited anywhere. **`UNCITED` is the list to work, and its route is a library/archive pass, not an FS harvest.**
- `life_status` — `living` / `deceased` / `unknown` (upstream's privacy field). **Autonomous web research MUST skip `living` AND `unknown`.** For WRITE-BACK the gate is **per-target** (Spec 04, `multi-anchor-multi-repo`): a **public** target (a shared tree — FamilySearch, WikiTree) denies `living`/`unknown`; a **private** target (a personal Ancestry-style tree) may include them. This is decided in ONE place — `scripts/privacy_gate.py` `gate(vault, repo_id, life_status)` — which every write path calls (it also refuses a repo that is not a `write.enabled` target); do NOT restate the rule inline where it can drift. With no `repositories` configured the only target is public FS, so the effective rule is the historical "skip `living` and `unknown`". 110-year presumption seeds `life_status`; explicit "living"/"possibly living" in the header → `living`.
- `generation` — generation counted from the subject (Gen 1), integer, or omitted if undetermined. REQUIRED for the roster. Per-person source of truth (not inferred from `### Generation N` headings, which fail for theme-organized collateral). Phase 2: computed from the parent-edge graph.
  - **⚠ WRITE IT EXPLICITLY IN A `## Collateral stub entries` SECTION.** There is a fallback to the nearest preceding `### Generation N` heading, and it used to reach **across unrelated `##` sections** — a stub section has no Generation headings of its own, so the nearest one could sit ~180 lines and three sections above. An entry that deliberately omitted `generation` was silently relabelled **28 → 30** and duly reported as a Gen-30 frontier row; **no gate objected, because `NEEDS_META` is satisfied by a generation being FOUND, not by its being RIGHT**, and the vault's own "the meta block is the source of truth, not the heading" rule was quietly inverted. Fixed 31 JUL 2026 (deferred_decisions 10): the fallback now stops at any `#`/`##`-level heading, so an entry past a boundary reports `generation: None` — honest, and visible to `NEEDS_META`. An explicit value always wins; write one.
- `fs` — FamilySearch PID, or `TBD` (not-yet-searched) / `none` (searched, no profile) / **`~PID` (searched, a profile EXISTS and was REJECTED)**. Optionally `wt` (WikiTree), `anc` (Ancestry), etc. These are EXTERNAL pointers for lookup — **never the identity key** (FS PIDs rot on merges; the vault spans many sources). All optional; an entry with no `fs` is fully valid as long as it has `id` + `generation`.
  - **⚠ `none` AND `~PID` ARE OPPOSITE INSTRUCTIONS, WHICH IS WHY THE FOURTH STATE EXISTS** (deferred_decisions 41, option 2, operator-directed 02 AUG 2026). `none` means nothing is there, so **creating that person on FamilySearch is the correct next action**. `~PID` means something IS there and the vault declined it — a conflicting profile, an unreliable structure, the wrong man — so **creating would push a DUPLICATE onto a shared public tree**. Before the split both wore `none`, and a create-and-attach write-back was proposed on the strength of the bare value and withdrawn only because someone happened to read the entry prose, which said *"FS: none adopted (the FS profile at this position conflicts)"*.
  - **The `~` is the same convention as `~locator` in rule 8**: a thing you have deliberately declined is **RECORDED, not erased**. And **the PID is the point** — a rejection with no identifier cannot be re-checked by anyone, so it decays into an unfalsifiable claim. Write the reason in the entry prose alongside it.
  - **Read this field through `person_store.external_id_state()` / `live_external_id()`, never with a literal `not in ("TBD","none")` test.** A `~`-prefixed PID is a well-formed PID, so a literal screen calls it LIVE and acts on it — that is exactly the bug the helper exists to prevent, and it is pinned with negative controls in `scripts/test_rejected_external_ids.py`. `harvestable_pid()`, the deferred-38 re-check gate, the roster and the profile-review `fs_state` all delegate to it.
- `fs_private_keys` — **living-person FS PIDs (used INSTEAD OF `fs` for living people).** On FamilySearch a *deceased* person has ONE shared PID on the Global tree (that goes in `fs`); a *living* person has NO public PID and instead a **separate private PID in every tree they appear in** (the Global tree and each private Group Tree). So a living person's PIDs are a **single-quoted YAML flow-list, unlabeled** (do NOT create a per-tree key): `fs_private_keys: '[AAAA-AAA, BBBB-BBB]'`. The tree each PID belongs to is **disambiguated at access time** (navigate the tree and resolve), not encoded in the vault — the list is just the set of known private PIDs for that person. A living entry uses `fs_private_keys` and omits `fs` (so `gen_person_index` reports an empty `pid`, correct: no public PID); this also keeps living people out of the `harvest_sources` PID-bearing target set. A PID that turns out stale (e.g. the person was deleted from that Group Tree) can be pruned from the list. Deliberately a flat list, not per-tree keys.
- `parents`, `spouse`, `flags` — Phase 2 edges. **`parents`/`spouse` = single-quoted YAML flow-lists of vault `id`s** (NEVER names/dates/external PIDs), e.g. `parents: '[P-A, P-B]', spouse: '[P-C]'`. **A trailing `?` on an id marks that edge as NOT YET FS-CONFIRMED** (`parents: '[P-A?, P-B?]'`) — regardless of source: GEDCOM-seeded OR vault-authored (hand-derived from the narrative). The `?` is the verification worklist marker: any edge not yet cross-checked against FamilySearch carries a `?` so it counts as unverified rather than silently-done (this is what keeps the prompt-18 metric honest). The FS-walk verification pass drops the `?` per edge as it confirms against FamilySearch, and LEAVES the `?` on FS-GAP edges that are correct but not yet on FS (e.g. a parent who is `fs: none`, or a relative FS hasn't linked). `flags` = `Q##`, `dup`. **Do not hand-author GEDCOM-seedable edges — generate with `scripts/build_edges.py`** (GEDCOM seed → id edges; idempotent upsert/merge; `--apply` writes, default is write-preview); when you DO hand-author an edge from the vault narrative (a person/relative absent from the GEDCOM or from FS), write it WITH a `?` so it enters the verification worklist. Values containing commas/brackets MUST be single-quoted (YAML flow-mapping rule). Phase-2 GEDCOM-seed pass done 25 JUN 2026 (~23% parent coverage); FS-walk verify/fill pass worked 22-23 JUL 2026 (see below).
  - **⚠ THE `?` IS OVERLOADED, AND AN FS-WALK MUST NOT STRIP IT BLINDLY.** As written above, `?` means "not yet FS-confirmed", and the FS-walk is told to drop it on confirmation. But the same mark also gets used to record a **scholarly hedge** — an edge that FamilySearch *does* assert and that the best independent authority doubts. Those are opposite situations wearing the same mark, and a mechanical pass would silently delete documented caveats. Expect this on medieval and peerage lines, where an entry may say in so many words that FS links the couple and the `?` reflects the scholarly doubt rather than a missing FS link.
  - **Before dropping any `?`, read the entry.** If the prose gives a source-based reason for doubt, the `?` is a VERDICT and stays no matter what FamilySearch shows.
  - **Three distinct reasons a `?` survives an FS-walk**, all legitimate, none a defect: (a) **FS-GAP** — the edge is right but FamilySearch has not linked it, or a parent is `fs: none`/`TBD` (a common shape: an FS couple that lists only some of their known children, or a child absent from both parents' child lists); (b) **SCHOLARLY HEDGE** — as above; (c) **PRIVACY** — either endpoint is `life_status: living`/`unknown`, which is never web-searched at all. Only a `?` that is none of these is actionable. Report the breakdown, because the honest denominator is much smaller than the raw count — in one measured pass fewer than half the unverified parent edges were FS-checkable at all, the rest being unclearable by construction.
  - **⚠ AN EDGE TOKEN THAT IS NOT ID-SHAPED IS A `MALFORMED_EDGE_REF`, AND UNTIL 31 JUL 2026 IT WAS INVISIBLE** (deferred_decisions 8). The DANGLING check only ever noticed a *well-formed but absent* id; a token that was not id-shaped at all — a typo, or a scripted placeholder — matched no extractor and was counted as **nothing**. `parents: '[NOT_AN_ID]'` reported 0 dangling, 0 structural, a fully green tree. It nearly shipped twice, caught both times only by a hand grep for the placeholder string, and the **write-then-mint-then-wire order is unavoidable for a multi-person batch**, so it would have kept recurring. `build_edges --validate` now splits each edge value into its literal tokens and judges every one against the strict grammar (`P-` + exactly **6** Crockford chars, no I/L/O/U); a failure is **structural**, baseline 0, pinned with negative controls in `scripts/test_build_edges.py`. Note the two regexes are deliberately different: the EXTRACTOR stays loose so the writer can preserve a legacy id it did not mint, and only the JUDGE is strict.
- `adjudicated` — **the far-end ids of `?`-marked edges on THIS entry that have been WALKED AND JUDGED, with the `?` retained deliberately.** Single-quoted YAML flow-list of ids, same shape as `parents`/`spouse`: `adjudicated: '[P-G4C4Z5]'`. Absence = nothing adjudicated. Added 01 AUG 2026 (deferred_decisions 32, operator-directed).
  - **THE PROBLEM IT SOLVES: a `?` means two opposite things and nothing could tell them apart.** "Nobody has checked this" and "somebody checked it and the `?` is CORRECT" (an FS-GAP, a SCHOLARLY HEDGE, or PRIVACY) wear the identical mark, so `session_plan`'s VERIFY builder — which keyed on the mark — re-offered settled work every session. (VERIFY was collapsed into IMPROVE on 02 AUG 2026; the builder is now the IMPROVE **defect** pool, and deferred 39 records why keying a lane on this mark was the deeper mistake.) Measured on the reference vault: of 135 `?` edges only **35 were FS-checkable at all**, and **5 of those had already been judged**; two more carried hedges written in ordinary prose that no pattern matches. That last group is why the marker has to live in the DATA: a builder cannot read a paragraph.
  - **AND IT IS WHAT MAKES THAT WORK COUNTABLE.** The lane target is a floor in PEOPLE (operator, 01 AUG 2026: at least 1.5% of the vault per draw, the same in every lane), and `1006-research-iterations` requires a disposition to REMOVE the person from the pool — *"prose alone is not a disposition"*. So adjudicating an edge and correctly keeping its `?` left the row in the pool for ever and **could never count toward the floor**, however much work it took. Writing the id here is what closes that.
  - **⚠ WHY NOT A THIRD TOKEN STATE (`P-XXXXXX?!`), WHICH IS THE OBVIOUS DESIGN.** `build_edges.edge_value` REGENERATES every edge token as `pid + ("" if verified else "?")`. Any suffix beyond the bare `?` is therefore **silently destroyed by the next `build_edges --apply`** — data loss with no error and no gate. `upsert_edges` splices `parents:`/`spouse:` *"WITHOUT disturbing any other field"*, so a sibling key survives by construction. Both halves are pinned in `scripts/test_adjudicated_edges.py`.
  - **Consumers.** `session_plan.py` subtracts adjudicated edges from the IMPROVE **defect** draw (was VERIFY); `--include-adjudicated` brings them back for an audit pass. `build_edges --validate` reports **`ADJUDICATED_STALE`** (advisory, baseline 0) — an id listed here that the entry no longer marks `?`, which happens when the edge is later cleared and the note is left behind. **A stale entry HIDES a real candidate**, which is the one failure mode this key can introduce.
  - ⭐ **`adjudicated_why` RECORDS *WHY*, AND THE REASON IS WHAT DECIDES WHETHER THE JUDGEMENT CAN EVER GO STALE** (deferred 38, 02 AUG 2026). Values: **`fs-gap`** / **`hedge`** / **`contradicted`** / **`privacy`**. Without it nothing can tell a permanent stop from an unread article, and `build_edges --validate` reports **`ADJUDICATED_UNEXPLAINED`** (advisory) for an `adjudicated` with no reason — 12 of 47 at the time it was added.
  - **ONLY `fs-gap` WITH A LIVE FS PID AT THE FAR END IS EVER RE-OFFERED, and the measurement is why.** A blanket expiry clock was proposed and rejected on the numbers: across 47 adjudications a clock helps **seven**. A **hedge** expires when the named resolver is READ and a **contradiction** when the sources are adjudicated — both EVENTS a clock cannot detect, and both already tracked as `Open_Questions`. Of the 24 `fs-gap` rows only 7 end at a person with a real PID; the other 28 end at `fs: none`/`TBD`, where re-checking means a **full existence probe with identifier rejection** (an FS tree search never returns zero) — i.e. re-running the expensive work the adjudication exists to record. Those 7 are re-offered as a labelled **RE-CHECK** row ranked LAST, spaced by the existing offer cooldown; **no new clock and no date key were added.**
  - ⭐ **`no-second-parent` IS A FIFTH REASON, AND IT DESCRIBES AN ABSENCE RATHER THAN AN EDGE** (deferred 50, operator-directed 04 AUG 2026). It says: *this entry names ONE parent and that is CORRECT* — a natural child, an unnamed mistress, a mother the record never gives. It is the declaration that retires a row from the `HALF_WIRED_PARENT` worklist.
    - ⚠ **It stands ALONE, with NO `adjudicated` list, and it must.** The other four reasons explain why a `?` edge survived, so they pair with a far-end id. **An absent parent has no far-end id** — that is the whole point — so writing one would be a lie, and would trip `ADJUDICATED_STALE`. A bare `adjudicated_why` with no `adjudicated` is valid only for this value.
    - ⚠⚠ **THE KEY IS THEREFORE MULTI-VALUED, AND WRITING IT AS A BARE COMMA LIST IS A SILENT-DATA-LOSS TRAP.** Measured at adoption: **14 of the 109 half-wired rows already carried an `adjudicated_why`** (`fs-gap`, `hedge`, `contradicted`) with a real `adjudicated` beside it, so a scalar could not hold both and overwriting one would switch off that row's re-check. But `adjudicated_why: fs-gap, no-second-parent` is **invalid** — the meta block is a YAML flow-mapping, so a comma'd value MUST be single-quoted — and the reader that consumed this key was `adjudicated_why:\s*([a-z\-]+)`, which **does not match a leading quote at all**: the row would have parsed as having NO reason while the entry advertised one. Same shape as the `P-XXXXXX?!` suffix that `adjudicated` was designed to avoid.
    - **So both forms are legal and a conforming reader takes BOTH**: the bare scalar `adjudicated_why: fs-gap` (what all 46 existing rows use, not migrated) and the single-quoted list `adjudicated_why: '[fs-gap, no-second-parent]'`. **Read it with `person_store.adjudicated_why_values()`, never with a regex** — one home for the grammar, and `build_edges --validate` and `session_plan.lane_defects` both go through it so the gate and the lane cannot disagree. Unrecognised tokens are dropped, so a typo cannot invent a reason. Pinned with negative controls in `scripts/test_adjudicated_why.py`.
    - ⛔ **Declare it only from a RECORD or a named authority, never from the graph.** The triage that produced this value found a mechanical scan proposing a father's SPOUSE as the missing mother — on **Robert FitzRoy**, natural son of Henry I, where the spouse offered was Henry's queen. Charlemagne had four wives and Hildegard was the second; **any rule that closes a parent edge from a spouse edge picks the wrong woman whenever there was a remarriage.**
  - **Write it only for an edge you have READ and judged.** The seeding pass found an entry whose note said its *maiden surname* was unconfirmed — not a verdict on its parent edge — and marking it would have suppressed genuine work. The prose must say the edge was walked and the `?` kept on purpose.

- `fs_probed` / `route` — **"FamilySearch was checked and is EMPTY, and the records are actually over THERE."** `fs_probed` is an ISO date (`2026-08-03`); `route` is a short slug naming where the evidence lives — a registered host id (`metryki`, `jri`, `geshergalicia`, `antenati`) or an archive slug where the route is in-person (`como-diocesan`, `aquila-diocesan`, `as-sondrio`). Both optional, both meaningful alone. Added 07 AUG 2026 (operator-directed; [[Open_Questions]] Q157 + `deferred_decisions` 51).
  - ⭐⭐ **THE PRIMITIVE THAT WAS MISSING.** The vault could say *"this person cannot be sourced"* (`structural_gap`) and *"no profile exists"* (`fs: none`). It could NOT say **"this person CAN be sourced, just not here"** — so six people whose records demonstrably exist (four died AFTER civil registration began; one lived 1876-1937; one is Galician, a different regime entirely) had nowhere to go but an opaque `pids` enumeration in `structural_gap` rule 3, which is the enumeration pattern the operator ruled against on 05 AUG 2026 in favour of stating the CRITERION.
  - ⭐⭐ **AND `structural_gap` NEVER RETIRED ANYBODY — measured 07 AUG 2026.** It moves a person from `SOURCE_GAP` into `BOOK_SOURCED` or `UNCITED`, and **both are live ROTATE arms**. Their hit rates are **0.17 and 0.15** against **0.43-0.48** for every other arm, and they are **355 of the 1,386 rotation pool (26%)**. The vault was declaring "FamilySearch will never have this person" and then polling FamilySearch for them, ~1 poll in 4. Two rows were re-polled in a single sitting for exactly this reason.
  - ⚠ **`fs_probed` IS NOT `fs: none`.** `fs: none` says no PROFILE exists. `fs_probed` says the attached-source set was read and holds **NO RECORDS** — a positive read at the `entityref` endpoint, which is a stronger statement than a failed render. A person may hold a live PID and `fs_probed` on the same day.
  - ⭐⭐ **"EMPTY" MEANS NO *RECORDS*, NOT NO *ATTACHMENTS* (operator ruling 07 AUG 2026, `deferred_decisions` 52).** An attachment that is a **book, a memorial, a user tree, a reference work or a legacy NFS stub** is not a record (rule 8 limbs (c), (d), (e), and the reference-work class), so a profile carrying twenty of them and zero record ARKs **is empty for this purpose and earns `fs_probed`**.
    - **The literal reading was measured and rejected because it excludes the population the key exists for.** One session polled 63 rows and hit the shape three times in twenty: an 11th-century king at **29 attachments / 0 records** (a memorial index entry and a foreign 20th-century US vital-record index), a 13th-century noblewoman at **19 / 0** (two memorial entries for someone dead in 1248, plus 17 books), and a 10th-century Irish king at **5 / 0** (five copies of one legacy tree stub). Under "no attachments" none of the three could ever be declared, and the vault would go on polling FamilySearch for people it had already concluded FamilySearch will never document — which is the exact waste `structural_gap` failed to stop.
    - ⚠ **THE COST, AND IT IS REAL: THE KEY NOW DEPENDS ON A CLASSIFICATION, NOT ON A COUNT.** A raw attachment count cannot be got wrong; "does this profile hold a record" can. So a `fs_probed` written under this rule **is only as good as the title screening behind it** — screen with `harvest_sources.is_book_collection` / `is_memorial_collection` / `is_obituary_collection` / `reference_work_limb`, never by eye, and ⛔ **never by treating the unrecognised residual as records** (that is the residual-bucket error, and it inflates hardest on exactly these deep rows).
    - ⭐ **Say in the entry prose WHAT was read**, not merely that a probe happened — "29 attachments, 2 ARKs, one Find a Grave and one foreign 1980 Kentucky index" is auditable; "probed, empty" is not. The date says *when*; only the prose says *on what basis*, and this ruling makes the basis the part that can be wrong.
    - **The unambiguous case still exists and is worth keeping as a control:** a live PID with genuinely **zero attachments** (a Gen-6 collateral row on a Polish line) qualifies under either reading, so it is the row to test a future change against.
  - ⭐⭐ **AND "NO RECORDS" MEANS NO RECORDS *OF THIS PERSON* — a record that documents SOMEBODY ELSE does not block the declaration (operator ruling 12 AUG 2026, `deferred_decisions` 65).** The 07 AUG list above names books, memorials, user trees, reference works and NFS stubs. It does **not** name a **limb-(g) or limb-(h) record** — a child's or sibling's record, which *is* a genuine record with a real ARK and simply documents a different person. That gap left a whole population undeclarable.
    - **The case that raised it:** a Gen-6 row whose profile carried five attachments — four ARK-less user sources (limb (d), worth nothing) and **one genuine civil-registration ARK whose citation reads "Entry for [two other people], 1931", thirty-eight years after her own 1893 death**. Nothing there documented her, and her own death act was not attached.
    - ⭐ **THE RULING IS THE ONLY ONE COHERENT WITH LIMB (g).** The ARK census **already refuses to credit** these records to the person they merely name — that is what limb (g) *is*. A `fs_probed` that counted them as blocking would have the vault saying, of the same ARK, "this does not document you" for the census and "this documents you" for the declaration. **Measured at the ruling: 57 of 176 zero-record rows holding a live PID carry evidence of this shape** — roughly a third of the population the key exists for.
    - ⚠⚠ **THE PRICE IS A SECOND CLASSIFICATION, ON TOP OF THE ONE THE 07 AUG RULING ALREADY ADDED.** That ruling made the key depend on "is this attachment a record"; this one adds "and is it a record **of this person**". Both can be got wrong where a count cannot. **So the documentation requirement is part of the ruling, not advice:** the entry prose must **name each excluded record and say why** — *"5 attachments: 4 ARK-less user sources; 1 civil-registration ARK for two other people, 38 years after her death"* is auditable, and **"probed, kin records only" is not**. A `fs_probed` written under this limb without that sentence is not conformant.
    - ⚠ **Screen the ownership the same way limb (g) is screened — by the EVENT and the PARTIES in the citation, never by the ARK shape.** The `citation` field carries the collection title, the ARK and the event descriptor together, so grouping by event is free at probe time and expensive afterwards.
    - ⛔ **This does NOT re-open Spec 05, and it credits nobody.** The person still has zero records and stays `SOURCE_GAP`/`UNCITED`; the ruling decides only whether the FamilySearch **route** may be recorded as read.
  - ⚠ **THE DATE IS THE POINT.** An undated negative is treated as expired on sight, so the row returns every rotation for ever — the defect that put two rows back in the EXISTENCE_PROBE arm in one sitting with nothing to learn — a 9th-century woman whose only relative is also `fs: none`, and a toddler who died in 1863 in a comune with no FS coverage. **Do not write `fs_probed` for a probe you did not perform**; an invented date is worse than no date, because it silences a real worklist row.
  - ⚠ **AN UNRECOGNISED `route` SLUG IS RETURNED, NOT DROPPED — deliberately the OPPOSITE of `adjudicated_why_values`.** That vocabulary is tiny and closed, so swallowing a typo is safe. Routes are open-ended (every archive in the world), so dropping an unknown would make a declaration **silently fail**, which is the exact failure this key exists to remove. Shape is enforced (lowercase slug, 2-40 chars) so prose cannot become a route; a validator may WARN on an unknown slug, but the reader must not swallow it.
  - **Read them with `person_store.fs_probed()` / `person_store.route()`, never by regex** — one home for the grammar, the same rule as `adjudicated_why_values` and `banked_parents_host`. Both are UNMODELED keys, so `_record_to_meta` preserves them and a narrative⇄file conversion round-trips them. Write with `person_store.set_meta_key`. Pinned with negative controls in `scripts/test_route_declaration.py`.
  - ✅ **WIRED INTO THE BUILDERS 07 AUG 2026.** `profile_review` now retires a **BOOK_SOURCED** or **UNCITED** row that carries a `route`: for those two arms the poll is *"is the non-FS route NAMED?"*, so a declared row has answered it and leaves the eligible pool. Constant `ROUTE_RETIRING_ARMS`; pinned with negative controls in `scripts/test_profile_review.py`.
    - **The filter lives in `allocate()`, NOT in `build_candidates()`**, so the arm's `pool` keeps reporting its true size while `eligible` shrinks, and the draw prints a **`rtrd`** column plus a per-arm `retired_by_route`. Retiring by dropping candidates would make the arm appear to shrink and leave nobody able to see how many rows were settled.
    - ⚠ **RETIREMENT IS PERMANENT FOR THOSE ARMS AND HAS NO COOLDOWN** — `route` is a standing declaration about where the evidence IS, not a dated negative. If the route is later worked, the person's CATEGORY changes and they re-enter the rotation through a different arm on their own.
    - ⛔ **`fs_probed` DELIBERATELY DOES NOT RETIRE ANYTHING.** It is a DATED point-in-time reading, which is cooldown-shaped rather than retirement-shaped; treating it as permanent would let a stale probe silence a row for ever. It is carried onto the candidate for display only, and that exclusion is pinned by a test so it is not "fixed" by accident.
    - ⭐⭐ **A TERMINUS IS NOT A MISSING ROUTE. THE TWO ARE ORTHOGONAL, AND CONFUSING THEM COSTS A WHOLE ARM** (measured 07 AUG 2026, `deferred_decisions` 53). A **terminus** is about **ANCESTRY** — the line goes no further up. A **route** is about **DOCUMENTATION** — where the evidence for *this person* lives. A person can be exhaustively documented and still be a dead end, and on medieval lines most are: the clearest case is an apex row whose terminus statement is **itself sourced to Medlands**, the same work being both the route to the man and the authority that his parentage is unknown.
      - **Measured across the class: of 262 `BOOK_SOURCED` rows, ZERO are termini in the route sense.** All 262 cite apparatus — necessarily, since `BOOK_SOURCED` *is* "0 ARKs and cites scholarly apparatus", so that figure is a positive control rather than a finding. Of the 29 whose prose carries terminus language, **22 are about ancestry or depth, 6 were false matches on a log FILENAME containing "terminus"**, and 1 was a bullet written that same day asserting the class existed.
      - ⛔ **So do NOT withhold a `route` because an entry says "terminus", "ceiling" or "brick wall".** Ask only: *does a named work document this person?* For a `BOOK_SOURCED` row the answer is yes by construction — the category is assigned by finding that citation.
      - ✅ **CONSEQUENCE, TAKEN 07 AUG 2026 (operator-directed): the whole `BOOK_SOURCED` arm was declared in one pass** — a route derived mechanically for every row from the apparatus it already cites, since the census reads that same citation to assign the category. The arm now stands at **pool 262 / eligible 0** and is complete. ⚠ **This is a legitimate exception to "never bulk-declare", and the reason it is legitimate is that the REASON was not invented**: each slug restates a citation already in the entry. A bulk declaration whose reason has to be supplied by the declarer is still forbidden.
      - ⚠ **Derive from the MOST SPECIFIC work cited, not the broadest.** Cawley/Medlands is a catch-all that a majority of medieval entries cite in passing, so ordering it first swallows rows whose real resolver is a named chronicle (Flodoard, Regino, the *Primary Chronicle*) or a targeted reference (*Complete Peerage*, ODNB, the Henry Project, a Visitation). Put the specific works ahead of it in the mapping.
      - ⚠ **AN ARM THAT IS FULLY DECLARED IS "FLOOR UNMET" FOR A DIFFERENT REASON THAN A COLD ONE, AND THE REPORT MUST SAY WHICH.** `profile_review`'s floor-unmet line used to assert *"every candidate in that arm is inside its cooldown"* for every unmet arm; once an arm could be permanently declared that became false, and a settled arm reported as a cold one sends the next reader hunting a rotation bug that does not exist. The cause is now computed per arm and pinned in both directions.

- `edges_audited` — **the ISO date on which this entry's UNMARKED edges were walked and CONFIRMED.** Scalar (`edges_audited: 2026-08-09`); absence = never audited. Added 09 AUG 2026 (`deferred_decisions` 60, option 1, operator-directed).
  - **WHY IT EXISTS: the AUDIT tier could record a FAILED audit and not a successful one.** IMPROVE's `audit` tier selects people whose parent/spouse edges carry NO mark, and its instruction is *"confirm it from the CHILD's page, and if it cannot be confirmed give it a `?`"*. The failure branch has a home in the data; **"it WAS confirmed" had none.** The edge stays unmarked — correctly, it is not a defect — but **unmarked is the tier's own selection criterion**, so a confirmed row is drawn again for ever. Measured at adoption: one draw offered seven rows, all seven were walked against FamilySearch and **all seven matched PID for PID** (junk-PID control 404s, so the sweep was calibrated), and not one could be retired. **The exact loop `adjudicated` was created to stop for `?` edges (deferred 32), reappearing one state to the left.**
  - ⛔ **`adjudicated` CANNOT be reused for it.** That key is defined against a `?` edge, and `build_edges --validate` reports `ADJUDICATED_STALE` for an id listed there that the entry no longer marks `?`. Writing it on a confirmed *unmarked* edge would trip that gate on purpose — and a stale entry **HIDES a real candidate**, the one failure mode that key can introduce.
  - ⚠⚠ **THIS IS THE FOURTH DATED KEY AND THEY MUST NOT BE UNIFIED.** Four questions, four different powers: **`route`** says WHERE the evidence is and RETIRES two ROTATE arms permanently; **`fs_probed`** says the attached sources were read and hold no records, and SUPPRESSES an IMPROVE SOURCE_GAP row while retiring nothing in ROTATE; **`fs_absent`** says no FS profile exists at all, feeds the EXISTENCE cooldown and suppresses nothing; **`edges_audited`** says the unmarked EDGES are right, and suppresses the IMPROVE AUDIT tier and nothing else. A row may legitimately carry all four.
  - ⚠⚠ **THE KNOWN HAZARD, NAMED RATHER THAN FIXED: IT DATES AN ENTRY, NOT AN EDGE SET.** Wire a NEW unmarked edge onto an audited row and the row stays suppressed while that edge is never examined. Detecting it needs the edge set stored beside the date, which is the composite-token shape this vault rejected for `adjudicated` (`P-XXXXXX?!`, silently destroyed by the next `build_edges --apply`). **So: re-stamp the date whenever you wire a new edge onto an audited row.**
  - **Read it with `person_store.edges_audited()`, never a regex** — one home for the grammar, same rule as `adjudicated_why_values` and `banked_parents_host`; a non-date value reads as absent, so a `yes`/`confirmed` cannot silence a row. **Write it with `person_store.set_meta_key`.** The pool test is shared by the lane and its own settled-count (`session_plan._edge_audit_qualifies`), so the two cannot disagree about who is in the pool, and the count of retired rows is **PRINTED** by the plan — a pool that shrinks silently reads as a lane running dry. `build_edges --validate` reports **`EDGES_AUDITED_STALE`** (advisory, baseline 0) when no unmarked edge is left. Pinned with negative controls in `scripts/test_edges_audited.py`.
  - ⛔ **Do not write a date for an audit you did not perform**, and **say in the entry prose what was compared against what** — a confirmation with no named comparison decays into an unfalsifiable claim, exactly as a `~PID` rejection without the PID does.

- `banked_parents` — **the host on which this person's parents were LOCATED and deliberately NOT WIRED.** Scalar, one of `fs` / `wt` / `anc`; absence = nothing banked. Added 04 AUG 2026 (operator-directed).
  - **WHY IT EXISTS, and it is a measured hole, not a tidiness.** An EXPAND draw that finds a frontier row's parents named on FamilySearch correctly declines to wire them — **an FS couple is a TREE ASSERTION, not a source**, and wiring it grows the vault on somebody else's conclusion. The row is then DECLARED, so `extension_frontier` counts it CLOSED and **EXPAND never offers it again** — while the work is real, located and cheap (find one record naming the parents, then wire with a `?`). Measured at adoption: **11 rows, 7 from session #138 and 4 from #139, holding ~22 parent PIDs, none of those parents in the vault**, growing 7 → 11 in two sittings with nothing drawing it. **The same shape as the FS write-back queue: found work with no lane.**
  - **It is a drawable IMPROVE sub-population** — `session_plan.lane_banked()` feeds the DEFECT pool as the `banked` tier, ranked **below `edge`** (a `?` edge is a claim the tree has already adopted) and **above `audit`** (a banked pair is the most specific work in the pool: the parents are named, dated and PID'd). Its disposition is the defect unit, `--verified`.
  - ⚠ **SELECTED FROM THE DATA, NEVER FROM THE DECLARATION PROSE.** The obvious detector is a grep for the declaration wording, and this vault has already ruled against exactly that: rule 8 limb (g) considered making a bullet NAME load-bearing and **did not take it** — "it would make bullet TEXT a failure surface, where a typo silently starts counting". A prose scan also **double-counts**, because `route_digest` blockquotes entry text at the head of every lineage file: the first count taken while designing this read **27 declarations where the truth was 11**, the identical trap the `? edge` grep documents. Read it with **`person_store.banked_parents_host()`**, the one home for the grammar.
  - ⚠ **A SCALAR, NOT A LIST OF PIDs.** The lane needs to SELECT the row; the researcher needs the PIDs, and those are already in the entry's frontier declaration where they are read. Storing them twice creates a second copy to drift. The value is the HOST so the key generalises past FamilySearch without a grammar change.
  - **The exit test is the `parents` EDGE, not the key** — a wired row is never offered even if the key is left behind. That residue is reported as **`BANKED_STALE`** by `build_edges --validate` (advisory, baseline 0): prune the key when you wire the edge.
  - ⭐⭐ **WIRING A BANKED PAIR MOVES THREE COUNTS THE "WRONG" WAY AT ONCE, AND ALL THREE ARE HONEST.** The row gains a `parents` edge, so it leaves the frontier population entirely (**DECLARED −1**); its two parents arrive parentless (**SILENT +2**); they arrive at 0 own records, because a record naming the parents documents the CHILD and is limb (g) `Named-in`, off the census (**SOURCE_GAP +2**); and both new edges are wired unverified (**+2 `?` tokens**). On the 11-row backlog measured at adoption — each naming exactly 2 parents, none already in the vault — draining it fully would read **DECLARED 311 → 300, SILENT 244 → 266, SOURCE_GAP 167 → up to 189, `?` 88 → 110**. ⭐ SILENT 266 is *exactly* where it stood before the EXPAND iteration that created the backlog, which is the clearest possible statement that this is circulation, not loss.
  - ⚠ **`1006-research-iterations` carries the guard, and it is PER-EFFECT, NOT PER-LANE.** It named EXPAND alone until 04 AUG 2026, because until then only EXPAND minted parents. Now IMPROVE does too, so **a lane whose own metric is SOURCE_GAP routinely pushes SILENT up** — and under the standing rule that a non-zero gate is a REGRESSION rather than a backlog, an unexplained rise reads as damage and gets investigated at real cost. ⛔ **Do NOT pre-declare the minted parents to hold SILENT flat**: that is "never bulk-declare to reach 0", and a declaration inherits the correctness of its REASON. ⚠ It is also a **cross-lane effect the bandit does not model** — an IMPROVE draw scoring a legitimate hit inflates EXPAND's backlog. The lanes are a small economy, not independent arms.
  - ⚠ **Safe as an UNMODELED key, and that was verified rather than assumed.** `_record_to_meta` preserves "any UNMODELED keys the original block carried", the file backend's frontmatter write is likewise surgical, and `upsert_edges` splices `parents:`/`spouse:` without disturbing siblings — the same three guarantees that make `adjudicated` safe, and the reason the `P-XXXXXX?!` token design was rejected for it. Pinned, including the `upsert_edges` survival case, in `scripts/test_banked_parents.py`. **Bank it with `person_store.set_meta_key`, never by splicing text.**
  - ⭐⭐ **THERE ARE NO "EFFORT" STOPS. A FRONTIER DECLARATION IS ABOUT ANCESTRY, NEVER ABOUT WORK NOT YET DONE** (operator ruling, 07 AUG 2026). A **DECLARED** row means the line goes no further up *on some authority*. It does **not** mean nobody has got round to it. Those are opposite states, and the vault had been recording both in the same field:
    - a **TERMINUS** is about **ANCESTRY** — no cited authority carries the line further (Rollo, whose parentage Cawley calls uncertain; Rurik, reconstructed solely from the 12th-c *Primary Chronicle*).
    - a **STOP** is about **EFFORT** — the work is simply undone. **That is a research to-do, which is exactly what SILENT is for.**
    - ⚠ It is the same orthogonality as deferred 53 (a terminus is not a missing route), one axis over: **a terminus is not a to-do either.**
  - **CONSEQUENCE, TAKEN 07 AUG 2026:** `extension_frontier.DECLARED_RE` no longer matches `NOT WORKED` / `not yet worked` / `deliberate stop` / `NOT EXTENDED` / `do NOT adopt|extend|wire`. **Measured: 39 of 327 declared rows rested on that language ALONE and became SILENT** (SILENT 238 → 277, DECLARED 328 → 289, total parentless unchanged at 566 — pure reclassification, nothing found or lost). Pinned with negative controls in `scripts/test_frontier_declaration.py`.
  - ⛔ **AND IT REVERSES THE OLD COST ARGUMENT, WHICH WAS WRITTEN INTO THAT FILE.** The comment used to reason that *"a false DECLARED is cheaper than a false SILENT"*. It is not. A false SILENT merely nags; **a false DECLARED removes a real row from the EXPAND pool permanently and silently, and nothing ever re-examines it.** Two were minted by accident in a single sitting (deferred 55) — one by a bullet reading *"Bank, do not wire from the tree"*, a statement about METHOD that closed a frontier row.
  - ⚠ **THE RESIDUAL HAZARD IS NAMED RATHER THAN FIXED.** The free-text ancestry phrases still match, and *"her parentage is unknown"* is written both about a **closed** question and about an **open** one — no regex separates those. **The explicit `FRONTIER DECLARATION <date>` marker is the only unambiguous form; prefer it.** If a stop is real, say which authority carries it.
  - **PEDIGREE COLLAPSE IS DECLARED, NOT RENUMBERED** (deferred_decisions 16, settled 31 JUL 2026). When a vault descends from one couple by two paths of different length, the shorter path fixes the descendant's `generation` and the longer fixes the ancestor's, so `parent != child gen + 1` on the edge between them **while every edge is correct**. The settled reading: **`generation` is a PATH label, not a global depth.** Do not renumber a branch to make the advisory tidy — the cascade reaches far past the rows you meant to fix. Declare the affected edges in the vault's `.autoresearch.json` `known_gen_collapse` (`{child, parent, note}`, read via `vault_config.get_known_gen_collapse`), and annotate all three entries involved so nobody "corrects" it later. `build_edges --validate` then reports them as **`GEN_COLLAPSE` (expected)** and leaves **`PARENT-GEN MISMATCH` meaning UNEXPLAINED**, which is the whole point: before the split the count silently mixed known collapse with real generation bugs and neither could be read. **Never bulk-declare rows to drive the count to 0** — that recreates the blindness.

  - **A LABELLED CONJECTURE DOES NOT CARRY THE LINE** (operator ruling 18 SEP 2026). **Originating case:** the mother of a 10th-century queen, drawn repeatedly by EXPAND. The contemporary sources name her only as the queen's mother (one adds an ethnic origin); a 20th-century reference compendium supplies a named parental couple; the relied-on authority (Cawley, Medlands) reports that couple as "presumably a guess based on" the ethnic phrase, notes the chronology is "not ideal", and floats a bracketed alternative. Under the TERMINUS test above ("no cited authority carries the line further") the row could not be declared, because the compendium does carry it; and it should not be wired either, because the vault's own authority calls the only filiation a guess. Leaving it SILENT meant EXPAND would redraw it every few sittings to the same end. The operator chose a narrow exception over hedge-wiring: hedge-wiring would have attached an entire royal ancestry on the strength of one ethnic phrase. The three conditions are deliberately conjunctive, and the "explicit label" condition is what keeps ordinary scholarly disagreement (a hedge) out of it.

### The bold-name HEADER also has a grammar

The `- meta:` block above is machine-grade. The **header beside it was not** — it was
free prose a parser had to guess at, eight dialects accumulated, and the guessing
wrote 25 wrong dates into this vault before an audit caught them. The corrective is
at the WRITE end. **`header_audit.py --changed-only` runs in the vault pre-commit
hook and BLOCKS any header this commit writes or edits** (the ~750-entry legacy
backlog stays advisory until the Spec 04 migration).

```
**[Name]** (<field>; <field>; …)   [free prose after the paren]
```

**The rule constrains the DATE SLOT, not the sentence:** a `b.`/`bapt.`/`chr.`/`d.`
field carries a GEDCOM 7 `DateValue` or the literal `unknown`; the place follows the
date behind a comma; no parenthesis inside the date slot; and no vital field is
required when the meta block carries no `born`/`died`. **The five write-time rules,
with worked examples and the defect each one prevents, are
[workflows/header-grammar.md](workflows/header-grammar.md) §"Writing a header by
hand" — read it before hand-authoring a header.**

**Everything else in the header stays free prose — deliberately, including when it
contains a year.** `Gen 35`, `a weaver`, `alive 1852` (a floruit), `atto 534`, an
editorial aside: all legal and all unread, because a conforming reader only looks
inside a declared date slot. That is the entire point. Do NOT "helpfully" convert a
floruit or a document number into a vital field — those exact values are what the
old positional guessing turned into births.

Copy-paste shape: [vault-template/templates/person_narrative.md](vault-template/templates/person_narrative.md).
Full grammar, rationale and the migration runbook:
[workflows/header-grammar.md](workflows/header-grammar.md).

### Dates (`born` / `died` / `born_phrase` / `died_phrase`)

Dates are a **record field**, not prose
recovered by regex. The value grammar is the [GEDCOM 7 `DateValue`](https://gedcom.io/specifications/FamilySearchGEDCOMv7.html),
which exists precisely for genealogical dates; a bare ISO `YYYY-MM-DD` is also accepted
on read. Validate one value with `python3 scripts/gdate.py '~1750'`. **The full
production list — plain year through `ABT`/`EST`/`CAL`, bounds, spans, non-Gregorian
calendars and epochs, each with when to reach for it — is
[workflows/structured-dates.md](workflows/structured-dates.md) §"Writing a date by
hand".**

Values are single-quoted in the meta flow-mapping:

```
- meta: {id: P-XXXXXX, …, generation: 8, fs: XXXX-XXX, born: '3 SEP 1780', died: 'BET 1816 AND 13 FEB 1823'}
```

Four rules, each of which exists because breaking it caused a real defect:

1. **Omit the key when the date is unknown.** Absence = unknown, the same convention
   `evidence_tier` uses. Never store `unknown` / `Deceased` / `?` as a *value*.
2. **Places stay OUT of the date value.** The header keeps `date, place` for humans.
   `prose_audit` takes the PLACE from the header and the YEAR from the field; deriving
   a place from a date field is a category error that produced a live false positive.
3. **`EST`, not `ABT`, for a declarant-age-derived year.** That puts this vault's
   "declarant-age estimates are ESTIMATES, not facts" rule *in the data* instead of in
   a prose caveat.
   - ⭐⭐ **THE DISCRIMINATOR IS "CALCULATED FROM OTHER DATA", NOT "HOW VAGUE THE INPUT WAS"**
     (operator supplied the GEDCOM 7 definitions, 07 AUG 2026). Verbatim: **`ABT x`** = *exact
     date unknown, but near x*; **`CAL x`** = *x is calculated from other data*; **`EST x`** =
     *exact date unknown, but near x; **and** x is calculated from other data*. So **EST is
     literally ABT + CAL**, and the test is a single question: **was `x` DERIVED?**

     | the value was… | approximate | derived from other data | use |
     |---|---|---|---|
     | a rough guess, nothing computed | ✔ | ✘ | **`ABT`** |
     | computed, and you believe the result is exact | ✘ | ✔ | **`CAL`** |
     | computed, result still approximate | ✔ | ✔ | **`EST`** |

   - ⛔ **DO NOT reason "the input was itself approximate, so ABT and EST are both defensible."**
     That argument was made in this vault about a Gen-14 row whose entry says *"approximately 21
     years old"* at a dated event, and it is **wrong**: (event year − stated age) is a
     calculation whatever the precision of the age, so the row is `EST`. **The vagueness of the
     input is what separates `EST` from `CAL`, not what excuses `ABT`.**
   - ⚠ **`CAL` is the value this vault most likely under-uses.** A birth date computed *exactly*
     — from a death date plus an age given in years, months and days, say — is `CAL`, not `EST`,
     because nothing about it is approximate. No gate can see the difference.
   - ⚠ **NOTHING WILL EVER FLAG A WRONG ONE.** `ABT`, `EST` and `CAL` all normalise to the same
     comparable year, so `DATE_DRIFT` and every other date gate are blind to the distinction.
     It is correct only if it is written correctly the first time.
4. **Old Style / New Style dual dates use BOTH keys, and the DATE takes the NEW STYLE
   (later) year** — GEDCOM 7 Appendix A §6.2's own worked example. Taking the earlier
   year is the intuitive choice and it is wrong; it silently backdates every
   January-to-March event by a year.

```
- meta: {id: P-XXXXXX, …, born: 'JULIAN 30 JAN 1649', born_phrase: '30 January 1648/49'}
```

The header parenthetical is unchanged and stays human-authored — it carries what a
structured field cannot (`near Weymouth, MA`, `killed King Philip's War`,
`christened 3 SEP 1676`). The two are kept honest by the advisory **`DATE_DRIFT`**
metric, which compares their YEARS (integrity rule 7).

Full runbook, including the migrator and the residue worklist:
[workflows/structured-dates.md](workflows/structured-dates.md).

**Cross-model field-map** (the narrative `- meta:` block ⇄ the `file` model's [person.md](vault-template/templates/person.md) YAML frontmatter — the two are mechanically inter-convertible via `scripts/convert_person_model.py`):

| upstream frontmatter field | v3 meta key | notes |
|---|---|---|
| `evidence_tier: strong_signal\|moderate_signal\|speculative` | `evidence_tier` (same values) | identical |
| `profile_status: stub\|partial\|complete` | `profile_status` (same values) | identical |
| `life_status: living\|deceased\|unknown` | `life_status` (same values) | identical |
| `name` (frontmatter) | bold-name header (display) | name is the header, not a meta field |
| — (no upstream field) | the bold-name header's **vitals paren** | has its OWN grammar: a `b.`/`d.` field carries a GEDCOM 7 `DateValue`, the place follows a comma, everything else stays free prose. Gated at write time by `header_audit.py --changed-only` |
| `born` / `died` (`YYYY-MM-DD`) | `born` / `died` (GEDCOM 7 `DateValue`) + the header parenthetical | **BOTH, with defined roles.** The premise still holds — `ABT`, `bef.`, OS/NS `1603/04` don't fit ISO — but they DO fit GEDCOM 7, which was designed for them. Machine value in the meta field (authoritative), human display in the header, drift gated by `DATE_DRIFT`. See **Dates** below |
| — (no upstream field) | `born_phrase` / `died_phrase` | the GEDCOM 7 `PHRASE` escape hatch: free text for what the grammar cannot express (`30 January 1648/49`) |
| `sources:` list | `- **FS-attached sources**` bullet + ARKs | different shape, same purpose |
| `family` / `type: person` / `created` / `tags` | (omitted) | redundant inline / file-level |
| — (no upstream field) | `id` | vault primary key; upstream identity = the person *file's* name |
| — (no upstream field) | `fs` / `wt` / `anc` | upstream has no external-id field; this fills that gap |
| — (no upstream field) | `fs_private_keys` | living-person per-tree private FS PIDs (flow-list, replaces `fs` for living people) |
| — (no upstream field) | `generation` | upstream uses tree indentation + shard ranges |

**Files stay sorted by generation.** Keep the `### Generation N` headings and the ordering. Entries within a file are ordered by `generation` ascending (Gen 1 first); entries with no `generation` sort to the END. `generation` is the machine truth AND the sort key — they must agree.

**Collateral stub entries.** Thin collateral kin (a sibling/aunt/cousin worth only an external id + a one-line relationship, not a full sourced write-up) live in a dedicated `## Collateral stub entries (migrated from Person_Index)` section at the END of their lineage file, gen-sorted (`gen: ?` last). Each is a terse bold-name entry + meta block carrying the relationship-to-anchor note. Living people stay terse (approximate year only, no exact DOB).

**Size exception (operator ruling, 09 AUG 2026)** — the same shape the Origins essay already has: when a lineage file crosses the shard threshold **and the stub section is the bulk of it**, the stubs move to a `Family_Tree_<Region>_Stubs.md` companion and a `— MOVED` pointer stays behind. The stub section is a natural cut because it is a distinct content ROLE (terse kin, no sourced write-up), so the split needs no judgement about which ancestors belong together. ⚠ **Check the share before cutting on it**: the ruling case ran **49% of a 49,800-token file in one section**, and both halves landed under threshold in a single move; a stub section that is 6% of its file is not the reason that file is oversized and splitting it achieves nothing. (A `_Collateral` file that is *predominantly* stubs — 85-91% on two lineages here — is already this shape and needs no further split.) ⚠ Moving entries is a FILE change only: the generated roster groups by file, so re-run `route_digest.py --apply` and `log_backlinks.py --apply` afterwards and **diff the census by row — it must not move**. On the ruling case: 33 entries changed file, 0 ark counts and 0 categories changed, canonical count unchanged at 1,433.

Rules:
- **Every new person entry MUST get a `- meta:` flow-mapping with at least `id` + `generation`** (`evidence_tier`/`profile_status`/`life_status`/`fs` strongly recommended). **Mint the id with `python3 scripts/mint_ids.py --apply`** (it seeds any meta block lacking one, in either grammar). **Do NOT write an id by hand.**
  - **⚠ THIS LINE USED TO SAY "...or write `id` by hand using a fresh `P-xxxxxx` not already present in the vault", AND THAT IS WHERE 15 MALFORMED IDS CAME FROM (corrected 26 JUL 2026).** It offered a hand-authoring path, gave the format as a loose `P-xxxxxx` with the Crockford charset not restated, and flatly contradicted the `id` field spec above ("NEVER reused or **hand-edited**"). A session following *this* line — the one in the add-a-person workflow — naturally invented readable **mnemonic** ids — initials + death year, so a person with initials A.B.C. who died in 1258 gets `P-ABC258`. Most such ids conform to the charset by luck; 15 contained `L` or `O`, one was five characters, and **nothing checked**, because `--integrity` verified that an id EXISTS and is UNIQUE but never its SHAPE.
  - It surfaced only when a consumer built an id regex from the spec and silently stranded those 15 entries. Two fixes landed with this wording change: an advisory **`ID_GRAMMAR`** check in `gen_person_index --integrity`, and the rule that **a consumer reads ids through the `person_store` seam, never by regex**.
  - **A mnemonic id is not a defect in itself** — it is unique and it works, and roughly 10% of this vault's ids are quietly mnemonic. The defect is a SECOND, undeclared id grammar that no tool enforces. One minter, one grammar, one gate.
- **External ids (FS/WT/ANC) live in the meta block, never in the header.** Keep cross-reference PIDs (parents/spouse/child) out of the bold-name header (header carries only the entry's own external id in the display parenthetical, if any) — cross-refs go in a body bullet now, and in `parents:`/`spouse:` (`id` edges) in Phase 2.
- **Do NOT strip, reorder, or renumber meta blocks; never reuse an `id`.** They are the source of truth for the generated roster and the edge graph.
- There is **no separate person index**. An earlier design kept a `Person_Index.md` table alongside the narratives and a family of audit scripts to police drift between the two; both were retired once the narrative + its meta block became the single record. The one narrative-native HARD gate is `gen_person_index.py --integrity` (unique `id` + complete meta), and the gen-sorted roster the index used to provide is generated on demand.

## Vault Integrity Rules

When adding or modifying person entries in any Family_Tree file:

1. **Single-generation headings only.** Every `### Generation N:` heading must use a single number, never a range. If a section would span multiple generations, split it into separate headings grouped by lineage (e.g., `### Generation 12: Smith / Jones (Anytown, County)`).

2. **Assign a generation number to every person.** Generation counts from the subject (Gen 1). Before adding a person, trace the shortest path from Gen 1 to determine their generation. Do not guess from the section they "feel like" they belong in.

3. **No duplicate person entries.** Before adding a person, grep the target Family_Tree file for their name. If they already exist, merge new information (FS PIDs, children lists, source details) into the existing entry. Never create a second entry in a different section.

4. **Every new person entry gets a `- meta:` flow-mapping in the same commit (this replaces the retired "update Person_Index" rule).** A person added to a Family_Tree file must carry a `- meta: {…}` block as its first body bullet with at least `id` + `generation` (`evidence_tier`/`profile_status`/`life_status`/`fs` recommended). Mint the `id` mechanically with `python3 scripts/mint_ids.py --apply`. There is no second store to keep in sync — the narrative + its meta block IS the record. The gen-sorted roster regenerates on demand (`gen_person_index.py --write`).

5. **Verify before committing.** The checks and their commands are the `person-entry` and `audit-gates` skills; the pre-commit hook enforces the HARD ones (`gen_person_index --integrity` must report 0). The one check no gate performs, so do it by hand: **grep the target file for each new person's name before adding them**, and merge into the existing entry if found.

6. **Header lines carry ONLY the entry's own FS PID — no cross-reference PIDs in the bold-name header.** Do not put another person's PID (spouse / parent / child / sibling) on the same line as the bold name. Cross-reference PIDs belong in a **body bullet** (e.g., `- Married Mary Smith (FS: XXXX-XXX)`), never the header. Rationale: scripted source-bullet insertion anchors each bullet on the header's PID, so a foreign PID there causes mis-attribution — a real incident attached bullets to the wrong people, and to living relatives, because headers inlined "father John Smith XXXX-XXX"-style cross-refs. Gated by `header_xref_audit.py` (advisory). Do NOT add new violations; burn the pre-existing backlog down incrementally when editing a file for other reasons.
   - **Identity is the meta `id:`, never a name/date/external PID.** A malformed bold name is fine — entries are detected by their `- meta:` line, so a bad name can no longer make an entry invisible or duplicate it.

7. **Prose summaries must stay in sync with canonical entries — and so must the header/meta date pairing, and the header must match the header GRAMMAR.**
   - **Dates live in TWO places with different jobs**: the `- meta:` `born`/`died` FIELD is the machine value and is AUTHORITATIVE; the header parenthetical is the human display, carrying what a structured field cannot (`near Weymouth, MA`, `killed King Philip's War`). Change one, change the other in the same commit. `DATE_DRIFT` compares their YEARS, not their strings — they may differ in wording, never in fact. **BLOCKING**; `--no-strict-dates` overrides for one run. The same applies to derived prose: intro paragraphs, "Lineage interconnections", society walks and similar paraphrase the canonical entry, so when the entry changes they change in the same commit.
   - Run `python3 scripts/prose_audit.py` after editing any person's vitals, parents, spouse, generation, or PID; fix every ERROR-level issue. **Verify against the canonical entry BEFORE writing new prose** — in every drift bug this has caught (a spouse mix-up, a name typo, a generation miscount, a stale `d. ?`), the entry was right and the prose was wrong.
   - Relationship descriptors ("paternal grandmother X", "great-great-grandfather Y") are especially error-prone. Generations count from the anchor (Gen 1; your vault's anchor set is declared in its `.autoresearch.json`, and named in your local instance file if you keep one) — Gen 2 = parents, Gen 3 = grandparents, Gen 4 = great-grandparents, Gen 5 = 2nd-great, Gen 6 = 3rd-great. **The rule: for Gen N ≥ 4 the person is the (N − 3)th great-grandparent**, so Gen 14 = 11th great-grandparent. When phrasing "Generation N (her X generation)", confirm the arithmetic: subject + offset = N. *(Corrected 25 JUL 2026: this line read "Gen 6 = great-great-grandparents", which skips Gen 5 and is off by one — it understated every deep relationship by a generation. Stating the (N − 3) rule rather than an enumeration is what stops it recurring.)*
   - Session logs in `vault/logs/` are EXCLUDED from prose_audit by design — they're write-once historical research notes documenting what was known at the time, not living summaries.

8. **Source-coverage invariant.** Each PID-bearing narrative entry should cite the primary-source records (census, vital records, immigration, naturalization, etc.) that document that person. Sources are documented in the entry's **`- **Sources**`** bullet using the Spec 03 (`multi-anchor-multi-repo`) **record / host:locator grammar**: one sub-bullet per RECORD (the primary source), each carrying one or more `host:locator` pairs, e.g. `- 1910 US Census, Manhattan — fs:1:1:XXXX-XXX` or `- 1847 birth atto — antenati:ark:/12657/an_…, fs:3:1:YYYY-ZZZZ` (one record, several hosts). `host` is a short id from the **`hosts` registry** (`vault_config.DEFAULTS["hosts"]`, extended per vault via `.autoresearch.json` `hosts`) — **read it with `python3 scripts/vault_config.py <vault>` rather than trusting a list written here; an enumeration in prose is exactly what went stale.** ⚠ **REGISTERING A HOST IS THE WHOLE JOB, and since 02 AUG 2026 it actually works**: `harvest_sources.EMITTED_HOST_IDS` now DERIVES from the registry, where it used to be a hard-coded literal that disagreed with it in both directions (`anc`/`wt` counted while unregistered; anything newly registered counted for nothing, so deferred-17's "register the host" remedy was a no-op). Adding a host is now a config edit, no code change. A host may set `short` when its emitted prefix differs from its key (only `familysearch` → `fs`). ⚠ **A locator token is a NON-SPACE run**, so write `tna:C1/548/65` and `nycdoris:D-B-1921-0002748`, never with spaces. The locator keeps its namespace (`1:1:` indexed, `3:1:` image, `ark:/12657/…`). **The coverage metric counts distinct RECORDS, not locator tokens** — a census cited on FS + Ancestry is ONE record with two locators. `scripts/harvest_sources.py` reports records + a per-host locator breakdown and is backward-compatible: the **legacy flat `- **FS-attached sources**: 1:1:…, 3:1:…` form is still parsed during the transition** (an un-migrated entry counts one record per locator, identical to before), and `scripts/migrate_sources.py` (dry-run default, `--apply`, idempotent; approach b — auto-merges persona/household + index/image pairs, flags the rest for a later Phase B) converts files to the `**Sources**` form. Write NEW bullets in the `**Sources**` grammar.
   - **What to harvest (policy adopted 02 JUN 2026): independent PRIMARY records only.** INCLUDE: (a) FS-indexed record ARKs (`ark:/61903/1:1:...`); (a2) **FS image/browse-record ARKs (`ark:/61903/3:1:...`)** — the "View the original document" register-IMAGE links, which are the primary source for browse-only collections. **Some browse-only civil-registration (Stato Civile / Tribunale) registers attach as `3:1:` image ARKs, NOT `1:1:` indexed records** — the `1:1:`-only harvest reads these as false "0 ARKs" (e.g. one profile carried 13 `3:1:` register atti the old harvest ignored). Capture and cite `3:1:` ARKs the same as `1:1:`. ⚠⚠ **BUT A `3:1:` ARK IS NOT NECESSARILY A REGISTER IMAGE, AND THIS PARAGRAPH SAID OTHERWISE FOR FOURTEEN MONTHS (corrected 03 AUG 2026, deferred_decisions 48).** FamilySearch also serves **digitised published BOOKS** as `3:1:` image ARKs. Measured on one entry: of three "record ARKs" credited to a Gen-13 ancestor, **two were books** — Torrey's *New England Marriages Prior to 1700* (a compiled abstract index) and a printed *Genealogical history of Deer Isle families* — and the third was a Find a Grave memorial, so her true record count was **zero, not three**. **The locator FORM cannot distinguish a register leaf from a book page; only the COLLECTION TITLE can.** So: read the title before crediting a `3:1:`, and screen it with `harvest_sources.is_book_collection(title)` (limb (c) below) exactly as you would screen for a memorial with `is_memorial_collection`; (b) external archive image links in a source's "**Web Page (Link to the Record)**" field that point to a primary register — Antenati (`ark:/12657/...`), metryki.genealodzy.pl, szukajwarchiwach (the genuinely-valuable primary sources for Italian/Polish lines, which the `1:1:`-only harvest used to miss). EXCLUDE: (c) published-book / journal citations (GSMD Silver Books, Great Migration, NEHGR, TAG articles, archive.org / americanancestors.org / Google Books) — these are real but bibliographic; cite the important ones in narrative **prose** with page numbers, and note their count in the bullet (e.g., "+ 2 TAG/Silver-Book citations, no record ARK"), do NOT fabricate ARKs for them. ⚠⚠ **AND THIS CLASS NOW HAS ONE HOME, BECAUSE IT HAD NONE AND (e) DID** (03 AUG 2026, deferred_decisions 48): call **`harvest_sources.is_book_collection(title)`**; do not judge by eye and do not restate the brands in a prompt. **Books reach the census wearing record-shaped locators from BOTH hosts** — Ancestry sells *Colonial Families of the USA*, *Mayflower Births and Deaths*, *The Great Migration* and *Millennium File* as collections with `anc:<coll>:<rec>` ids, and FamilySearch serves digitised books as `3:1:` image ARKs (see (a2)). On ONE 21-row draw this credited **twelve entries with records that are not records**, two of them classified `WELL_SOURCED` on zero and one own-life record. ⚠ **The list is a FLOOR, never a total**, and it is the NET, not the fix: every one of those twelve was a **bare locator with no record description**, so the actual remedy is the name-the-record rule below, which stands at ~4% adoption. ⚠ A positive means "this is the excluded CLASS", not "this is worthless" — limb (b) scholarly apparatus is often the best evidence a deep entry has, and is deliberately kept off the ARK metric so coverage cannot inflate on bibliography.
     - ⭐⭐ **A PRINTED TRANSCRIPTION OF A PRIMARY RECORD SERIES IS A *RECORD*, NOT A BOOK (operator ruling 09 AUG 2026, deferred 64).** Printed town **Vital Records** (the NEHGS volumes), county **Deeds**, **County Court** records, **Probate Records** and **Wills Abstracts** COUNT. **The line is TRANSCRIPTION vs NARRATIVE, not print vs film.** A town history, a *"Pioneers of …"* volume and a compiled descendants genealogy are analysis ABOUT people and stay in limb (c); a published edition OF a register is the register.
     - **The ruling turns on a parity the metric already contained and could not defend:** the FILM IMAGES of a town register count; an **FS INDEX entry is a VOLUNTEER's transcription** of that register and counts; the NEHGS printed volume is an **EDITOR's** transcription of the same register and did not. The identical record counted or not by **which transcription you happened to read** — an artifact of ACCESS ROUTE, not of evidence quality.
     - ⛔ **AND SCREENING THE CLASS WOULD HAVE BROKEN THE OTHER HALF OF THE CENSUS.** Measured 09 AUG 2026: of 23 entries whose Sources bullet names a printed record series, only **8** cite apparatus `SCHOLARLY_CITATION_RE` recognises — so screening the other **15** would have moved them to **`UNCITED`** ("nobody has cited anything") about entries cited to the best evidence that exists. ⚠ **Any future move of this class must widen `is_book_collection` AND `SCHOLARLY_CITATION_RE` in the same commit**; `scripts/test_printed_record_series.py` pins the dependency.
     - ⚠ **The fail direction here is DESTRUCTIVE** — a false positive REMOVES a real record — so the marker list stays narrow and deliberately under-catches. A bare `history of` marker was considered and NOT taken, and a bare `monthly` marker would have screened Quaker **Monthly Meeting** minutes, which are primary records; (d) user-tree citations (RootsFinder, copied Ancestry/WikiTree/Geni trees) — NOT independent evidence (they copy each other and often copy this vault), and excluded by the prompt-05 independence guard; **(e) MEMORIAL AND HEADSTONE INDEXES — the test is the ARTIFACT, not the brand and not the class (operator ruling 01 AUG 2026, superseding the class-ban of deferred_decisions 31 and the Find a Grave ban of 18).** THREE tiers, because the population is not homogeneous and a single rule mis-handles two thirds of it:
     1. ⭐⭐ **A PHOTOGRAPHED STONE WHOSE IMAGE YOU HAVE SEEN IS A PRIMARY SOURCE AND IT COUNTS — no matter which index carries it (operator ruling 07 AUG 2026, superseding the "off the ARK coverage metric" treatment below).** Find a Grave, BillionGraves, JOWBR, a military-monument database: **the HOST is irrelevant.** The stone is a physical artifact commissioned at the time of the burial, which is exactly the Tier 1 test in [reference/source-hierarchy.md](reference/source-hierarchy.md) — created at or near the event. It is evidence of the death date, the burial place, the family grouping, plot adjacency, and inscriptions a structured index drops (a Hebrew patronymic, a regiment, a society name). Cite it as a RECORD in the `- **Sources**` bullet with the memorial id as its locator, and say in the description that the photograph was read and when.
        - ⚠ **"A picture of" is the whole condition.** The ruling covers the ARTIFACT, and an image-less memorial page is not one — see tier 2, which is unchanged.
        - ⚠ **Never sufficient ALONE for a BIRTH date** — a stone's age-at-death is third-hand and wrong constantly. It is primary for the burial and for what is carved on it, not for everything it asserts.
        - ⚠ **The `- **Burial evidence**` bullet is NOT retired.** It remains the right home for a stone you have read but whose subject is a RELATIVE, and for tier-3 monuments (below), both of which stay off the metric.
     2. **A memorial page with NO image is a contributor's assertion** and is worth exactly what (d) is worth: nothing. Negate it (`~fs:1:1:…`) so the exclusion is recorded without being credited.
     3. ⭐ **A modern commemorative monument is a SECONDARY source — the same class as an obituary (operator ruling 07 AUG 2026), even when photographed.** A marker erected long after the death is compiled from tradition, not witnessed: it documents the COMMEMORATION, not the event, and it is Tier 2 in [reference/source-hierarchy.md](reference/source-hierarchy.md). **So a photograph does NOT promote it to tier 1** — the age of the marker relative to the death is what decides, not the existence of an image. Record it off the metric in a `- **Burial evidence**` bullet saying plainly that the marker is post-hoc. ⚠ **This is the carve-out that keeps deep generations honest**: on 07 AUG 2026 six medieval rows (Roger de Clare d.1173, Richard de Clare d.1217, Maud de Saint-Hilaire, Aoife of Leinster, Igor of Kiev, Bethóc) each had a single credited ARK that was a memorial for someone dead 800+ years; all six correctly read **0 records and BOOK_SOURCED**. Original wording, still true: **memorialisation, not evidence.** This is where the original concern actually lived: the entries that raised it had deaths in 1527, BEF 1540 and 1580, where no stone survives to photograph. The 17th-century New England cluster is the live trap — Howland, Alden, Tilley, Samson all carry markers erected 150+ years after the fact, which testify to a TRADITION rather than to the event.
   - **WHY THE CLASS BAN WAS WRONG.** Measured 01 AUG 2026: **90 entries** cite a memorial index, not the 21 the 30 JUL text-scan floor suggested, and the mass of them died **after 1800** with real extant stones. More decisively, this vault's single best origin breakthrough came from burial evidence — a Gen-5 ancestor's town of origin identified from a landsmanshaft society plot, and his father identified from the Hebrew patronymic on the matzeva, corroborated by **JOWBR**, which is *itself* a contributor-built burial index the vault trusts throughout. Banning one brand while citing another of the same class was not a principled line.
   - **WHAT STAYS OUT OF THE ARK COVERAGE CENSUS — and as of 07 AUG 2026 this is TIER-SCOPED, not blanket.** A **tier-1 photographed contemporary stone COUNTS** (above). **Tier 2** (image-less) and **tier 3** (post-hoc monument) stay out, and so do obituaries under limb (f). The metric counts independent PRIMARY records; folding *post-mortem compiled* artifacts into it is where the deep-generation inflation came from, and that reasoning bites the post-hoc monument exactly, while a stone cut for the burial is not a post-mortem compilation at all. Everything off the metric still credits the BIOGRAPHY: `bio_completeness.py` carries a **`burial`** facet.
   - ⭐⭐ **TIER 1 VS TIER 2 *IS* DETECTABLE ON AN FS-HOSTED MEMORIAL: the `Find a Grave Index` record carries a `Photograph Included` field, `Y` or `N` (measured 10 AUG 2026, correcting the paragraph that follows).** So the tier-2 screen — "is this a photographed stone or a bare contributor assertion?" — is **mechanical**, one record at a time, without opening Find a Grave at all. Validated in BOTH directions on four rows: two `Y` (one cross-checked against the photo assets on the memorial page itself) and two `N` (one of them a memorial a session had already negated BY HAND under this limb, months earlier — the field agreed with the human judgement).
     - ⚠ **IT SEPARATES TIER 2 ONLY.** The flag says the MEMORIAL has a photograph, not that the photograph shows a CONTEMPORARY stone. **A photographed modern commemorative marker still reads `Y`**, so tier 1 vs tier 3 remains a judgement about the marker's age relative to the death — unchanged, and still not mechanical.
     - ⚠⚠ **IT IS A `Find a Grave Index` FIELD, NOT A GENERAL FS-MEMORIAL FIELD. A `BillionGraves Index` record carries NO such field at all** (measured 10 AUG 2026 — a row probed three times and read as "timed out" was in fact a BillionGraves record where the field can never appear). **BillionGraves rows still require the memorial itself to be opened.** Check the collection title before trusting a missing flag: absence of the field is a COLLECTION fact, not a verdict about the grave.
     - ⚠ **THE FIELD IS CLIENT-RENDERED, AND A RAW FETCH SILENTLY LIES.** Fetching the ark URL returns the SPA shell with no field at all: tried across nine arks, it reported "field absent" for every one, **including two that demonstrably carry `Y`**. A batch check must read the RENDERED page or pull `fields` from the search API. A sweep built on raw HTML would conclude that no memorial anywhere has a photograph, and would look perfectly consistent while doing it.
     - **The older claim, now falsified, is preserved for the record:** *"TIER 1 VS TIER 2 CANNOT BE DETECTED FROM AN ARK. Telling a photographed stone from a bare assertion requires opening the memorial … Do not expect a counter to enforce it."* That was true of the ARK **token**, which is what it was reasoning about; it was not true of the RECORD the token points at. ⭐ **The lesson generalises past memorials: before concluding that a distinction needs human judgement, read the record's own fields.** (The older wording is preserved for the record:) A Find a Grave memorial is a **modern, crowd-created page**, not a contemporary record of the event, so it is nearer to (d) than to anything this metric counts — and it fell through both existing exclusions because it is an FS-indexed collection with a real `1:1:` ARK and is not a *tree*. It was found standing in as the ONLY "record" for people who died in **1527**, **BEF 1540** and **1580**, i.e. inflating coverage precisely in the deep generations the metric was designed to be strict about. Rationale: the coverage metric must reflect independent primary records, not inflate on copied trees.
   - ⭐⭐ **(f) A PERSON'S OWN OBITUARY COUNTS AS ONE RECORD, FOR THE DEATH — operator ruling 15 DEC 2026, REVERSING the 07 AUG 2026 exclusion that follows.** Raised during a newspaper-subscription trial, when printed notices were being read at the image for the first time rather than as index rows. Three things made the exclusion untenable:
     - **The same argument as the 16 SEP 2026 limb (g) reversal**, "a dated record with their name on it". A death notice is printed within days of the death and placed by the family through the funeral home; for the fact, date, place and burial of the death it is as close to the event as a certificate.
     - **It was sometimes the better witness.** One obituary put a man's death at a named hospital in another state on the Friday before publication, where the death index gave a date two days later and a different state's ZIP. The index was the vault's only source.
     - **The exclusion blocked edges, not just counts.** A woman's own obituary named "a son" whose mother edge had been banked for want of a record, and the exclusion left the edge unwired with her name in print twice.
     - **And what kept it narrow:** the same sitting measured how unreliable everything else in an obituary is. Printed ages were off by one to four years against birth records in four of about a dozen notices read; two survivor lists omitted a living sibling and two children of a second marriage; one boy's forename was spelled two ways in two papers on the same day. Hence the limits in the rule: the death only, one record per death, a `?` edge but never its removal, and never `complete` on an obituary alone.
     - **Measured before adoption** by simulating the rule on a scratch copy of the vault: 83 candidate entries, of which a sample read about one in five as a relative's obituary mislabelled as the person's own, so about 65-75 real gains; 6 rows left SOURCE_GAP and 9 reached WELL_SOURCED; nearly all were collateral who died after 1970. Parent edges the rule would newly allow: one banked edge, and about eight parentless in-laws whose obituaries name parents not yet in the vault. The migration was done entry by entry, never by pattern, for the reason the one-in-five figure gives.
   - ⛔⛔ **(f) OBITUARIES ARE SECONDARY SOURCES AND DO NOT COUNT — operator ruling 07 AUG 2026, REVERSING the 01 AUG 2026 ruling below.** ⚠ **SUPERSEDED 15 DEC 2026 (above).** An obituary is a published account *compiled after* the death, usually from family report — which is the Tier 2 definition in [reference/source-hierarchy.md](reference/source-hierarchy.md), where this framework has listed "newspaper articles (obituaries...)" under **Secondary** all along. **Limb (f) as written below contradicted the framework's own source hierarchy for six days.** Obituaries are still RECORDED and still valuable — for 20th-century collateral an obituary is often the richest thing naming a person — but they go in a labelled off-metric bullet with `~`-negated locators, the same shape as `Named-in` and `Burial evidence`, and they never move the ARK count. ⚠ The two working notes below still apply: an obituary is ONE item however many personas FS mints, and a relative's obituary is limb (g)/(h) as well. **The superseded 01 AUG text follows for the record:**
     - *(SUPERSEDED 07 AUG 2026)* **OBITUARIES COUNT AS RECORDS — operator ruling 01 AUG 2026 (deferred_decisions 27(c)).** Newspaper obituaries (GenealogyBank Historical Newspaper Obituaries and similar) AND modern obituary indexes ("United States, Obituary Records, 2014-2023") are **INCLUDED** in the coverage census. An obituary is a published account of a death naming family members — nearer a newspaper record than a crowd-built memorial page, and for 20th-century collateral it is often the only thing documenting a person at all. **This does NOT relax (e):** Find a Grave stays excluded, because a memorial page is created by a contributor rather than published as an account of the event. Two working notes: an obituary is ONE record however many index personas FS attaches (cite them as one record with several locators), and when the obituary's subject is a RELATIVE, say so in the record description — it may attest only that this person predeceased that date.
     - ⛔⛔ **AMENDED 06 AUG 2026 (operator ruling, Q209) — A RELATIVE'S OBITUARY IS OFF THE METRIC. LIMBS (g)/(h) WIN.** The note above said to DESCRIBE such an obituary; it was written before (g) and (h) existed, and once they did, a son's obituary naming his late father satisfied both "an obituary, which counts" and "a child's record naming a parent, which does not". **It counts for the person whose death it reports and for nobody else.** Negate the rest with `~` and file them the way (g)/(h) are filed.
     - **THE SCALE, measured before the ruling** (335 people with a live FS PID and a dated death): **116 obituary attachments postdate their own subject's death, across 39 people — 12%**, median gap **40 years**, maximum 73. ⭐ **The mechanism was confirmed, not inferred**: one family obituary names several relatives, FS mints a PERSONA per name, and each is attached to that relative. Three married couples carried **identical obituary sets while having died ten and twenty years apart**, which is impossible unless the obituaries belong to neither.
     - ⚠ **The vault-side effect is much smaller than the FS-side count**, and saying so is part of the finding: of the 116, only **90 carried a locator** and only **57 were cited unnegated**. Negating all 57 removed 57 records from 32 people but moved **ONE person** between categories, because these are 20th-century lives with many other records and `WELL_SOURCED` is 4+. **The over-credit is in the RECORD COUNTS, not the category census.**
     - ⭐ **The class list has ONE home: `harvest_sources.is_obituary_collection(title)`**, with `obituary_postdates_death(title, event_year, died_year)` for the second half of the test. Call them; do not restate the brands in a prompt and do not judge by eye. ⚠ **A positive is a SCREEN, not a verdict** — *"GenealogyBank Obituaries, Births, and Marriages"* also carries births and marriages, so a title match can over-flag (never under-flag). ⚠ **A missing year is UNKNOWN**, judged neither way, the same guard `is_structural` applies to an undated person.
   - **ENCYCLOPEDIAS, WIKIS AND REFERENCE WEBSITES ARE A CLASS THIS RULE DID NOT NAME, AND THEY SPLIT ACROSS (c) AND (d)** (operator ruling 05 AUG 2026, Q182). FamilySearch attaches Wikipedia, Quora, Encyclopaedia Britannica, BritRoyals, the International Genealogical Index and the "Directory of Royal Genealogical Data" as *sources*, and on deep British rows they are the MAJORITY. **They match no book keyword and no tree keyword, so a title classifier files them as RECORDS** — which is exactly what happened: **"27 records" was reported for HENRY I, a man dead in 1135**, before the titles were read (48 attachments, ~10 of this class, **0** records; Roger le Bigod 28 / 3 / **0**).
     - **Limb (d) — WIKIPEDIA, QUORA, BRITROYALS and the like.** Tertiary, **user-editable**, no fixed citation: worth what a copied tree is worth, which is nothing. Negate with `~`. ⛔ **A deep entry must never reach `profile_status: complete` on Wikipedia.**
     - **Limb (c) — BRITANNICA, the IGI, named encyclopaedias.** Edited and citable, so bibliographic rather than worthless: off the ARK metric, and may stand beside real apparatus the way a book does.
     - **The class list has ONE home: `harvest_sources.reference_work_limb(title)`** (`is_reference_work` for the boolean), the same precedent as `is_book_collection` and `is_memorial_collection`. Call it; **do not restate the brands in a prompt and do not judge by eye.** ⚠ There is no bare `igi` marker and there must not be — `igi` is a substring of *original*, *digital* and *digitized*, which appear in a large share of real record-collection titles.
   - **⚠ A `~` PREFIX MARKS A LOCATOR THAT IS DELIBERATELY NOT EVIDENCE, AND THE CENSUS SKIPS IT** (deferred_decisions 28, implemented 01 AUG 2026). Write `~fs:1:1:XXXX-XXX` to record an excluded or refuted locator without crediting it. This exists because documenting an exclusion used to create one: a "NOT COUNTED — Find a Grave, policy (e)" bullet naming the ARK moved that person from SOURCE_GAP to LOW_COVERAGE, crediting her with the two sources the bullet existed to exclude. The vault had a syntax for "this locator is evidence" and none for "this locator exists and is deliberately NOT evidence". Suppression happens before any pattern runs (`harvest_sources.strip_negated_locators`), so every counter inherits it; an unmarked locator on the same line still counts. Tests + positive controls in `scripts/test_negated_locators.py`. **Use it for (d) and (e) exclusions, for a detached or superseded ARK, and for a locator you are recording pending an identity check.**
   - **⚠ (e) IS DECIDABLE AT HARVEST TIME AND NOT AFTERWARDS, AND THE ASYMMETRY IS THE GRAMMAR BELOW** (deferred_decisions 33, option 1, operator-directed 02 AUG 2026). A bare `fs:1:1:QVKJ-YZTW` **already in the vault** does not say which collection it belongs to, so no text analysis can tell a Find a Grave ARK from a parish register ARK; determining the true retrospective figure needs every ARK resolved against FamilySearch, and that pass is deferred. Measured 30 JUL 2026: a scan for "Find a Grave" in entry text finds **21 records across 15 entries**, which is a FLOOR, not the number — the case that raised the issue is cited bare and is invisible to it.
     - **At the MOMENT OF HARVEST it is mechanical.** With Detail View on, each source row renders its full citation, **collection title included**, and session #128 used exactly that to identify and negate 12 memorial locators in the same pass that read the records. So a conformant harvest **can never introduce a NEW one**: the backlog is made static while it is burnt down.
     - **The class list has ONE home: `harvest_sources.is_memorial_collection(title)`.** Call it; do not restate the brands in a prompt or judge them by eye. JOWBR is deliberately allowlisted — it is itself a contributor-built burial index that this vault cites throughout, and banning one brand while trusting another of the same class was not a principled line.
     - **It decides the CLASS, not the TIER.** The three-tier ruling above (photographed stone / image-less assertion / modern monument) needs the memorial OPENED, so no function can apply it. A positive means "this is the excluded class" — a photographed stone still earns a `- **Burial evidence**` bullet off the ARK metric.
     - **And it is the SAME string as the record description**, which the census reports at ~4% adoption. Writing the description and applying (e) are one action, not two, and both are free here and expensive later.
     - So: **do not cite a Find a Grave or BillionGraves entry as a record**, and when one is already cited bare, remove it as you meet it (or negate it with `~`, per the rule above). The retrospective count corrects as conformance rises rather than in one pass.
   - **NAME THE RECORD IN THE SUB-BULLET. THIS IS THE GRAMMAR SPEC 03 ALREADY REQUIRES, AND IT IS 4% ADOPTED.** Measured 30 JUL 2026 across the reference vault: **290 of 7,159 Sources sub-bullets (4.1%) carry a record description**; the other **6,869 are a bare locator**. That single gap is why (e) cannot be counted, why a route could masquerade as evidence (item 19), and why an archival reference had nowhere to live (item 17). Write `- 1910 US Census, Manhattan — fs:1:1:XXXX-XXX`, not `- fs:1:1:XXXX-XXX`. A locator says *where*; only the description says *what*, and a census that cannot say what it is counting cannot be audited.
   - **⚠ Detail View MUST be ON before extracting.** The `ark:/61903/1:1:` hrefs (and the "Web Page (Link to the Record)" external links) only enter the DOM when the Sources-tab Detail View toggle is on. Harvesting with it off yields a FALSE "0 ARKs / book-citations-only" read. After a fresh navigate the SPA usually needs a second JS call to render the list. Early "0 ARK" bullets may be wrong (two England-parish profiles were corrected from a stale "0 ARK" read to 7/9 real parish ARKs once Detail View was on).
   - **⚠ THE SOURCES TAB SHOWS ONLY WHAT IS ALREADY ATTACHED. IT CANNOT TELL YOU WHETHER ANYTHING IS LEFT TO FIND, AND FOR SEVEN MONTHS THAT WAS THE ONLY FS SURFACE THIS METHOD READ (added 30 JUL 2026).** FamilySearch's **Research Help** card carries the complementary half — **unattached record hints**, **possible duplicates**, **data-quality problems**, and the **prior not-a-match decisions** the dup-merge rule tells you to honour. No session had ever seen it, and nothing looked broken: **under browser automation `document.hidden === true`** (the driven tab is backgrounded), so FS never mounts that component and `main` renders 8 empty slots where it belongs. Read it by **fetching the page's own endpoints** instead — same-origin, credentialed, and independent of whether the card renders. **The four endpoints, their JSON shapes, and the calibration are in [prompts/1003-fs-source-harvest.md](prompts/1003-fs-source-harvest.md) (migrated there 05 AUG 2026).** Two constraints stay HERE because they are policy, not procedure:
     - **A HINT IS A CANDIDATE, NOT A RECORD.** FS matches on name/date/place, so evaluate it on **identifiers** before citing, exactly as for any other same-name hazard; a `confidence: 5` / `score: 0.98` is not evidence. Cite it only once it survives that check, and mark it as a hint until an image or index page is actually read.
     - **Attaching a hint on FS is a WRITE to a shared public tree — operator-gated**, like every other outward mutation. Reading is free; queue the attach.
   - **The Recipe-S harvest MECHANICS, the `harvest_sources.py` CLI (categories, filters, accepted ARK notations) and the per-region yield calibration live in [prompts/1003-fs-source-harvest.md](prompts/1003-fs-source-harvest.md)** (migrated 05 AUG 2026 — that prompt already owned the work; this rule keeps the include/exclude POLICY). The categories it reports are **SOURCE_GAP** (0 ARKs), **LOW_COVERAGE** (1-3), **WELL_SOURCED** (4+), and the SessionStart banner prints them every session.
   - When adding a new FS PID + narrative entry: the source-coverage harvest should follow within the same session if practical, OR be queued as a target for a future Recipe-S round. SOURCE_GAP entries from `harvest_sources.py` output are the canonical Recipe-S priority list.
   - **A BOLD NAME AT LINE START IS AN ENTRY HEADER. Anywhere else on the line it is prose, and that is now enforced by position, not by guesswork** (spec/entry-boundary, 23 JUL 2026). Two consequences when writing a narrative: (a) it is perfectly safe to bold an archive, a record series or a relative mid-sentence — "filmed by the **Archivio di Stato di X (Stato Civile)** series" — because a mid-line bold span can no longer become an entry boundary; (b) do NOT begin a line with a bold `Words (parenthetical)` span unless it really is a person entry, because that IS the entry grammar. Before the fix a mid-line bold span truncated the entry it sat in and adopted everything below it, commonly the whole `Sources` bullet: 92 people under-credited on the reference vault, three of them reported as having ZERO sources while holding 16, 11 and 3 records. Nothing looked malformed and every other gate stayed green, so the standing gate is `python3 scripts/entry_boundary_audit.py` (HARD `ENTRY_MISATTRIBUTION`, baseline 0, in the vault pre-commit hook: every non-blank line must be owned by the header preceding it at line start, with `SOURCE_MISATTRIBUTION` reported as the subset that lands on a `Sources` bullet). **When it fires, the fault is in the PARSER — do not rewrite the narrative to appease it.**
   - **A CROSS-REFERENCE DOES NOT INHERIT SOURCES. If you record a relative's sources inside someone else's entry, put them on that relative's OWN bullet, with their locators on it** (spec/entry-boundary Spec 05, 23 JUL 2026). The census credits a PID from an entry when the PID is the entry's own (header or `- meta:`), or when a line mentioning it — with its sub-bullets — carries at least one locator. So the inline-collateral convention keeps working exactly as written: `- **FS-attached sources for wife <Name>** (<PID>, inline collateral; …): 1:1:…, 1:1:…`. But a name in a `- Siblings …` / `- Children of …` / `- Parents:` list now credits nothing, because it documents nothing. Before this rule, `max(records)` was taken over every block that MENTIONED a PID: 112 people on the reference vault were credited entirely through a relative, including a child who died in infancy reading as WELL_SOURCED off his adult brother's records, and a correction the operator had already made by hand was silently reverted by a later parser change. **Consequence: SOURCE_GAP is roughly 8x what the vault previously believed** — the old number was not low, it was wrong. Integrity rule 6 bans a foreign PID in a HEADER for the same reason; this is its body-level counterpart.
   - **Cite a locator, never the locator FORM.** The mirror hazard, same file, same silence: writing a bare `host:type:` prefix in prose as a class name ("browse-only registers attach as `fs:3:1:` image ARKs") once matched the locator detector and counted as a RECORD, inventing a source. A locator now only counts with a real id after the prefix, but the writing rule stands on its own — name the form in words, or cite an actual id.
   - ⭐⭐ **MIGRATE OR NEGATE: NEVER LEAVE A BARE ARK IN PROSE (operator decision 14 AUG 2026, [[Open_Questions]] Q211).** A *bare* ARK is a record id with **no `host:` prefix** — `1:1:XXXX-YYYY` rather than `fs:1:1:XXXX-YYYY`. The vault **credits it either way**, so the two spellings differ only in whether a reader, a migrator, or a **negation** can find it. **`~fs:1:1:XXXX-YYYY` does not negate a bare `XXXX-YYYY`** — the `~` must attach to the token AS WRITTEN — and that is the whole problem, because retraction prose names an ARK the way a person talks about it: *"it derived solely from the FS index of the 1857 marriage (ARK XXXX-YYYY, which lists '[a different woman]')"*. **The refuted record goes on counting, inside the sentence refuting it.** Five confirmed instances; two of them (14 AUG) exclude by IDENTITY — *"a **different** [Name] … NOT ours"*, *"REMOVED … NOT this couple"* — so a retraction-word scan cannot find them.
     - **THE FIX IS EITHER, AND WHICH ONE DEPENDS ON WHAT THE PROSE IS DOING:** give the token its host prefix (**migrate**) when it is a real citation, or `~`-prefix it (**negate**) when the prose is refuting, excluding, or merely discussing it. ⛔ **Never delete it** — a deleted locator is indistinguishable from one nobody looked at.
     - ⛔⛔ **BUT THE TWO ARE NOT INTERCHANGEABLE, AND CHOOSING "NEGATE" FOR A TOKEN YOU CITE ELSEWHERE DESTROYS THE CITATION (measured 14 AUG 2026, session #166).** **`~` suppresses a token EVERYWHERE it appears in the entry, not on the line carrying it** — the same rule already recorded as *"one record, two spellings: a token negated once is negated everywhere"*. So when an entry both CITES a record in its `Sources` bullet and MENTIONS the same ARK in prose, the prose mention **must be MIGRATED**, never negated: negating it deletes the real citation. Worked case: a Gen-7 [ANCESTOR]'s 1890 [LOCATION] death act — her ONLY own-life record — cited once in her `Sources` bullet and quoted once in a `PRIMARY SOURCE` line below it. Negating the quotation read **1 → 0**; migrating it read **1**, correctly. ⚠ **This is the ordinary case, not an edge case** — quoting your own best citation in the prose around it is exactly what a well-written entry does.
     - ⭐ **So the decision rule is: is this token cited, un-negated, anywhere else in the same entry? If yes → MIGRATE. If no → apply the migrate/negate test above.** ⚠ **And diff the census BY ROW after either**, because negation is non-monotonic and the direction of travel cannot be predicted.
     - ⭐⭐ **AND THERE IS A THIRD MOVE, BECAUSE MIGRATING A MULTI-LOCATOR RECORD QUOTED IN PART MINTS A PHANTOM (28 NOV 2026, session #262).** **A record is keyed by the SET of locators on its line.** Repeating that whole set in prose dedupes to one record; repeating a **proper subset** produces a line whose set differs, so it is counted as a SECOND record. Measured: an arrival cited as ONE record on three locators (an index ark and the two image pages of a manifest spread), with two of the three quoted in a narrative bullet above it — **WELL_SOURCED/17 → /18**, for a record the entry already had. ⛔ **Migrating is the move that causes it**, which is the nasty part: the bare-ARK gate reads 0 while the census silently inflates.
       - ⭐ **This REFINES the 14 AUG ruling above rather than contradicting it, and the boundary is exact.** That case was a SINGLE-locator record whose prose mention quoted the whole of it: an exact set, so it deduped and migrating read 1, correctly. Re-measured 28 NOV against the owning module's own parser, in every position (prose before the bullet, after it, nested under it) — still 1. The subset case is the one that inflates, and it is now the COMMON shape, because the Spec 03 grammar deliberately puts index, image and second-host locators on ONE record.
       - ⚠ **Markdown backticks are NOT the cause**, which was the first and wrong guess: the Q274 trailing-markup strip handles them, and backticked and plain prose were measured identical. The first diagnosis offered here was "the counter groups by line", which is nearly right and not right enough to write down — the unit is the SET, which is why exact repetition is free.
       - ⭐ **The third move: name the record in words and let the `Sources` bullet hold the locators.** Nothing is lost, which is all the never-delete rule asks — *"a deleted locator is indistinguishable from one nobody looked at"* does not apply when the identical token sits un-negated, described and dated two bullets below. ⚠ Migrate remains correct when the prose is the token's ONLY appearance, or when it repeats a record's whole set. Boundary pinned both ways, with positive controls, in `scripts/test_partial_locator_repetition.py`.
     - ⭐⭐ **THE SCOPE IS THE ENTRY, AND THAT WAS MEASURED IN BOTH DIRECTIONS ON THE SAME DAY — which is what makes cross-referencing a relative's record safe.** *Within* an entry, negating one occurrence suppressed the other (the case above, 1 → 0). *Across* entries it does not reach: a spouse's burial ARK written on a husband's entry was negated there as limb (h), his count fell 2 → 1, **and his wife's own citation of the same ARK was unaffected**. So the correct way to mention a relative's record on someone else's entry is to write it **`~`-negated with its reason** — it stays readable, credits nobody twice, and leaves the relative's own citation intact. ⚠ Writing it un-negated silently credits the wrong person, which is the mistake this paragraph exists to stop, and it is easy to make while WRITING the very bullet that documents the correction.
     - ⛔⛔ **DO NOT BULK-NEGATE, AND THE NUMBER IS WHY.** Measured 10 AUG 2026: **~91% of the population is ordinary evidence somebody never migrated** — a census cited in a sentence, a christening index behind a parentage claim. They are counted and they SHOULD be. A blanket `~` pass would have destroyed **519 real citations**, which is the mirror image of the defect.
     - **Gated by `scripts/bare_ark_audit.py`.** `--changed-only` is **BLOCKING in the vault pre-commit hook** on lines a commit ADDS or MODIFIES; the whole-vault backlog is **advisory** in the SessionStart banner as `bare-arks` and is burnt down incrementally. Same asymmetry, and same reason, as `header_audit --changed-only`: a gate nobody can pass is a gate everybody disables. ⚠ The backlog baseline is **NOT 0** and should only ever go DOWN.
   - **(g) A CHILD'S RECORD THAT NAMES A PARENT IS `Named-in` EVIDENCE: OFF the census, but recorded as EVIDENCE rather than as refuse** (operator ruling 02 AUG 2026, deferred 37). A son's death certificate naming his father, or a daughter's marriage naming hers, **is** ordinary genealogical evidence for the parent's IDENTITY, and is **not** a record of that parent's LIFE — which is what the coverage metric measures. Both halves are true, so it is filed in a labelled off-metric bullet, the same shape as Burial evidence and WikiTree corroboration:

     ```
     - **Named-in** (off the ARK coverage metric; each documents a CHILD and names him as the father):
       - son <Son's name>'s 1946 death, naming "<Name>" as his father — ~fs:1:1:XXXX-XXX
     ```

     ⚠ **THE BULLET NAME DOES NOTHING MECHANICALLY — THE `~` IS WHAT SUPPRESSES, AND THAT WAS MEASURED, NOT ASSUMED.** The same locator unnegated inside a `Named-in` bullet counts 1; negated it counts 0. So **always write the `~`**; the bullet name supplies the MEANING a bare negation destroys. That distinction is the whole reason for the class: under plain `~` a negated Find a Grave page and a negated son's death certificate look identical, though one is worthless and the other may be the only independent witness to the man's name. *(Making the bullet name load-bearing in code was considered and NOT taken — it would make bullet TEXT a failure surface, where a typo silently starts counting.)*
     ⚠ **It does NOT re-open Spec 05.** The parent is still credited NOTHING; this is a filing convention for evidence the census deliberately excludes, not a crediting path. A person whose only sources are `Named-in` stays SOURCE_GAP — and if his real route is not FamilySearch, the honest exit is a `structural_gap` rule, not a count.
     ⭐ **REVIEWED AND UPHELD 07 AUG 2026 (operator: "keep limb (g) as is").** The question raised was the fair one: *a child's death certificate does name the parents, so why not keep it attached to them?* **It IS kept** — that is what the `Named-in` bullet is — and the review confirmed the split between KEEPING the evidence and COUNTING it. What decided it was the measured consequence of the alternative: in one sitting, three people whose ENTIRE documentation was their own children's records read **24, 26 and 5** credited ARKs and **zero** own-life records, and a Gen-5 immigrant couple read **4 each** off a single certificate — their daughter's. Had limb (g) credited the parent, all five would still classify `WELL_SOURCED`, and **nobody would ever be prompted to research the people about whom least is known.** The metric would stop distinguishing *documented* from *mentioned*, which is the one thing it exists to do.
     ⚠ **Two wording traps this review exposed, both worth avoiding when applying (g):** writing **"Sources: none"** on such an entry overstates it — the person's IDENTITY may be well evidenced, and only a record of their OWN LIFE is missing, so say that narrower thing; and check **`profile_status`** in the same edit, since a row moved to zero records no longer earns `complete` and leaving it contradicts the entry.
     ⭐ **The reassurance for anyone re-raising this:** `bio_completeness` scores a `sources` facet independently of the ARK census, and a person carrying only `Named-in` evidence still scores TRUE on it. The "has anything been recorded about this person" axis is measured separately and is not affected by (g). **Do not re-litigate this without new measurement.**
     ⛔⛔ **REVERSED 16 SEP 2026 (operator ruling): limb (g) records now COUNT.** Asked whether a declarant's own appearance in an act (a village midwife declaring a birth and signing it) was a record of her life, the operator answered *"it's a dated record with their name on it"*, and when shown that a father declaring his own child's birth is the same shape, extended it to **any named appearance**, retiring (g) as an exclusion. Shown the measured consequence before applying (one vault: **224 entries +672 records, SOURCE_GAP -81, LOW_COVERAGE->WELL_SOURCED 71**), the operator chose to apply it vault-wide at once. The `Named-in` bullet stays as the filing home (it says whose event the record is); its locators are un-negated. Everything above this note is the superseded reasoning, kept as history. **Unchanged by the reversal:** (e), (f), (h), and the identity test — a same-name candidate is still negated with its reason.
   - **(h) A SIBLING'S RECORD CREDITS NOTHING AT ALL — not coverage, and unlike (g) not identity either — but it is RECORDED, not silently dropped** (operator ruling 03 AUG 2026, deferred 42). An FS profile routinely carries the person's **brother's or sister's** baptism: a record of a third party who merely shares parents. It attests **nothing about this person**, so it is weaker than (g), which at least witnesses the parent-child link. File it in a labelled off-metric bullet with the `~` prefix, exactly like (g):

     ```
     - **Sibling records on the profile** (off the ARK coverage metric; each documents a
       SIBLING and attests nothing about her — rule 8 limb (h)):
       - brother <Brother's name>'s 1707 baptism, "and <Father's name>" (their father) — ~fs:1:1:XXXX-XXX
     ```

     ⚠ **WHY RECORD SOMETHING WORTH NOTHING.** The alternative is deletion, and a deleted locator is indistinguishable from one nobody looked at — so the next reader of that Sources tab re-derives the same judgement. **The `~` says "seen and dismissed"; absence says nothing.** This is the same argument as `~locator` generally and as the `~PID` in the `fs` field.
     ⚠ **AND IT IS WHY A RAW LOCATOR LIST IS NOT A RECORD COUNT.** Limbs (g) and (h) together are most of what sits on a typical FS Sources tab: **an FS profile is closer to a HOUSEHOLD's record set than to one person's.** Measured on five people, raw ARK totals overstated their own records by **4x to 23x** (36 locators → 2 records in the worst case). **Group by the event descriptor in each citation BEFORE writing a `Sources` bullet** — the descriptor is in the same string that gives the collection title, so it is free at harvest time and expensive to recover later.
   - **WikiTree corroboration is a SEPARATE qualitative layer, NOT part of this ARK metric.** WikiTree-as-a-tree stays excluded (it copies FS, and may copy your vault — circular). But a WikiTree profile's *cited primary sources* and *analytical/disambiguation content* (Research Notes, G2G threads, "Was she X?" pages) are valuable for contested/patriot/deep Anglo entries. Capture them as a distinct `- **WikiTree corroboration** (<ID>, read <date>; off the FS-ARK coverage metric): …` narrative bullet — corroboration comes from *what WikiTree cites, never its bare assertion* — and it is **operator-gated** (WikiTree blocks anonymous reads). **The read mechanics, pacing and scope are in [prompts/1003-fs-source-harvest.md](prompts/1003-fs-source-harvest.md)** (migrated 05 AUG 2026).
   - **AN OUTWARD WRITE THE VAULT CANNOT PERFORM IS QUEUED ON THE ENTRY, NOT IN A LEDGER FILE** (grammar fixed 31 JUL 2026; the practice is older). Research routinely finds something FamilySearch has wrong, missing, or unattached, and every such fix is operator-gated: the session may not perform it. Record it as a bullet on the person's OWN entry, in two states:

     ```
     - **FS write-back QUEUED 31 JUL 2026** (<PID>; promote birth conclusion): FS carries year-only
       1909; the vault holds 12 OCT 1908 — evidence fs:1:1:XXXX-XXX (NYC birth record) — life_status: deceased
     - **FS write-back DONE 31 JUL 2026** (<PID>; session #123, operator keystroke): birth conclusion
       set to 12 OCT 1908, cert attached.
     - **FS write-back DROPPED 31 JUL 2026** (<PID>): superseded — a contributor had already corrected it.
     ```

     **THE GRAMMAR, and it is exact because a grep is the ledger:**

     | Slot | Rule |
     |---|---|
     | token | `FS write-back` + one of `QUEUED` / `DONE` / `DROPPED`, bolded, followed by the date. Three states, no fourth: an item that turns out not to apply is DROPPED with its reason, never deleted, or the count loses it silently. |
     | paren | `(<PID>; <action or note>)`. Semicolons inside, never commas — a comma reads as part of the PID. |
     | body | what and why, then `— evidence <host:locator>` then `— life_status: <value>`, in that order, on QUEUED. DONE says what was actually written. |
     | HELD | not a fourth state. An item waiting on something (a reply, a poll) stays QUEUED and says `— **HELD, do not act yet**` in its action. |

     **A READER MUST BE TOLERANT OF WHAT IS ALREADY WRITTEN.** Match
     case-insensitively, accept `writeback` as well as `write-back`, and ignore any
     leading check mark. This is not hypothetical politeness: when this grammar was
     adopted the corpus already held FIVE spellings, and the first counter written
     against it was case-sensitive and undercounted the DONE bullets by four. Count
     on the words; never on the decoration or the case.

     Five rules, each of which is why this shape and not another:
     - **The DONE bullet REPLACES the QUEUED one; they never both stand.** A queued action is CURRENT state (something is owed on this person); once performed it is one line of current state again, not two lines of history. Same rule as every other entry bullet.
     - **The ledger is EMERGENT: `grep -ric "FS write-back QUEUED" [VAULT]/Family_Tree*.md`.** No queue file, no meta-block key (rule 9 forbids it), no second store to drift. Match on the WORDS — some existing bullets prefix a check mark and a grep must not depend on it.
     - **Evidence and `life_status` are part of the grammar, not decoration.** Without the locator the next session re-derives the research that justified the write; without the life_status mark a living person can reach a public target. The per-target gate is `scripts/privacy_gate.py` — public targets (FamilySearch, WikiTree) DENY `living` and `unknown`.
     - **A queued item is a CANDIDATE.** An FS record hint, a "possible duplicate", a date FS disagrees with: name the identifier check that would settle it, and do not queue an action whose evidence is a same-name match.
     - **Produced by `1007-session-review`, drained by `1001-familysearch-tree-contribution` with the operator present.** It is deliberately NOT a session-plan lane: the standing priority is that write-back is a byproduct, not a driver, and a bandit-drawn lane of operator-gated work would stall an autonomous run the moment it was drawn.

9. **The meta block is the machine record; keep it lean. Research-history prose lives in the narrative body, not the meta block.** Each `- meta:` flow-mapping carries only the fixed-grammar fields (`id, evidence_tier, profile_status, life_status, generation, fs/wt/anc, parents, spouse, flags`). Do NOT stuff harvest provenance, dates of discovery, or relationship narration into it — that belongs in the bold-name entry's body bullets. The gen-sorted roster (the lookup the retired `Person_Index.md` used to provide) regenerates on demand: `python3 scripts/gen_person_index.py --write /tmp/roster.md`. Two sub-rules:
   - **⚠ A KEY WRITTEN TWICE IS VALID YAML AND LAST-WINS, SO IT SILENTLY DISCARDS A VALUE** (deferred 25, gated 02 AUG 2026). `- meta: {id: P-0XAMP1, fs: VVVV-VVV, …, fs: TBD}` parses fine and every reader sees `TBD`, while the entry advertises the banked PID. It surfaced ONCE, and not from a gate: a ROTATE draw listed as an EXISTENCE_PROBE a person whose FS profile the VERIFY iteration had just read and cited. **Two lanes contradicting each other was the detection mechanism.** Now `DUP_META_KEY` is a **HARD** violation in `gen_person_index --integrity` (baseline 0), and the WRITE side is `person_store.set_meta_key(line, key, value)` — **bank an external id through that, never by splicing text**, because it replaces in place (and collapses a pre-existing duplicate) instead of prepending. The gate and the record reader share one splitter (`_split_flow_items`) so they cannot disagree about where a key ends.
   - **Files stay sorted by `generation`** within each `### Generation N` section (Gen 1 first; no-generation last). Collateral/theme-organized files keep their family grouping — the gen-sorted VIEW is the generated roster, not the file order. Do not append deferred "Coverage Audit Additions" / "Recipe-N" tables — fold new people into the right section immediately, each with a meta block.
   - **Pre-commit expectation.** Which gates block, which are advisory, and how to read a non-zero: the **`audit-gates` skill**. Two notes that are policy rather than mechanics: `DUP_FS_PID` is ADVISORY (an FS PID is an external attribute, not the identity key; record the expected baseline in `.autoresearch.json` `known_dup_fs_pids`), and a known field-drift or gen-numbering backlog is a separate task, **not** a commit blocker.

### Naming a queued write-back in prose mints another one (03 DEC 2026, session #265, IMPROVE lane)

The queue has no file and no meta key. `grep -ric "FS write-back QUEUED"` across the lineage files
IS the ledger, which is what keeps it from going stale — and it means **the marker is the item's only
identity**.

An IMPROVE row's parent edges were walked, and FamilySearch turned out to carry the subject's parents
as a **duplicate pair** under a variant spelling rather than disagreeing with the vault. A write-back
was drafted to merge them. Reading the entry properly then showed the previous sitting had **already
queued that exact merge** a day earlier, so the new bullet was removed as a duplicate — correctly.

The replacement was a one-line cross-reference, and it **spelled the token out** so a reader could
find the existing item. That sentence added a row to the ledger. The queue read **27 against a real
26**, and the phantom then failed `writeback_audit` on two counts, `WB_NO_EVIDENCE` and
`WB_NO_LIFE_STATUS`, for the unanswerable reason that **it was never an item** and so had no evidence
clause and no `life_status` to carry. The gate pointed at the line number of a paragraph of prose.

⚠ **The failure mode is worse than the count.** A phantom with no evidence looks, to the operator
draining the queue, exactly like a real item somebody wrote carelessly — and the drain prompt's job
is to act on queued items against a shared public tree. An invented row is an invitation to make an
outward write nobody ever proposed.

⭐ **Point at an item by its PID and what it asks for.** *"the queued merge for `XXXX-XXX` below"*
finds the item, reads naturally, and mints nothing. This is the same rule the vault already carries
for the closure marker (spelling it out to DENY it still closes the row) and for bare ARKs (writing
one credits it): **three different ledgers, all emergent from a grep, all with the same hazard.**
Where a store owns the data there is an id to point at; where the text IS the data, naming it is
writing it.

⛔ And do not "fix" this by teaching the readers to ignore quoted or indented occurrences. They
deliberately match case-insensitively and tolerate a leading check mark, because the whole point is
that a human-written bullet in any reasonable shape counts. Narrowing them to dodge prose would start
dropping real items, which is the expensive direction.


## Content-boundary policy (per-lineage file routing)

A lineage that outgrows one file is split into companion shard files by content
ROLE, not just size. The reusable routing pattern:

| Content role | File |
|---|---|
| Direct-line ancestor + spouse | the lineage's main `Family_Tree_<Region>.md` |
| Immediate sibling-collateral that authenticates a direct ancestor (atto declarant/witness, primary-source kin proxy) — 1-2 line inline entry | same main file |
| Extended sibling-collateral with its own multi-source sub-pedigree; in-law deep pedigrees; surname-cluster collateral discovered via record scans | `Family_Tree_<Region>_Collateral.md` |
| Region/surname "Origins and Toponymy" essay once it crosses the shard threshold | `Family_Tree_<Region>_Origins.md` (a 2-line pointer stays inline) |
| Open questions, hypotheses, methodology, register-scan plans | a `<Region>_Extension_Plan.md` (planning-only; no ancestor entries) |
| Witnesses/sponsors at vault-direct events | `Witness_Network.md` |

**The file an ancestor's narrative entry lives in** is the one where their full sourced write-up sits (not where they merely appear inline as a sibling-link). The generated roster groups people by that file (`gen_person_index --write` emits one `## <Family_Tree_FileName>` section per file), so placing the entry in the right file is what keeps the roster correct. When migrating an entry between files, move it **with its `- meta:` block intact** (never reuse or re-mint its `id`) to the correct file in the same commit, gen-sorted within its section, and confirm it landed under the right heading.

**A given vault's specific lineages, its companion-file layout, and its generation-anchor table are per-client facts: keep them in a gitignored `CLAUDE.instance.md`, never in this file.**

---

## A zero is a claim about the instrument (25 AUG 2026)

Four incidents, one shape. In each, a confident explanation was reasoned out while the
thing that would have refuted it sat there to be read, and in each the reading was cheap.
The rule they produced is in `CLAUDE.method.md` § Style; this is where they came from.

### The scale was wrong, and it was the number in front of the operator (`db92d44`; retraction in the vault log)

`has_scholarly_citation()` read the whole entry including the `- meta:` line, so declaring
WHERE evidence would be found counted as having found it. **That mechanism was real and the
fix was right.** What was wrong was the size: **195 affected rows reported, 4 actual.**

The 195 came from an ad-hoc chunker keyed on any line starting `- **`, which is exactly what
sanctioned body bullets look like, so every entry was truncated at its own Sources bullet and
its citation went unseen. Re-measured through the module's own `entry_blocks_with_ids` and
`own_region`: 516 entries credited, 4 by the meta line alone.

⭐ **The lesson is not "be careful with counts".** It is that a second, hand-rolled parser was
written to measure a corpus that already had one, and the two disagreed by 191 rows. Re-derive
through the owning module, or the number is about the chunker.

### A detector asserting what its sibling disclaimed (`ab9ec18`)

A gate reported **30 of 163 live questions as naming no resolver. All 30 named one** —
"**Next step**: browse the film image by image", "**Minimum record needed**: the 1826 register,
record #2", "This is the resolver." The regex knew four phrasings; the register writes at least
eleven.

Two defects, one cause: the regex lived twice, and the copies disagreed about what a miss MEANS.
One documented plainly that a miss "is NOT a claim that the question names no resolver — open the
question"; the other copied the four shapes and named the finding RESOLVERLESS, asserting exactly
what its sibling disclaimed. **And the rows were uninspectable** — `--list` collected them and
never printed them, so the finding could not be checked even by someone who wanted to.

⚠ A finding you cannot open is not a finding. Printing the rows was half the fix, and it is the
half that generalises.

### A blind detector reading a confident zero (`4657cb1`)

Six entries were minted from a scholarly edition of a 12th-century tract — named work,
peer-reviewed edition, exact pages, one page verified at the scan image — and the census called
every one UNCITED, putting them on the worklist whose route is a library pass. Two of the eight
rows that moved when the detector was opened **had been sitting on that worklist while the library
pass was already done and cited.**

It was found **by writing, not by auditing**: the defect surfaced because someone did the work and
saw the category was wrong. An earlier diff had read a confident 0 because the `--csv` `category`
column carries the ARK-count class, not the UNCITED/BOOK_SOURCED split — the diff was measuring a
different question than the one being asked of it.

⛔ **A detector's zero is the weakest reading it produces.** It states what the detector can see.

### "No records" has three explanations before it has one

The research-side twin, and the one that costs unattended sittings rather than commits. A sweep
returning uniform failures — identical 503s, identical empties — was read as a fact about the
records at least twice, when the session had silently signed out and every request after that point
was answering about authentication rather than about a person. Iterations were spent, and negative
results were nearly logged, against an instrument that was not reporting.

The register's own ruling on absence points the same way: **"no records" means no records OF THIS
PERSON**, since a record naming a child or a sibling is a genuine record documenting someone else
(`9a4b537`). Absence is a conclusion with preconditions, not an observation.

⚠ **Uniformity is the tell.** Real corpora are ragged; a sweep where every row fails the same way
is describing the instrument. Probe with a known-good fetch before logging anything.

⭐ **THE SHARPER FORM, AND THE ONE THAT GENERALISES: an absence is evidence only when the channel
was alive to carry it.** The 503 case is the loud version, where the instrument answers wrongly.
The quiet version is a channel that stops reporting and says nothing about having stopped: a log
relay that dies with the process it reports on, a paged listing that ends early, a query whose
connection dropped mid-read. Silence from a dead channel is indistinguishable from silence from an
empty corpus, and only one of them is a finding. **Establish that the channel was live over the
window the absence covers, or the absence is not an observation at all.** Where the question is
precisely about what happens as something dies, that channel is structurally the wrong instrument:
ask what reached durable storage afterwards instead. (This one is attested twice, in this project
and independently in another of the operator's, which is what promotes it from an incident to a
class.)

### The guard asserted a property of itself that one of its own rules did not have (`5771ed1`)

`guard_destructive.py` shipped with a module header stating plainly that Bash matching is done per
shell segment against argv, "so a script name quoted inside a commit message or a grep pattern is
not mistaken for an invocation of it". **The truncating-redirect rule matched the raw command
string**, which is the one thing the header promised it did not do.

⚠ **And measuring the rest of the module afterwards found the raw-matching family is larger than
that one rule.** Only the four `git` rules and the Edit/Write path rules are argv-and-path clean.
The `sed -i` and `rm` rules are HYBRID — argv-gated on the command, then raw-matched on the
FILENAME — so `rm /tmp/scratch.txt 'note: Family_Tree.md'` is refused too. Narrower, because argv[0]
must already be `rm`, and left as it is because it over-blocks in the safe direction; recorded here
so the next reader does not take "one bad rule" for "the rest is clean".

So text that merely NAMED a redirect onto vault Markdown was refused: a commit message describing
the rule, a grep for it, a test case exercising it. It blocked a test harness written for the
guard, and then blocked the commit of its own fix. That is how it was found — by the defect
obstructing the work, not by the suite.

**The suite is the interesting part.** It ran 33 cases in both directions and looked thorough: the
argv rules were tested against quoted text (`grep -rn 'git reset --hard' guides/` must pass) and
the redirect rule was tested against real redirects (`... > Family_Tree.md` must block). Each rule
was covered and each input class was covered. **The product was not** — the one combination that
mattered, quoted text against the redirect rule, was the one the suite never formed.

⭐ **A suite organised rule-by-rule tests the rules that behave alike and hides the one that does
not.** Where a module claims a uniform property, test the property across every rule, not each
rule against the inputs it obviously handles. The fix judges redirects per segment on argv, and
picked up `2>file` on the way, which the original had missed entirely.

⚠ **The mechanism only half-separates them, and the entry says so rather than claiming a clean
rule.** `shlex` splits a real spaced operator into its own token while quoting keeps
`'> Family_Tree.md'` inside ONE token — so those two are distinguishable, and the fix takes the
second half from that: an ATTACHED target never contains whitespace, because the shell would have
split it. But a quoted attached form and a real one are **byte-identical after `shlex`** — both
`grep '>Family_Tree.md'` and `echo x >Family_Tree.md` yield the single token `>Family_Tree.md` —
so the guard cannot tell them apart and **refuses both**. A residual false positive, kept
deliberately: over-blocking a grep costs a rephrase, and the other direction costs a file.

⚠ And the header was not merely out of date: **it was written asserting the property, by the same
hand that wrote the exception, in the same sitting.** A docstring is a claim like any other and
carries the same provenance rule — it needed the test, not the sentence.

### What the guard enforces

Only the irreversible half is mechanical, and `scripts/guard_destructive.py` (PreToolUse) is it:
the `git` commands that discard uncommitted work **when they target a vault**, in-place stream
edits and truncating redirects over vault Markdown, and hand edits of the registers that have
stores of their own.

⚠ **The git rules were VAULT-SCOPED on 25 AUG 2026, a day after they landed, because they were
firing on ordinary framework work** -- `git checkout -- scripts/foo.py` on a throwaway edit, in a
repo that has a remote and a public fork. The asymmetry is the whole justification for the rule, so
the rule now follows it: a vault is recognised by its own `.autoresearch.json`, the hook's `cwd`
supplies the starting point, and a `cd` or a `-C` retargets it. ⛔ **It fails safe** -- no `cwd`
means no way to tell which repo is meant, and the answer is "vault". A narrowing must not become a
hole, and that case is pinned. The vault repo
has no copy but the working one, and a bulk rewrite that goes wrong goes wrong across every file
before any gate measures it.

**The hypothesis discipline itself cannot be enforced, only followed** — nothing can verify from
outside that an observation was actually made. That is why these narratives are kept: they change
the prior a fresh session starts with, which is the only thing that survives iteration nine.

## A transcription is a finding aid, not the record (operator ruling, 20 SEP 2026)

**The ruling, in the operator's words:** *"If there's one lesson I've learned it's that
transcriptions are good for indexing and searching, but are often wrong — if I feel confident
that the record is correct, I should read it directly."*

**The incident that produced it.** A colonial will of 1688 had been read a month earlier through
a provider's OCR full-text transcription — **5,952 characters, read end to end, in good faith** —
and the session enumerated the children named in it. Reading the **register image** of the same
will found **four legatees the transcription did not contain**: four grandsons, all of one
surname, each left forty shillings.

**The cost was not a missing fact. It was a manufactured question.** Because those four were
absent from the transcript, the vault recorded that a daughter of the testator was *"in the book,
NOT in the will"* and opened a numbered discrepancy question about her. She had been in the will
all along, represented by her sons — the same mechanism the question had already accepted for
another predeceased daughter on the very same page. **The register carried a research question
for a month whose entire content was an OCR omission**, and the reasoning that built it was sound
at every step except the surface it stood on.

⭐ **Three details make the general rule.**
1. **Reading the transcript IN FULL did not help.** The failure mode is silent omission, not
   truncation, so completeness of reading is no protection.
2. **The wrong conclusion was a NEGATIVE.** "X is not named here" is the claim a transcription
   cannot support, and it is the one that propagates: a missing name and an absent name are
   indistinguishable downstream.
3. **The same document surfaced under two image locators one character apart** (`…RYK6` /
   `…RYKX`), which is the ordinary shape of provider personas — they are **one record with two
   locators**, and a session skimming for new locators will count them twice.

⚠ **The corollary for finding aids generally.** The same sitting refuted a route this vault had
closed TWICE: an archive's docket index had been withdrawn from a scan host, and two sessions
concluded from that that the RECORDS needed an in-person visit. The film of the record series was
online the whole time. The lesson the vault had already written for itself, one paragraph away on
the same entry, was **"a closed FINDING AID is not a closed DOCUMENT"** — and it is the same
confusion as the transcript one, running the other direction: **an index tells you about the
index.**

### Corollary, same sitting: the container's metadata is not the record either

Eleven children's births of a **Massachusetts** family, each naming the father, sat on his
FamilySearch profile under a collection titled for a **different state** — and dated **before that
collection's own stated start year**. Both signals pointed the same way and both were wrong: each
record's own person-details panel gave the correct town and county. The records had been misfiled
under the collection label.

⚠ **The sitting very nearly acted on the label.** It had already flagged the row as "anomalous — do
not credit", which was the right instinct about the SIGNAL and the wrong conclusion about the
RECORDS. Judged on the title, eleven records are thrown away; and the natural next step — queueing a
write-back to **detach** them as mis-attached — would have pushed the error outward onto a shared
public tree, where it is other people's problem too.

⭐ So the family is three: **a result card's date range is a waypoint label; a transcription is not
the record; a collection title is not the record.** In each case the cheap surface is metadata about
a container, and the record's own fields are one click further in.

## The blind reader is told about the source

**Ruling, 27 DEC 2026.** The reader of 24 DEC 2026 was sent the image and nothing else. The
operator observed that a person reading an old register brings the place, the period and the
rest of the page to it, and that an AI given a bare crop is being asked for less than that.

**Measured the same day**, one model, 13 records from 1603 to 1892 in five languages, each read
two or three times per version, with no family name given to any version:

| Version | Six clean records, sure and correct | The same six, shrunk and faded | Seven naturally hard pages |
|---|---|---|---|
| entry alone | 91% | 33% | 77% |
| with a source note | 93% | 40% | 80% |
| with the whole page | not run | not run | 81% |
| with both | 95% | 59% | 85% |

Three things the averages hide:

- **The page prevents the error that matters most here.** In one faded register, every reading
  without the page (six of six) gave a couple the child of the row above, usually marked
  certain. A pointer to the right row did not help (four of four wrong). With the note and the
  page, three of three named the right child.
- **On the naturally hard pages, context mostly removed doubt.** Counting readings marked
  doubtful, every version was about 90% correct. No wrong name was found marked certain.
- **A crop showing several lines needs a pointer.** Without one the reader often transcribed
  the neighbour of the entry that was wanted.

**Limits.** A small test. The fading was artificial, two of the seven hard pages carried nearly
all the gain there, and some answer keys rested on earlier readings of the same images.

**Why the note is screened.** A detail the reader was told proves nothing when it comes back.
So a parish named in the note cannot also be an `--identify` detail, and the note gives the
book's span of years, never the expected one.
