#!/usr/bin/env python3
"""test_edge_reading.py: pins the blind reading of parent links.

What is pinned:
  1. the expectation is written down first, and refused for living people, unlinked
     parents, too few details, or a parent's name offered as a detail;
  2. the reader is sent the image, a fixed text, the source note and the entry pointer, with
     no tools, in an empty folder; a crop also brings the whole page, last; a note or pointer
     that gives away a name, a date or a detail of the case is refused;
  3. a `named` verdict must quote the reading, with certainty and two matching details;
  4. `unclear` earns one more reading; `different` blocks even when the other one agreed;
  5. a reader failure logs nothing;
  6. verify_edges withholds an unread parent and a hedge, and still applies the rest;
  7. the commit check catches a removed mark and a new unmarked link, and ignores links
     that were already unmarked, moved entries, spouses and unstaged evidence.
"""
from __future__ import annotations

import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile

SCRIPTS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPTS)
os.environ.pop("AUTORESEARCH_VAULT", None)   # it would override --vault
for key in [k for k in os.environ if k.startswith("GIT_")]:
    del os.environ[key]                       # a hook's GIT_DIR must not leak in
import edge_reading as E  # noqa: E402

FAILS: list[str] = []
KID, DAD, MUM, WIFE, LIVE = "P-AAAAAA", "P-BBBBBB", "P-CCCCCC", "P-DDDDDD", "P-EEEEEE"
PNG = (b"\x89PNG\r\n\x1a\n" + b"\0" * 40 + b"\0\0\0\0IEND\xaeB`\x82")


def check(cond, label):
    print(f"  {'ok  ' if cond else 'FAIL'}  {label}")
    if not cond:
        FAILS.append(label)


def entry(pid, name, gen, extra="", status="deceased"):
    return (f"### Generation {gen}\n\n**{name}** (b. 1872)\n"
            f"- meta: {{id: {pid}, life_status: {status}, generation: {gen}{extra}}}\n\n")


def tree(kid_extra):
    return ("# Tree\n\n" + entry(KID, "Pietro Example", 5, kid_extra)
            + entry(WIFE, "Rosa Sample", 5, f", spouse: '[{KID}?]'")
            + entry(DAD, "Giovanni Example", 6) + entry(MUM, "Anna Placeholder", 6)
            + entry(LIVE, "Living Example", 4, f", parents: '[{KID}?]'", "living"))


NOTE = "Civil birth register in Italian, 1866 to 1880. Printed form; parents may be aged."
WHERE = "the second complete act"
BOTH = f", parents: '[{DAD}?, {MUM}?]', spouse: '[{WIFE}?]'"


def reading(father="Giovanni Example", certain=True, text=None):
    return {"document": "birth act", "language": "Italian", "illegible": [],
            "transcription": text or f"il di tre marzo nacque Pietro figlio di {father} di anni "
                                     "ventotto e di Anna Placeholder sua moglie",
            "persons": [{"name": "Pietro", "role": "child", "relation": "", "certain": True},
                        {"name": father, "role": "father", "relation": "", "certain": certain},
                        {"name": "Anna Placeholder", "role": "mother", "relation": "",
                         "certain": True}]}


