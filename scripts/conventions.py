#!/usr/bin/env python3
"""Check a pull request against the contribution conventions.

- The branch has a gitflow name and targets the right branch.
- Every pull request but a release or a back-merge links the issue it solves ("Closes #12").
- The title and every commit follow commitlint.config.mjs.

Usage:  conventions.py BASE HEAD     pull request data in HEAD_REF, BASE_REF, PR_TITLE, PR_BODY
        conventions.py --self-test   prove the rules, and that the local hook and CI agree
Exit:   0 clean, 1 findings, 2 the check could not run.
"""

import os
import re
import shlex
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RULES = "https://github.com/Univers42/playground/blob/develop/.github/CONTRIBUTING.md#ramas-y-mensajes-de-commit"
COMMITLINT = [*shlex.split(os.environ.get("COMMITLINT", "npx --yes @commitlint/cli@21.3.0")),
              "--config", str(ROOT / "commitlint.config.mjs"), "--color=false"]

TARGET = {"feature": "develop", "bugfix": "develop", "hotfix": "main", "release": "main"}
BRANCH = re.compile(r"(?:feature|bugfix|hotfix)/[a-z0-9]+(?:[.-][a-z0-9]+)*|release/\d+\.\d+\.\d+")
CLOSES = re.compile(r"\b(?:close[sd]?|fix(?:e[sd])?|resolve[sd]?) #\d+\b", re.IGNORECASE)
PROBLEM = re.compile(r"^✖\s+(.+\[[\w-]+\])$", re.MULTILINE)
EMPTY = ("[type-empty]", "[scope-empty]", "[subject-empty]")
NO_HEADER = ("the first line must read 'type(scope): Description', for example "
             "'docs(readme): Corrige la fecha de la batalla de Lodi' [header-format]")


class CannotRun(Exception):
    pass


def branch_problems(head: str, base: str) -> list[str]:
    if (head, base) == ("main", "develop"):
        return []  # bring a release or a hotfix back into develop
    if not BRANCH.fullmatch(head):
        return [f"'{head}' is not a gitflow branch name: use feature/<topic>, bugfix/<topic>, hotfix/<topic> "
                "or release/<x.y.z>, in lowercase with hyphens"]
    kind = head.partition("/")[0]
    return [] if base == TARGET[kind] else [f"{kind}/ branches merge into {TARGET[kind]}, not into {base}"]


def needs_issue(head: str) -> bool:
    """Every pull request names its issue, except releases and back-merges, which only move work along."""
    return head != "main" and not head.startswith("release/")


def lint(message: str) -> list[str]:
    try:
        run = subprocess.run(COMMITLINT, input=message, capture_output=True, text=True, timeout=180, check=False)
    except (OSError, subprocess.TimeoutExpired) as error:
        raise CannotRun(f"commitlint did not run: {error}") from error
    problems = PROBLEM.findall(run.stdout)
    if run.returncode and not problems:
        raise CannotRun(f"commitlint failed without a verdict: {(run.stderr or run.stdout).strip()[-300:]}")
    if any(p.endswith(EMPTY[0]) for p in problems):  # no "type(scope):" at all: one message, not three
        problems = [NO_HEADER, *(p for p in problems if not p.endswith(EMPTY))]
    return problems


def commits(base: str, head: str) -> list[tuple[str, str]]:
    """The commits to judge. Those already in main are published and cannot be rewritten, so a back-merge
    of main into develop never judges them again."""
    log = subprocess.run(["git", "log", "--no-merges", "--reverse", "--format=%h%x00%B%x1e", f"{base}..{head}",
                          "^origin/main"], capture_output=True, text=True, check=False)
    if log.returncode:
        raise CannotRun(f"git log failed: {log.stderr.strip()}")
    return [tuple(record.strip("\n").split("\x00", 1)) for record in log.stdout.split("\x1e") if record.strip()]


def escape(value: str) -> str:  # contributor text must never become a workflow command
    return value.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")


