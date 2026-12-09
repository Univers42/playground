#!/usr/bin/env python3
"""Score the contribution game and print the scoreboard as Markdown.

Reads the repository named in GH_REPO with the GitHub CLI and changes nothing: the workflow publishes
the output. Bots and the logins in GAME_ORGANIZERS (comma-separated) do not play. Every run recomputes
the whole board from GitHub itself, so there is no state to corrupt or to forge.

Usage:  game.py              print the scoreboard
        game.py --self-test  prove the scoring on a small made-up repository
"""

import json
import os
import subprocess
import sys
from collections import defaultdict
from collections.abc import Iterator
from datetime import UTC, datetime

# key: (points, items that count at most, badge, action). A cap stops farming; None means no cap.
RULES = {
    "fork": (1, 1, "🍴", "Crear una copia del repositorio"),
    "star": (1, 1, "⭐", "Marcar el repositorio con una estrella"),
    "issue": (2, 5, "📝", "Abrir una incidencia"),
    "comment": (1, 10, "💬", "Comentar una incidencia o solicitud de cambios (una vez por hilo)"),
    "pr": (3, 5, "🔀", "Abrir una solicitud de cambios"),
    "caught": (2, 5, "🪤", "Conseguir que una comprobación detecte un error en una propuesta"),
    "red_green": (5, 3, "🚦", "Corregir una propuesta que tenía comprobaciones fallidas"),
    "merged": (10, None, "🏁", "Conseguir que se fusione una solicitud de cambios"),
    "review": (3, 5, "👀", "Revisar una solicitud ajena (una vez por solicitud)"),
    "wiki": (2, 5, "📖", "Editar la wiki"),
    "discussion": (2, 3, "🗣️", "Abrir un debate"),
    "reply": (1, 5, "🤝", "Comentar en un debate (una vez por debate)"),
    "answer": (5, None, "✅", "Escribir la respuesta aceptada a una pregunta"),
    "hole": (15, None, "🕳️", "Detectar un fallo del control que la organización reconozca con la etiqueta `hole-found`"),
}
RED = {"FAILURE", "ERROR"}
ACTOR = "author { __typename login }"
QUERIES = {
    "issues": f"""issues(first: 100, after: $endCursor) {{ pageInfo {{ hasNextPage endCursor }} nodes {{
        number {ACTOR} labels(first: 20) {{ nodes {{ name }} }} comments(first: 100) {{ nodes {{ {ACTOR} }} }} }} }}""",
    "pullRequests": f"""pullRequests(first: 50, after: $endCursor) {{ pageInfo {{ hasNextPage endCursor }} nodes {{
        number merged {ACTOR} labels(first: 20) {{ nodes {{ name }} }} comments(first: 100) {{ nodes {{ {ACTOR} }} }}
        reviews(first: 100) {{ nodes {{ {ACTOR} }} }}
        commits(last: 50) {{ nodes {{ commit {{ statusCheckRollup {{ state }} }} }} }} }} }}""",
    "discussions": f"""discussions(first: 50, after: $endCursor) {{ pageInfo {{ hasNextPage endCursor }} nodes {{
        number {ACTOR} answer {{ {ACTOR} }} comments(first: 50) {{ nodes {{ {ACTOR} }} }} }} }}""",
}


def gh(*args: str) -> list:
    run = subprocess.run(["gh", "api", "--paginate", "--slurp", *args], capture_output=True, text=True,
                         timeout=120, check=False)
    if run.returncode:
        raise ValueError(f"gh api {args[0]} failed: {run.stderr.strip()[-300:]}")
    return json.loads(run.stdout)


