#!/usr/bin/env python3
"""Run every script test the way GitHub does, before you push.

  python3 scripts/run_tests.py

It copies the repo's files (committed or not, but never ignored ones) into a temporary
Git repo, sets no vault, and runs in parallel:

  * scripts/validate-repo and the Ruby tests, once
  * every scripts/test_*.py twice: without PyYAML, and with it

WHY TWICE. PyYAML is optional here, and the two readers must agree. On 28 DEC 2026 a
date came back as text without it and as a date object with it. The Mac had no PyYAML
and GitHub did, so only GitHub's run failed. A test that needed a vault had been
hiding it, because that run stops at the first failure.

A setup that could not be run is reported as NOT COVERED and fails: a missing half is
not a pass. The PyYAML half uses the repo's own `.venv` (create it with `uv sync`).
GitHub runs Linux, so a difference between systems can still slip through.

Exit 0 only if everything ran and passed.
"""
import concurrent.futures as cf
import os
import shutil
import subprocess
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VENV_PYTHON = os.path.join(ROOT, ".venv", "bin", "python")
WORKERS = min(8, os.cpu_count() or 2)


def clean_env():
    """No vault, and no GIT_* from a hook that would point the tests at this repo."""
    return {k: v for k, v in os.environ.items()
            if k != "AUTORESEARCH_VAULT" and not k.startswith("GIT_")}


def has_yaml(python):
    """True / False, or None if this Python cannot be started."""
    try:
        r = subprocess.run([python, "-c", "import importlib.util as u; print(bool(u.find_spec('yaml')))"],
                           capture_output=True, text=True, env=clean_env())
    except OSError:
        return None
    return r.stdout.strip() == "True" if r.returncode == 0 else None


def copy_repo(dest):
    env = clean_env()
    names = subprocess.run(["git", "-C", ROOT, "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
                           check=True, capture_output=True, env=env).stdout.decode("utf-8").split("\0")
    for name in filter(None, names):
        src = os.path.join(ROOT, name)
        if os.path.isfile(src):  # a file deleted but not yet committed is left out
            os.makedirs(os.path.dirname(os.path.join(dest, name)), exist_ok=True)
            shutil.copy2(src, os.path.join(dest, name))
    for args in (["init", "-q"], ["add", "-A"],
                 ["-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false",
                  "-c", "core.hooksPath=/dev/null", "commit", "-qm", "copy"]):
        subprocess.run(["git", "-C", dest, *args], check=True, env=env)


def run(job):
    label, cmd, cwd = job
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, errors="replace", env=clean_env())
    return label, r.returncode, r.stdout + r.stderr


def main():
    start = time.time()
    pythons = {"without PyYAML": next((p for p in (sys.executable, "/usr/bin/python3") if has_yaml(p) is False), None),
               "with PyYAML": next((p for p in (VENV_PYTHON, sys.executable) if has_yaml(p)), None)}
    with tempfile.TemporaryDirectory(prefix="run-tests-") as d:
        copy_repo(d)
        names = sorted(os.listdir(os.path.join(d, "scripts")))
        tests = [n for n in names if n.startswith("test_") and n.endswith(".py")]
        jobs = [("validate-repo", ["ruby", "scripts/validate-repo"], d)]
        jobs += [(n, ["ruby", "scripts/" + n], d) for n in names if n.startswith("test_") and n.endswith(".rb")]
        jobs += [("tests/test_repo_scripts.rb", ["ruby", "tests/test_repo_scripts.rb"], d)]
        for setup, python in pythons.items():
            if python:
                jobs += [(f"{n} ({setup})", [python, "scripts/" + n], d) for n in tests]
        with cf.ThreadPoolExecutor(WORKERS) as pool:
            results = list(pool.map(run, jobs))
    failed = [r for r in results if r[1]]
    for label, code, output in failed:
        print(f"=== FAILED {label} (exit {code})\n{output[-1500:].rstrip()}\n")
    missing = [setup for setup, python in pythons.items() if not python]
    for setup in missing:
        print(f"=== NOT COVERED: {setup}. " + ("Run `uv sync` first." if setup == "with PyYAML"
              else "Every Python found here has PyYAML."))
    print(f"run_tests: {len(results) - len(failed)} of {len(results)} passed, "
          f"{len(tests)} Python tests x {len(pythons) - len(missing)} setups, {time.time() - start:.0f}s"
          + ("" if failed or missing else " - ok"))
    return 1 if failed or missing else 0


if __name__ == "__main__":
    sys.exit(main())
