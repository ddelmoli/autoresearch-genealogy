#!/usr/bin/env python3
"""The SessionStart banner must arrive in time, fit, and never hide a slow check.

Measured 28 DEC 2026: the audit took 32 s and printed 13 KB. Claude Code started the
session after about 5 s and cut long banners to a 2 KB preview, so a sitting opened
with no gate values although every check had run. Pinned here:
  * --hook prints before its deadline even when one check is slow
  * a check without a value is NAMED as still running, never shown as clean
  * the banner stays under the byte limit, with a pointer to the whole report
  * the slow check still finishes, into .claude/last_audit.txt
  * the plain form waits for everything

It runs the real script in a throwaway project whose checks are stubs.
"""
import json
import os
import re
import shutil
import subprocess
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "session_audit.sh")
SLOW = "harvest_sources.py"
SLEEP = 4


def build(root):
    text = open(SRC, encoding="utf-8").read()
    os.makedirs(os.path.join(root, "scripts"))
    os.makedirs(os.path.join(root, "vault"))
    shutil.copy(SRC, os.path.join(root, "scripts", "session_audit.sh"))
    with open(os.path.join(root, "vault", ".autoresearch.json"), "w") as f:
        f.write("{}")
    with open(os.path.join(root, "vault", ".audit_baseline.txt"), "w", encoding="utf-8") as f:
        f.write("BASELINE FIRST LINE\n" + "expected \u26a0 value\n" * 340)
    # Every line a stub prints matches its own pattern: take the literal words.
    checks = re.findall(r'check\("([\w-]+)", run, "([\w.]+)",\s*r"(.*?)"', text)
    assert len(checks) > 30, len(checks)
    words = {}
    for label, script, pat in checks:
        words.setdefault(script, []).append(re.sub(r"\\\\", "", pat.split("|")[0]).replace("\\", ""))
    for script, pats in words.items():
        with open(os.path.join(root, "scripts", script), "w") as f:
            if script == SLOW:
                f.write(f"import time; time.sleep({SLEEP})\n")
            for p in pats:
                f.write(f"print({p + ' stub ' + 'x' * 600!r})\n")
    return re.findall(r'check\("([\w-]+)"', text)


def run(root, *args, deadline="1.5"):
    env = dict(os.environ, AUTORESEARCH_VAULT=os.path.join(root, "vault"),
               CLAUDE_PROJECT_DIR=root, AUDIT_HOOK_DEADLINE=deadline)
    t = time.time()
    r = subprocess.run(["bash", os.path.join(root, "scripts", "session_audit.sh"), *args],
                       capture_output=True, text=True, env=env, timeout=60)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)["hookSpecificOutput"]["additionalContext"], time.time() - t


root = tempfile.mkdtemp()
try:
    labels = build(root)
    last = os.path.join(root, ".claude", "last_audit.txt")

    # A machine under load may miss the short deadline on the quick stubs, so only the
    # slow one is asserted absent; the time bound is what matters.
    ctx, took = run(root, "--hook")
    assert took < SLEEP, f"the hook waited for the slow check ({took:.1f} s)"
    size = len(ctx.encode("utf-8"))
    assert size <= 9000, f"banner is {size} bytes"
    m = re.search(r"STILL RUNNING, NO VALUE YET: ([^.]*)\.", ctx)
    assert m and "recipe-s" in m.group(1), ctx[:400]
    assert "recipe-s -> " not in ctx, "a check with no value was printed as if it had one"
    assert "AUDIT COMPLETE" not in open(last, encoding="utf-8").read().splitlines()[0]
    print(f"hook banner in {took:.1f} s, {size} bytes, slow check named as running")

    end = time.time() + 30
    while time.time() < end and "AUDIT COMPLETE" not in open(last, encoding="utf-8").read():
        time.sleep(0.1)
    whole = open(last, encoding="utf-8").read()
    missing = [k for k in labels if f"{k} -> " not in whole]
    assert whole.startswith("AUDIT COMPLETE") and not missing, missing
    print("the rest finished into last_audit.txt")

    ctx, took = run(root)
    assert took >= SLEEP and all(f"{k} -> " in ctx for k in labels)
    assert "STILL RUNNING" not in ctx and "[cut;" not in ctx
    order = [ctx.index(f"|| {k} -> ") for k in labels]
    assert order == sorted(order), "checks printed out of order"
    print("the plain form waits for every check and keeps the order")
finally:
    shutil.rmtree(root, ignore_errors=True)
print("test_session_audit_hook: ok")
