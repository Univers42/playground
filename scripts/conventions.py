#!/usr/bin/env python3
"""Check a pull request against the contribution conventions.

- The branch has a gitflow name and targets the right branch.
- Every pull request but a release or a back-merge links the issue it solves ("Closes #12").
- The title and every commit follow .github/commitlint.config.mjs.

Usage:  conventions.py BASE HEAD     pull request data in HEAD_REF, BASE_REF, PR_TITLE, PR_BODY
        conventions.py --local       before a push: your branch and the commits it would bring (make check)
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
              "--config", str(ROOT / ".github/commitlint.config.mjs"), "--color=false"]

TARGET = {"feature": "develop", "bugfix": "develop", "hotfix": "main", "release": "main"}
BRANCH = re.compile(r"(?:feature|bugfix|hotfix)/[a-z0-9]+(?:[.-][a-z0-9]+)*|release/\d+\.\d+\.\d+")
CLOSES = re.compile(r"\b(?:close[sd]?|fix(?:e[sd])?|resolve[sd]?) #\d+\b", re.IGNORECASE)
PROBLEM = re.compile(r"^✖\s+(.+\[[\w-]+\])$", re.MULTILINE)
EMPTY = ("[type-empty]", "[scope-empty]", "[subject-empty]")
NO_HEADER = ("the first line must read 'type(scope): Description', for example "
             "'docs(readme): Corrige la fecha de la batalla de Lodi' [header-format]")
FIXES = {  # how to repair each kind of problem, printed once under the list
    "branch": "rename it with git branch -m feature/<topic>; an open pull request cannot change branch, so open a new one",
    "description": "edit the description of the pull request on GitHub; the check runs again by itself",
    "title": "edit the title of the pull request on GitHub so that it reads like a commit message",
    "commit": "reword it with git commit --amend (last commit) or git rebase -i <base> (older ones), "
              "then git push --force-with-lease",
}
ACTIONS = os.environ.get("GITHUB_ACTIONS") == "true"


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


def git(*args: str) -> str:
    run = subprocess.run(["git", *args], capture_output=True, text=True, timeout=60, check=False)
    if run.returncode:
        raise CannotRun(f"git {args[0]} failed: {run.stderr.strip()}")
    return run.stdout.strip()


def commits(base: str, head: str, published: str = "origin/main") -> list[tuple[str, str]]:
    """The commits to judge. Those already in main are published and cannot be rewritten, so a back-merge
    of main into develop never judges them again."""
    log = git("log", "--no-merges", "--reverse", "--format=%h%x00%B%x1e", f"{base}..{head}", f"^{published}")
    return [tuple(record.strip("\n").split("\x00", 1)) for record in log.split("\x1e") if record.strip()]


def escape(value: str) -> str:  # contributor text must never become a workflow command
    return value.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")


def say(where: str, problem: str) -> None:
    """One problem: an annotation on GitHub, a plain line in a terminal."""
    print(f"::error title=Conventions ({where})::{escape(problem)}" if ACTIONS else f"✖ {where}: {problem}")


def report(found: list[tuple[str, str]], clean: str) -> int:
    for where, problem in found:
        say(where, problem)
    for kind in dict.fromkeys(where.split()[0] for where, _ in found):
        if kind in FIXES:
            print(f"  To fix the {kind}: {FIXES[kind]}")
    print(f"{len(found)} problem(s). Rules: {RULES}" if found else clean)
    return 1 if found else 0


def commit_problems(message: str) -> list[str]:
    problems = lint(message)
    if not problems and not hook_accepts(message):
        problems.append("the repository commit-msg hook rejected this message")
    return problems


def check(base: str, head: str) -> int:
    head_ref, base_ref = os.environ["HEAD_REF"], os.environ["BASE_REF"]
    found = [("branch", p) for p in branch_problems(head_ref, base_ref)]
    if needs_issue(head_ref) and not CLOSES.search(os.environ.get("PR_BODY") or ""):
        found.append(("description", "say which issue this solves: write 'Closes #<number>' in the description"))
    found += [("title", p) for p in lint(os.environ["PR_TITLE"])]
    for sha, message in commits(base, head):
        found += [(f"commit {sha}", p) for p in commit_problems(message)]
    return report(found, "The pull request follows the conventions.")


def local(head: str, revision: str) -> int:
    """Before a push: the branch name and the commits a pull request would bring. Its title and its
    'Closes #<number>' do not exist yet; CI checks them on the pull request."""
    target = TARGET.get(head.partition("/")[0], "develop")
    refs = set(git("for-each-ref", "--format=%(refname:short)", "refs/remotes").split())
    remote = next((name for name in ("upstream", "origin") if f"{name}/{target}" in refs), None)
    if not remote:
        raise CannotRun(f"there is no upstream/{target} to compare with. Run: git fetch upstream (if git says "
                        "upstream does not exist: git remote add upstream https://github.com/Univers42/playground.git)")
    if head in ("", "develop", "main"):
        found = [(head or "HEAD", "work on a branch of your own: git switch -c feature/<topic> takes your changes along")]
    else:
        found = [("branch", p) for p in branch_problems(head, target)]
    base = git("merge-base", f"{remote}/{target}", revision)
    mine = commits(base, revision, f"{remote}/main" if f"{remote}/main" in refs else base)
    found += [(f"commit {sha}", p) for sha, message in mine for p in commit_problems(message)]
    return report(found, f"Branch {head} and its {len(mine)} new commit(s) follow the conventions. The title "
                         "and 'Closes #<number>' are checked on the pull request.")


def pre_push() -> int:
    updates = [line.split() for line in sys.stdin]
    for _, _, destination, _ in updates:
        if destination in ("refs/heads/main", "refs/heads/develop"):
            say("push", f"{destination} requires a pull request. Push your topic branch instead.")
            return 1
    for _, revision, destination, _ in updates:
        if destination.startswith("refs/heads/") and revision.strip("0"):
            status = local(destination[len("refs/heads/"):], revision)
            if status:
                return status
    return 0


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
        say("self-test", failure)
    checks = len(branches) + 4 + 4 + 1 + 1 + 2 * len(messages)
    print(f"self-test: {checks - len(failures)}/{checks} checks passed")
    return 2 if failures else 0


def main(argv: list[str]) -> int:
    try:
        if argv == ["--self-test"]:
            return self_test()
        if argv == ["--local"]:
            return local(git("branch", "--show-current"), "HEAD")
        if argv == ["--pre-push"]:
            return pre_push()
        if len(argv) == 2:
            return check(*argv)
        print(__doc__, file=sys.stderr)
        return 2
    except (CannotRun, KeyError) as error:
        say("could not run", str(error))
        return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