def fetch(repo: str) -> dict:
    owner, name = repo.split("/")
    data = {}
    for connection, body in QUERIES.items():
        query = ("query($owner: String!, $name: String!, $endCursor: String) "
                 f"{{ repository(owner: $owner, name: $name) {{ {body} }} }}")
        pages = gh("graphql", "-f", f"owner={owner}", "-f", f"name={name}", "-f", f"query={query}")
        data[connection] = [node for page in pages for node in page["data"]["repository"][connection]["nodes"]]
    data["forks"] = [fork["owner"] for page in gh(f"repos/{repo}/forks?per_page=100") for fork in page]
    # A wiki edit leaves no trace in the API, and a workflow's token may not list stargazers (HTTP 403):
    # both are read from the runs of this workflow they triggered. Stars given before it existed do not count.
    for key, event in (("stars", "watch"), ("wiki", "gollum")):
        runs = gh(f"repos/{repo}/actions/workflows/game.yml/runs?event={event}&per_page=100")
        data[key] = [{"id": run["id"], "actor": run["actor"]} for page in runs for run in page["workflow_runs"]]
    return data


def thread_actions(node: dict, opened: str, commented: str) -> Iterator[tuple]:
    """Who opened an issue, pull request or discussion, whether it found a hole, and who commented on it."""
    number = node["number"]
    yield node["author"], opened, number
    if any(label["name"] == "hole-found" for label in node.get("labels", {}).get("nodes", [])):
        yield node["author"], "hole", number
    for comment in node["comments"]["nodes"]:
        yield comment["author"], commented, number


def pr_actions(pr: dict) -> Iterator[tuple]:
    number, author = pr["number"], pr["author"]
    states = [(c["commit"]["statusCheckRollup"] or {}).get("state") for c in pr["commits"]["nodes"]]
    if RED & set(states):
        yield author, "caught", number
        if states[-1] == "SUCCESS":
            yield author, "red_green", number
    if pr["merged"]:
        yield author, "merged", number
    for review in pr["reviews"]["nodes"]:
        if (review["author"] or {}).get("login") != (author or {}).get("login"):
            yield review["author"], "review", number


def actions(data: dict) -> Iterator[tuple]:
    yield from ((owner, "fork", 0) for owner in data["forks"])
    yield from ((run["actor"], "star", 0) for run in data["stars"])
    yield from ((run["actor"], "wiki", run["id"]) for run in data["wiki"])
    for issue in data["issues"]:
        yield from thread_actions(issue, "issue", "comment")
    for pr in data["pullRequests"]:
        yield from thread_actions(pr, "pr", "comment")
        yield from pr_actions(pr)
    for discussion in data["discussions"]:
        yield from thread_actions(discussion, "discussion", "reply")
        if discussion["answer"]:
            yield discussion["answer"]["author"], "answer", discussion["number"]


def tally(data: dict, organizers: set[str]) -> dict[str, dict[str, set]]:
    """Per player, the distinct items behind each action: a second comment in the same thread adds nothing."""
    seen: dict[str, dict[str, set]] = defaultdict(lambda: defaultdict(set))
    for actor, key, item in actions(data):
        kind = (actor or {}).get("__typename") or (actor or {}).get("type")
        if kind == "User" and actor["login"].lower() not in organizers:
            seen[actor["login"]][key].add(item)
    return seen


def points(actions: dict[str, set]) -> int:
    return sum(RULES[key][0] * min(len(items), RULES[key][1] or len(items)) for key, items in actions.items())


def render(seen: dict[str, dict[str, set]], repo_url: str, footer: str) -> str:
    board = sorted(seen.items(), key=lambda player: (-points(player[1]), player[0].lower()))
    lines = ["# 🏆 Clasificación", "",
             "Las actividades del seminario suman puntos. Un bot actualiza esta incidencia unos minutos después de cada "
             f"actividad. Consulta las [reglas del juego]({repo_url}/blob/develop/.github/CONTRIBUTING.md#el-juego) y la "
             f"[wiki]({repo_url}/wiki/Contribution-Game).", "",
             "| Puesto | Participante | Puntos | Insignias |", "|--:|---|--:|---|"]
    rank, previous = 0, None
    for place, (login, actions) in enumerate(board, start=1):
        score = points(actions)
        rank = rank if score == previous else place
        previous = score
        badges = " ".join(badge for key, (_, _, badge, _) in RULES.items() if actions.get(key))
        lines.append(f"| {rank} | [{login}](https://github.com/{login}) | {score} | {badges} |")
    if not board:
        lines.append("| | Aún no hay participantes. Anímate a jugar. | | |")
    lines += ["", "<details><summary>Cómo se calculan los puntos</summary>", "",
              "| Insignia | Actividad | Puntos | Máximo de veces |", "|---|---|--:|--:|"]
    lines += [f"| {badge} | {action} | {value} | {cap or 'sin límite'} |" for value, cap, badge, action in RULES.values()]
    lines += ["", "</details>", "", footer]
    return "\n".join(lines) + "\n"