def check(base: str, head: str) -> int:
    head_ref, base_ref = os.environ["HEAD_REF"], os.environ["BASE_REF"]
    found = [("branch", p) for p in branch_problems(head_ref, base_ref)]
    if needs_issue(head_ref) and not CLOSES.search(os.environ.get("PR_BODY") or ""):
        found.append(("description", "say which issue this solves: write 'Closes #<number>' in the description"))
    found += [("title", p) for p in lint(os.environ["PR_TITLE"])]
    for sha, message in commits(base, head):
        found += [(f"commit {sha}", p) for p in lint(message)]
    for where, problem in found:
        print(f"::error title=Conventions ({where})::{escape(problem)}")
    print(f"{len(found)} problem(s). Rules: {RULES}" if found else "The pull request follows the conventions.")
    return 1 if found else 0


def hook_accepts(message: str) -> bool:
    env = {k: v for k, v in os.environ.items() if k not in ("SKIP_COMMIT_MSG", "GIT_PUBLISH")}
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as file:
        file.write(message + "\n")
    try:
        run = subprocess.run(["sh", str(ROOT / ".githooks/commit-msg"), file.name], cwd=ROOT, env=env,
                             capture_output=True, text=True, timeout=30, check=False)
    finally:
        os.unlink(file.name)
    return run.returncode == 0


def self_test() -> int:
    branches = {
        ("feature/12-fecha-de-lodi", "develop"): True, ("bugfix/enlace-roto", "develop"): True,
        ("release/1.2.0", "main"): True, ("hotfix/1.2.1", "main"): True, ("main", "develop"): True,
        ("feature/Fecha", "develop"): False, ("fix-typo", "develop"): False, ("patch-1", "develop"): False,
        ("feature/estilos", "main"): False, ("release/next", "main"): False, ("develop", "main"): False,
        ("feature/a--b", "develop"): False, ("hotfix/fecha", "develop"): False,
    }
    messages = {
        "docs(readme): Corrige la fecha de la batalla de Lodi": True,
        "style(css): Give the campaign cards more breathing room\n\nThe cards touched on narrow screens.": True,
        "update": False,
        "Update README.md": False,
        "docs: Corrige la fecha de la batalla de Lodi": False,
        "docs(readme): corrige la fecha de la batalla de Lodi": False,
        "docs(readme): Corrige la fecha": False,
        "docs(readme): Corrige la fecha de la batalla de Lodi.": False,
        "wip(readme): Corrige la fecha de la batalla de Lodi": False,
        "feat(game): Add a temporary scoreboard for the seminar": False,
        "fixup! docs(readme): Corrige la fecha de la batalla de Lodi": False,
    }
    failures = [f"branch {head} -> {base}: expected {'pass' if ok else 'fail'}"
                for (head, base), ok in branches.items() if (not branch_problems(head, base)) != ok]
    for text, ok in (("Closes #12", True), ("fixes #3 and more", True), ("Issue 12", False), ("closes#12", False)):
        if bool(CLOSES.search(text)) != ok:
            failures.append(f"issue link {text!r}: expected {'found' if ok else 'missing'}")
    for head, ok in (("patch-1", True), ("bugfix/enlace-roto", True), ("release/1.2.0", False), ("main", False)):
        if needs_issue(head) != ok:
            failures.append(f"branch {head}: expected the issue link to be {'required' if ok else 'optional'}")
    if commits("origin/main~1", "origin/main"):
        failures.append("a commit already in main must not be judged again")
    if lint("update") != [NO_HEADER]:
        failures.append("a message without 'type(scope):' must get exactly one problem, the header format")
    for message, ok in messages.items():
        verdicts = {"commitlint": not lint(message), "hook": hook_accepts(message)}
        failures += [f"{tool} {'rejects' if ok else 'accepts'} {message.splitlines()[0]!r}"
                     for tool, accepted in verdicts.items() if accepted != ok]
    for failure in failures:
        print(f"::error title=Conventions (self-test)::{escape(failure)}")
    checks = len(branches) + 4 + 4 + 1 + 1 + 2 * len(messages)
    print(f"self-test: {checks - len(failures)}/{checks} checks passed")
    return 2 if failures else 0


def main(argv: list[str]) -> int:
    try:
        if argv == ["--self-test"]:
            return self_test()
        if len(argv) == 2:
            return check(*argv)
        print(__doc__, file=sys.stderr)
        return 2
    except (CannotRun, KeyError) as error:
        print(f"::error title=Conventions (could not run)::{escape(str(error))}")
        return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