class Vault:
    def __init__(self, folder, kid=BOTH):
        self.path = folder
        self.write("Family_Tree.md", tree(kid))
        self.write(".autoresearch.json", '{"person_model": "narrative"}')
        for name in ("one.png", "two.png"):
            with open(os.path.join(folder, name), "wb") as fh:
                fh.write(PNG + name.encode())

    def write(self, name, text):
        with open(os.path.join(self.path, name), "w", encoding="utf-8") as fh:
            fh.write(text)

    def text(self):
        with open(os.path.join(self.path, "Family_Tree.md"), encoding="utf-8") as fh:
            return fh.read()

    def run(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            try:
                code = E.main(["--vault", self.path, *args])
            except SystemExit as exc:
                code = exc.code
        return code, out.getvalue()

    def prepare(self, *more, child=KID, parents=(DAD, MUM), image="one.png",
                identify=("birth date=3 MAR 1872", "father's age=28"),
                note=NOTE, where=WHERE):
        args = ["--prepare", "--child", child, "--image", image, "--record", "1872 birth act",
                "--locator", "fs:3:1:XXXX-XXXX", "--source-note", note, "--entry", where]
        for p in parents:
            args += ["--parent", p]
        for i in identify:
            args += ["--identify", i]
        return self.run(*args, *more)

    def read(self, case, result):
        saved = E.make_views, E.call_reader, E.account_local_part
        E.make_views = lambda *a: []
        E.call_reader = lambda *a: (json.dumps(result), "test-model")
        E.account_local_part = lambda: ""
        try:
            return self.run("--read", case)
        finally:
            E.make_views, E.call_reader, E.account_local_part = saved

    def dad(self, case, name="Giovanni Example", relation="figlio di Giovanni",
            match=("birth date=tre marzo", "father's age=ventotto"), *more):
        args = ["--compare", case, "--parent", DAD, "--named", name, "--relation", relation]
        if "--child-named" not in more:
            args += ["--child-named", "Pietro"]
        for m in match:
            args += ["--match", m]
        return self.run(*args, *more)

    def passes(self, parent=DAD):
        return E.passes(E.load(self.path), KID, parent)[0]

    def git(self, *args):
        return subprocess.run(["git", "-C", self.path, "-c", "user.name=t", "-c",
                               "user.email=t@example.com", "-c", "commit.gpgsign=false",
                               *args], capture_output=True, text=True, check=True)

    def script(self, name, *args):
        env = {**os.environ, "AUTORESEARCH_VAULT": self.path}
        done = subprocess.run([sys.executable, os.path.join(SCRIPTS, name), *args],
                              capture_output=True, text=True, env=env)
        return done.returncode, done.stdout + done.stderr


@contextlib.contextmanager
def vault(kid=BOTH):
    with tempfile.TemporaryDirectory() as folder:
        yield Vault(folder, kid)


print("== prepare")
with vault() as v:
    log = os.path.join(v.path, E.LOG_NAME)
    check(v.prepare(child=LIVE, parents=(KID,))[0] == 2, "a living child is refused")
    check(v.prepare(parents=(WIFE,))[0] == 2, "somebody who is not a linked parent is refused")
    check(v.prepare(identify=("birth date=1872",))[0] == 2, "one detail is not enough")
    check(v.prepare(identify=("a=1872", "b=Giovanni Example"))[0] == 2,
          "a parent's own name is not a detail")
    v.write("bad.png", "<html>403 Forbidden</html>")
    check(v.prepare(image="bad.png")[0] == 2, "an error page saved as an image is refused")
    check(not os.path.exists(log), "none of those wrote anything")
    check(v.prepare()[0] == 0 and not v.passes(), "a prepared case alone passes nobody")
    check(v.prepare()[0] == 2, "the same image cannot be tried again without a reason")
    check(v.prepare("--again", "bad crop")[0] == 0, "with a reason it can")

print("== the note may describe the source, never the answer")
with vault() as v:
    def refused(label, **kw):
        code, text = v.prepare(**kw)
        check(code == 2 and "gives away" in text, label)
    refused("the child's name", note="Register naming Pietro.")
    refused("a close spelling of a parent's name", note="Register naming Giovani.")
    refused("the spouse's name", note="Later wife Rosa in the margin.")
    refused("a name in the pointer", where="the act of Placeholder")
    refused("the expected year", note="Births of 1872.")
    refused("the expected month", note="Births for March.")
    refused("an expected figure", where="the act with 28 in it")
    refused("a detail of the case", note="Register of Milltown parish.",
            identify=("birth date=3 MAR 1872", "place=Milltown"))
    code, text = v.run("--prepare", "--child", KID, "--parent", DAD, "--image", "one.png",
                       "--record", "x", "--locator", "fs:3:1:X", "--identify", "a=1",
                       "--identify", "b=2")
    check(code == 2 and "--source-note" in text, "the note and pointer are required")
    check(not os.path.exists(os.path.join(v.path, E.LOG_NAME)), "none of those wrote anything")
    code, text = v.prepare(note=NOTE + " Kept at Milltown.")
    check(code == 0 and "told: " + NOTE in text and WHERE in text,
          "a plain note passes, and the case shows what the reader is told")
check(E.give_aways("Parts of others may show.", [], ["4 MAY 1880"]) == [],
      "the verb may is not a month")
old = {"identify": {}}
check(E.build_prompt(old) == E.PROMPT, "a case from before the note is read as it was")

print("== the whole page")
with vault() as v:
    v.prepare("--crop", "100x100+0+0")
    seen, saved = [], (E.make_views, E.page_view, E.call_reader, E.account_local_part)
    E.make_views, E.page_view = (lambda *a: ["entry"]), (lambda *a: "page")
    E.call_reader = lambda views, prompt, model: (
        seen.append((views, prompt)) or (json.dumps(reading()), "m"))
    E.account_local_part = lambda: ""
    try:
        v.run("--read", "ER-0001")
        v.prepare("--again", "whole image")
        v.run("--read", "ER-0002")
    finally:
        E.make_views, E.page_view, E.call_reader, E.account_local_part = saved
    check(seen[0][0] == ["entry", "page"] and "LAST picture" in seen[0][1],
          "a crop brings the whole page, last, and says what it is for")
    check(seen[1][0] == ["entry"] and "LAST picture" not in seen[1][1],
          "without a crop the image already is the page")

print("== comparing")
with vault() as v:
    v.prepare()
    check(v.dad("ER-0001")[0] == 2, "no verdict before a reading")
    v.read("ER-0001", reading())
    check(v.dad("ER-0001", name="Giuseppe Example")[0] == 2, "a name the reader did not write")
    check(v.dad("ER-0001", name="Giovan")[0] == 2, "part of a word is not a quote")
    check(v.dad("ER-0001", relation="padre di Pietro")[0] == 2, "a relationship not in the text")
    check(v.dad("ER-0001", match=("birth date=tre marzo",))[0] == 2, "one matching detail")
    check(v.dad("ER-0001", match=("birth date=tre marzo", "place=nacque"))[0] == 2,
          "a detail nobody wrote down beforehand")
    check(v.dad("ER-0001", "Giovanni Example", "figlio di Giovanni",
                ("birth date=tre marzo", "father's age=ventotto"),
                "--child-named", "Anna Placeholder", "--note", "force it")[0] == 2,
          "another child's record fails, whatever the note says")
    check(v.dad("ER-0001", match=("birth date=tre marzo", "father's age=Pietro"))[0] == 2,
          "the child's name does not count as a second detail")
    check(v.dad("ER-0001", match=("birth date=tre marzo", "father's age=tre marzo"))[0] == 2,
          "one phrase cannot serve as two details")
    check(v.dad("ER-0001", name="Anna Placeholder", relation="di Anna")[0] == 2,
          "another person's name needs an explanation")
    check(not v.passes(), "nothing has passed so far")
    code, text = v.dad("ER-0001")
    check(code == 0 and v.passes() and "may come off" in text, "a borne-out verdict passes")
    check(not v.passes(MUM), "the other parent is judged separately")
    check(v.dad("ER-0001")[0] == 2, "a verdict is not silently replaced")

with vault() as v:
    v.prepare("--child-as", "Petrus")
    latin = reading(text="tre marzo Petrus figlio di Giovanni Example di anni ventotto")
    latin["persons"][0]["name"] = "Petrus"
    v.read("ER-0001", latin)
    v.dad("ER-0001", "Giovanni Example", "figlio di Giovanni",
          ("birth date=tre marzo", "father's age=ventotto"), "--child-named", "Petrus")
    check(v.passes(), "a form of the child's name written down beforehand is accepted")

with vault() as v:
    v.prepare()
    v.read("ER-0001", reading(certain=False))
    check(v.dad("ER-0001")[0] == 2, "an uncertain name cannot be `named`")
    v2 = reading(text="tre marzo figlio di Giovanni [?] di anni ventotto")
    v2["persons"][1]["name"] = "Giovanni [?]"
    v.prepare("--again", "test")
    v.read("ER-0002", v2)
    check(v.dad("ER-0002", name="Giovanni", relation="figlio di Giovanni")[0] == 2,
          "a word marked doubtful in the reading does not count")

check(E.similar("Pietro Carlo Example", "Pietro Carlo", True), "first names alone name a child")
check(not E.similar("Pietro Carlo Example", "Carlo", True), "a middle name alone does not")
check(not E.similar("Pietro Example", "Pietro"), "a parent with no surname needs a note")
check(E.similar("fu Anna Placeholder", "Anna Placeholder"), "a leading fu is ignored")
check(not E.similar("Anna Placeholder", "Berta Sample", True), "another person does not match")
for form in ("junr.", "jun.", "Junior", "Jr"):
    check(E.similar("Carlo Example Jr.", f"Carlo Example {form}", True), f"{form} is Jr.")
check(E.similar("Carlo Example Sr.", "Carlo Example senr."), "senr. is Sr.")
for form in ("senr.", "Sr.", "Senior"):
    check(not E.similar("Carlo Example Jr.", f"Carlo Example {form}", True)
          and not E.similar("Carlo Example Jr.", f"Carlo Example {form}"), f"Jr. is not {form}")
check(not E.similar("Carlo Example Jr.", "Carlo Example"), "a missing Jr. is judged as before")
check(not E.similar("Carlo Example Jr.", "Berta Sample junr.", True), "a suffix is not a match")

print("== second readings and conflicts")
with vault() as v:
    v.prepare()
    v.read("ER-0001", reading())
    check(v.read("ER-0001", reading())[0] == 2, "no second reading before the first is judged")
    v.run("--compare", "ER-0001", "--parent", DAD, "--unclear", "--note", "blotted")
    v.run("--compare", "ER-0001", "--parent", MUM, "--absent", "--note", "not named")
    check(not v.passes(), "unclear does not pass")
    check(v.read("ER-0001", reading())[0] == 0, "unclear earns a second reading")
    v.dad("ER-0001")
    check(v.passes(), "unclear and then named passes")
    check(v.read("ER-0001", reading())[0] == 2, "there is never a third")
with vault() as v:
    v.prepare(parents=(DAD,))
    v.read("ER-0001", reading("Carlo Example"))
    v.run("--compare", "ER-0001", "--parent", DAD, "--different", "--note", "reads Carlo")
    v.read("ER-0001", reading())
    v.dad("ER-0001")
    check(not v.passes(), "different and then named is a conflict, not a pass")
    v.prepare("--again", "another try", parents=(DAD,))
    v.read("ER-0002", reading())
    v.dad("ER-0002")
    check(not v.passes(), "a new case on the same image does not wash it out")
    v.prepare(parents=(DAD,), image="two.png")
    v.read("ER-0003", reading())
    v.dad("ER-0003")
    check(v.passes(), "a different record image can still prove the link")

print("== the reader process")
with vault() as v, tempfile.TemporaryDirectory() as tools:
    v.prepare()
    fake = os.path.join(tools, "claude")
    answer = {"type": "result", "is_error": False, "result": json.dumps(reading())}

    def install(init_tools, result):
        with open(fake, "w", encoding="utf-8") as fh:
            fh.write(f"#!{sys.executable}\nimport sys, os, json\n"
                     f"json.dump([sys.argv[1:], os.listdir('.'), sys.stdin.read()], "
                     f"open({os.path.join(tools, 'seen')!r}, 'w'))\n"
                     f"print(json.dumps({{'type': 'system', 'subtype': 'init', "
                     f"'tools': {init_tools!r}, 'mcp_servers': [], 'model': 'm'}}))\n"
                     f"print({json.dumps(result)!r})\n")
        os.chmod(fake, 0o755)
    page = os.path.join(tools, "view.jpg")
    with open(page, "wb") as fh:
        fh.write(b"picture")
    saved, views = os.environ["PATH"], E.make_views
    os.environ["PATH"] = tools + os.pathsep + saved
    E.make_views = lambda *a: [page]
    size = os.path.getsize(os.path.join(v.path, E.LOG_NAME))
    try:
        install(["Read"], answer)
        check(v.run("--read", "ER-0001")[0] == 2, "a reader that was given a tool is rejected")
        install([], {"type": "result", "is_error": True, "result": "Failed to authenticate"})
        code, text = v.run("--read", "ER-0001")
        check(code == 2 and "claude auth login" in text, "a failed sign-in says what to do")
        install([], {**answer, "result": "I cannot read this."})
        check(v.run("--read", "ER-0001")[0] == 2, "an answer that is not a reading is rejected")
        check(os.path.getsize(os.path.join(v.path, E.LOG_NAME)) == size, "no failure was logged")
        install([], answer)
        E.account_local_part = lambda: "jexample"
        code, text = v.run("--read", "ER-0001")
        check(code == 0, "a good answer is logged")
        check("email address resembles" in text, "a surname in the account's address is flagged")
        with open(os.path.join(v.path, E.LOG_NAME), encoding="utf-8") as fh:
            check("jexample" not in fh.read(), "the address itself is not stored")
        with open(os.path.join(tools, "seen"), encoding="utf-8") as fh:
            argv, listing, sent = json.load(fh)
        check(listing == [] and argv[argv.index("--tools") + 1] == "" and "--safe-mode" in argv,
              "it starts in an empty folder, with no tools and no settings")
        blob = " ".join(argv) + sent
        check(not any(w in blob for w in ("Example", "Giovanni", "Pietro", "one.png", "birth act",
                                          KID, DAD, v.path)),
              "no name, id, file name or record description is sent")
        check(NOTE in sent and WHERE in sent, "the source note and the pointer are sent")
    finally:
        os.environ["PATH"], E.make_views = saved, views

print("== verify_edges")
with vault() as v:
    spec = os.path.join(v.path, "spec.json")
    with open(spec, "w", encoding="utf-8") as fh:
        json.dump({KID: {"parents": [DAD, MUM], "spouse": [WIFE]}}, fh)
    v.prepare()
    v.read("ER-0001", reading())
    v.dad("ER-0001")
    code, text = v.script("verify_edges.py", spec, "--apply")
    check(code == 0 and f"parents: '[{DAD}, {MUM}?]'" in v.text(),
          "the parent that was read loses the mark; the other keeps it")
    check("WITHHELD: 1" in text, "and the one withheld is named")
    check(f"spouse: '[{WIFE}]'" in v.text(), "a spouse link still applies")
with vault(f", parents: '[{DAD}?]', adjudicated: '[{DAD}]', adjudicated_why: hedge") as v:
    v.prepare(parents=(DAD,))
    v.read("ER-0001", reading())
    v.dad("ER-0001")
    with open(os.path.join(v.path, "spec.json"), "w", encoding="utf-8") as fh:
        json.dump({KID: {"parents": [DAD]}}, fh)
    v.script("verify_edges.py", os.path.join(v.path, "spec.json"), "--apply")
    check(v.passes() and f"parents: '[{DAD}?]'" in v.text(), "a scholarly hedge outlasts a pass")
with vault(f", parents: '[{DAD}]'") as v:
    with open(os.path.join(v.path, "spec.json"), "w", encoding="utf-8") as fh:
        json.dump({KID: {"parents": [DAD, MUM]}}, fh)
    v.script("verify_edges.py", os.path.join(v.path, "spec.json"), "--apply")
    check(f"parents: '[{DAD}, {MUM}?]'" in v.text(),
          "an old unmarked link is left alone, and a new one is added with a mark")

print("== the commit check")


def staged(v):
    v.git("add", "-A")
    return v.script("edge_mark_audit.py")


with vault(f", parents: '[{DAD}, {MUM}?]', spouse: '[{WIFE}?]'") as v:
    v.git("init", "-q")
    check(staged(v)[0] == 0, "a first commit has nothing to compare with")
    v.git("commit", "-qm", "x")
    old = v.text()
    v.write("Family_Tree.md", "# Tree\n")
    v.write("Family_Tree_Moved.md", old.replace(f"spouse: '[{WIFE}?]'", f"spouse: '[{WIFE}]'"))
    code, text = staged(v)
    check(code == 0, "a moved entry, an old unmarked parent and a spouse are not findings")
    v.write("Family_Tree_Moved.md", old.replace(f"{MUM}?", MUM))
    code, text = staged(v)
    check(code == 1 and "MARK_REMOVED" in text and MUM in text and DAD not in text,
          "a mark removed by hand is caught, and only that one")
    v.write("Family_Tree_Moved.md", old.replace(
        f"id: {WIFE},", f"id: {WIFE}, parents: '[{DAD}]',"))
    code, text = staged(v)
    check(code == 1 and "NEW_UNMARKED" in text, "a new link without a mark is caught")
with vault() as v:
    v.git("init", "-q")
    v.git("add", "-A")
    v.git("commit", "-qm", "x")
    v.prepare()
    v.read("ER-0001", reading())
    v.dad("ER-0001")
    v.write("Family_Tree.md", v.text().replace(f"{DAD}?", DAD))
    v.git("add", "Family_Tree.md")
    check(v.script("edge_mark_audit.py")[0] == 1, "evidence that is not staged does not count")
    check(staged(v)[0] == 0, "with the log staged it passes")
    v.git("commit", "-qm", "y")
    v.write(E.LOG_NAME, "")
    code, text = staged(v)
    check(code == 1 and "LOG_REWRITTEN" in text, "rewriting the log is caught")

if FAILS:
    print(f"\n{len(FAILS)} FAILED: " + "; ".join(FAILS))
    sys.exit(1)
print("\nall passed")