def self_test() -> int:
    def user(login: str) -> dict:
        return {"__typename": "User", "login": login}

    def pr(number: int, author: str, states: list, merged: bool = False, reviewers: tuple = ()) -> dict:
        return {"number": number, "author": user(author), "merged": merged, "labels": {"nodes": []},
                "comments": {"nodes": []}, "reviews": {"nodes": [{"author": user(r)} for r in reviewers]},
                "commits": {"nodes": [{"commit": {"statusCheckRollup": {"state": s} if s else None}} for s in states]}}

    data = {
        "forks": [{"type": "User", "login": "ana"}, {"type": "Organization", "login": "club"}],
        "stars": [{"id": 0, "actor": {"type": "User", "login": login}} for login in ("ana", "ana", "Teacher")],
        "wiki": [{"id": i, "actor": {"type": "User", "login": "ana"}} for i in range(7)],
        "issues": [{"number": n, "author": user("leo"), "labels": {"nodes": [{"name": "hole-found"}] if n == 1 else []},
                    "comments": {"nodes": [{"author": user("ana")}] * 3 + [{"author": None}]}} for n in range(1, 9)],
        "pullRequests": [pr(20, "ana", ["FAILURE", "SUCCESS"], merged=True, reviewers=("ana", "leo")),
                         pr(21, "ana", ["SUCCESS", "ERROR"]), pr(22, "leo", [None]),
                         {**pr(23, "dependabot", ["SUCCESS"]), "author": {"__typename": "Bot", "login": "dependabot"}}],
        "discussions": [{"number": 30, "author": user("teacher"), "answer": {"author": user("leo")},
                         "comments": {"nodes": [{"author": user("leo")}, {"author": user("leo")}]}}],
    }
    seen = tally(data, {"teacher"})
    expected = {
        "ana": 1 + 1 + 5 * 2 + 8 * 1 + 2 * 3 + 2 * 2 + 5 + 10,  # wiki capped at 5, one comment per thread
        "leo": 5 * 2 + 15 + 3 + 3 + 5 + 1,  # issues capped at 5; self-review of #20 by ana does not count
    }
    failures = [f"{login}: expected {want}, got {points(seen.get(login, {}))}"
                for login, want in expected.items() if points(seen.get(login, {})) != want]
    if set(seen) != set(expected):
        failures.append(f"players: expected {sorted(expected)}, got {sorted(seen)} (bots and organizers must not play)")
    board = render(seen, "https://github.com/o/r", "footer")
    if "| 1 | [ana](https://github.com/ana) | 45 |" not in board or "@" in board:
        failures.append("the board must rank ana first and must not mention anyone")
    for failure in failures:
        print(f"::error title=Game (self-test)::{failure}")
    print(f"self-test: {4 - len(failures)}/4 checks passed")
    return 2 if failures else 0


def main(argv: list[str]) -> int:
    if argv == ["--self-test"]:
        return self_test()
    organizers = {login.strip().lower() for login in os.environ.get("GAME_ORGANIZERS", "").split(",") if login.strip()}
    repo, run = os.environ.get("GH_REPO", ""), os.environ.get("GITHUB_RUN_ID")
    repo_url = f"{os.environ.get('GITHUB_SERVER_URL', 'https://github.com')}/{repo}"
    when = datetime.now(UTC).strftime("%Y-%m-%d %H:%M UTC")
    footer = f"_Actualizado el {when}" + (f" en [esta ejecución]({repo_url}/actions/runs/{run})._" if run else "._")
    try:
        sys.stdout.write(render(tally(fetch(repo), organizers), repo_url, footer))
    except (subprocess.SubprocessError, KeyError, ValueError) as error:
        print(f"::error title=Game (could not run)::{error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
