#!/usr/bin/env python3
"""What a live fan chart needs: the tree with honest dates, findings tied to a person,
and browser steps in plain words. Placeholder ids and an in-memory tree only."""
import json
import os
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

os.environ["AUTORESEARCH_VISUALIZER_DIR"] = tempfile.mkdtemp()
sys.path.insert(0, str(Path(__file__).resolve().parent))
import fan_data  # noqa: E402
import narrate  # noqa: E402
import visualizer_events as ve  # noqa: E402


# --- dates added ---
def meta(pid=None):
    return "- meta: {" + (f"id: {pid}, " if pid else "") + "generation: 5}"


LOG = ["commit-date 2020-01-01", "@@ -0,0 +1,2 @@", "+" + meta(), "+" + meta("P-R00T00"),
       "commit-date 2020-02-01", "@@ -1 +1 @@", "-" + meta(), "+" + meta("P-BVLK00"),
       "commit-date 2020-03-01", "@@ -9,0 +9,2 @@", "+**New Person** (b. 1800)", "+" + meta("P-NEW000"),
       "commit-date 2020-04-01", "@@ -9 +9 @@", "-" + meta("P-NEW000"), "+" + meta("P-REM1NT"),
       "commit-date 2020-05-01", "diff --git a/x b/y", "@@ -1 +0,0 @@", "-" + meta("P-BVLK00"),
       "diff --git a/z b/w", "@@ -0,0 +5 @@", "+" + meta("P-BVLK00")]
got = fan_data.dates_from_log(LOG)
assert got["P-R00T00"] == ("2020-01-01", False), "the first commit only proves BY that date"
assert got["P-BVLK00"] == ("2020-02-01", False), "an id given to an existing entry, then moved"
assert got["P-NEW000"] == ("2020-03-01", True), "a genuinely new person"
assert got["P-REM1NT"] == ("2020-03-01", True), "a new id for an old person keeps the date"


# --- the tree ---
@dataclass
class R:
    id: str
    name: str
    parents: list = field(default_factory=list)
    spouse: list = field(default_factory=list)
    generation: int = None
    life_status: str = "deceased"
    evidence_tier: str = None
    raw: dict = field(default_factory=dict)


people = {r.id: r for r in [
    R("CHILD", "Private Child", ["ANCHOR"], life_status="living"),
    R("ANCHOR", "Private Anchor", ["DAD", "MUM?"], generation=1, life_status="living"),
    R("DAD", "Father Example [note]", ["GRAN"], generation=2),
    R("MUM", "Private Mother", generation=2, life_status="unknown"),
    R("GRAN", "Gran Example", generation=3),
    R("UNCLE", "Uncle Example", ["GRAN"]),
    R("AUNT", "Aunt Example", spouse=["UNCLE"]),
    R("COUSIN", "Private Cousin", ["UNCLE"], life_status="living"),
    R("STRAY", "Stray Example")]}
d = fan_data.build(people, ["ANCHOR"], {"DAD": ("2020-03-01", True)})
assert set(d["people"]) == {"ANCHOR", "DAD", "MUM", "GRAN"}
assert d["people"]["ANCHOR"]["parents"] == [{"id": "DAD", "confirmed": True}, {"id": "MUM", "confirmed": False}]
assert d["people"]["DAD"]["name"] == "Father Example" and d["people"]["DAD"]["added_exact"] is True
assert d["people"]["GRAN"]["steps"] == 2 and d["people"]["GRAN"]["added"] is None
assert d["nearest"] == {"UNCLE": "GRAN", "AUNT": "GRAN"}, d["nearest"]      # no cousin, no stray
assert d["unlinked"] == ["STRAY"], "a living person must not be listed as safe to name"
assert "Private" not in json.dumps(d), "a living or unknown person's name reached the file"
assert d["people"]["MUM"] == {"steps": 1, "parents": [], "private": True}

# --- browser steps ---
FS = "https://www.familysearch.org"
batch = "mcp__claude-in-chrome__browser_batch"


def step(tool, **i):
    return {"name": tool, "input": {"tabId": 7, **i}}


t = ve.web_title(batch, {"actions": [step("navigate", url=FS + "/ark:/61903/3:1:AAAA-BBBB"),
                                     step("computer", action="wait"), step("computer", action="screenshot")]})
assert t == "Opened a record image on FamilySearch", t
# A later call opens nothing: the tab is remembered across calls.
t = ve.web_title(batch, {"actions": [step("computer", action="zoom"), step("computer", action="zoom")]})
assert t == "Looked closely at a record image on FamilySearch", t
t = ve.web_title("mcp__claude-in-chrome__javascript_tool", {"tabId": 7, "text": "1"})
assert t == "Read a record image on FamilySearch", t
t = ve.web_title("mcp__claude-in-chrome__computer", {"tabId": 99, "action": "zoom"})
assert t == "Looked closely at the page", "an unseen tab must not borrow another tab's page"
ve.web_title("mcp__claude-in-chrome__navigate", {"tabId": 7, "url": "back"})
assert ve.web_title("mcp__claude-in-chrome__get_page_text", {"tabId": 7}) == "Read the page"
assert ve.page_label("https://records.example.org/x") == "a page on records.example.org"
assert ve.page_label(FS + "/ark:/61903/1:1:AAAA-BBB") == "an indexed record on FamilySearch"
assert ve.page_label("https://www.wikitree.com/wiki/Example-1") == "a family tree profile on WikiTree"
ev = ve.tool_event({"tool_name": "mcp__other__find_things", "tool_input": {}, "tool_response": ""})
assert ev["category"] == "other", "a connector is not a browser"

# --- findings and empty searches ---
narrate.person_event = lambda pid=None, **_: {"type": "person", "id": pid, "name": "Example", "gen": None}


def last(*argv):
    narrate.main(list(argv))
    return json.loads(ve.EVENTS.read_text().splitlines()[-1])


narrate.main(["start", "--title", "t"])
e = last("finding", "A deed names him")
assert "subject" not in e and "subject_from" not in e, "nobody on the card, so nobody is named"
ve._remember("P-CARD00")
e = last("negative", "Town records, no entry")
assert (e["subject"]["id"], e["subject_from"]) == ("P-CARD00", "card")
e = last("finding", "Her will", "--person", "P-G1VEN0")
assert (e["subject"]["id"], e["subject_from"]) == ("P-G1VEN0", "given")
assert ve._remember() == "P-CARD00", "a finding must not change the card"
narrate.main(["stop"])
print("fan data: dates, privacy, nearest ancestor, browser wording and finding subjects ok")
