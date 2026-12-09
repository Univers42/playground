#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = [
#   "glin-profanity==4.1.0",
#   "language-tool-python==3.4.0",
#   "lingua-language-detector==2.1.1",
#   "markdown-it-py==4.3.0",
# ]
# ///
"""README quality gate. It wires existing engines together and maps their results to lines.

Usage:  pipx run scripts/readme_gate.py [README.md] [--config .github/readme-gate.toml]
        pipx run scripts/readme_gate.py --self-test
        pipx run scripts/readme_gate.py --article BASE ARTICLE   only the lines ARTICLE adds to BASE
Exit:   0 clean, 1 findings, 2 the gate could not run (a failure, never a pass)
Needs:  Java 17+ (LanguageTool) and Node.js (markdownlint, through npx).

Engines:
  markdownlint-cli2  Markdown structure             github.com/DavidAnson/markdownlint-cli2
  LanguageTool       spelling, grammar, register    github.com/languagetool-org/languagetool
  lingua             language of each sentence      github.com/pemistahl/lingua-py
  glin-profanity     vulgar words, leetspeak        github.com/GLINCKER/glin-profanity
  markdown-it-py     the text a reader really sees  github.com/executablebooks/markdown-it-py

The README is data: nothing in it can configure or silence a check. Policy lives in
.github/readme-gate.toml and .github/.markdownlint-cli2.jsonc, which CI reads from the base branch.
"""

from __future__ import annotations

import argparse
import difflib
import html
import json
import os
import re
import subprocess
import sys
import unicodedata
import urllib.parse
import urllib.request
from pathlib import Path
from typing import NamedTuple

import language_tool_python
import tomllib
from glin_profanity import Filter
from lingua import IsoCode639_1, LanguageDetectorBuilder
from markdown_it import MarkdownIt

ROOT = Path(__file__).resolve().parent.parent
MARKDOWNLINT = "markdownlint-cli2@0.24.2"
MAX_BYTES = 200_000
LAST_LATIN = 0x17F  # end of Latin Extended-A: every accented letter of Western European names
LINT = re.compile(r"^stdin:(\d+)(?::\d+)? error (MD\d+)\S* (.*)$", re.M)
WORD = re.compile(r"[^\W\d_]+")
SHORTCODE = re.compile(r"(?<!\w):[a-z][a-z0-9_+-]*:(?!\w)")
MARKER = re.compile(r"\[(?:![A-Za-z]+|toggle)\]|#>")  # callout and toggle openers
# Syntax of the site's Markdown engine that is markup, not prose.
# ponytail: covers what README.md uses; add {{vars}}, [[page:x]], $math$ here when they appear.
DIALECT = re.compile(
    r"\[/?(?:color|bg|b|i|s|u|mark|code)(?:=[^\]\s]*)?\]"
    r"|[ \t]*\{#[\w-]+\}[ \t]*$"
    r"|^(?:\[(?:![A-Za-z]+|toggle)\]|#>)[ \t]*"
    r"|^:::.*$",
    re.M,
)
ASTRAL = re.compile("[\U00010000-\U0010ffff]")
FOLD = str.maketrans("áéíóúü", "aeiouu")  # glin-profanity matches "culo" inside "artículo"
FIXES = {  # how to repair each kind of finding, printed once under the list
    "characters": "type the text again by hand: emoji, look-alike letters and invisible characters are not allowed",
    "hidden": "delete the HTML or the comment: everything in the README must be visible on the page",
    "markdown": "fix the Markdown; every MD rule is explained at https://github.com/DavidAnson/markdownlint/blob/main/doc/Rules.md",
    "structure": "keep exactly one top-level title (# ...) and enough text under it",
    "profanity": "choose another word: the README is the first thing visitors read",
    "spelling": "correct the word; a correct name the dictionary does not know goes in the vocabulary of "
                ".github/readme-gate.toml, through its own pull request into develop",
    "writing": "rewrite the phrase as the message suggests",
    "language": "write the sentence in the language of the document",
}


class GateError(Exception):
    """The gate itself failed; the README was not judged."""


class Finding(NamedTuple):
    line: int
    check: str
    message: str


class Block(NamedTuple):
    line: int
    text: str


def check_characters(lines: list[str], allow: str) -> list[Finding]:
    """Reject what cannot be read or spell-checked: invisible characters, look-alikes, emoji."""
    first: dict[str, int] = {}
    for number, line in enumerate(lines, 1):
        for char in line:
            category = unicodedata.category(char)
            hidden = category[0] == "C" or (category[0] == "Z" and char != " ")
            if char not in allow and (hidden or ord(char) > LAST_LATIN):
                first.setdefault(char, number)
    return [
        Finding(n, "characters", f"U+{ord(c):04X} {unicodedata.name(c, 'control character')} is not allowed")
        for c, n in first.items()
    ]


def read_blocks(text: str) -> tuple[list[Block], list[Finding], int]:
    """Return the rendered text of every block, hidden-content findings and the title line."""
    blocks: list[Block] = []
    found: list[Finding] = []
    titles: list[int] = []
    if text.split("\n", 1)[0].strip() in ("---", "+++"):
        found.append(Finding(1, "hidden", "front matter is not allowed: it is invisible on the page"))
    for token in MarkdownIt("commonmark").enable(["table", "strikethrough"]).parse(text):
        line = token.map[0] + 1 if token.map else 1
        if token.type == "heading_open" and token.tag == "h1":
            titles.append(line)
        elif token.type == "html_block":
            found.append(Finding(line, "hidden", "raw HTML and HTML comments are not allowed"))
        elif token.type == "inline":
            parts = []
            for child in token.children or []:
                if child.type == "html_inline":
                    found.append(Finding(line, "hidden", "raw HTML and HTML comments are not allowed"))
                elif child.type in ("softbreak", "hardbreak"):
                    parts.append("\n")
                else:  # code spans are not prose: a digit keeps the sentence grammatical
                    parts.append("0" if child.type == "code_inline" else child.content)
            raw = "".join(parts)
            head, newline, body = raw.partition("\n")
            if newline and MARKER.match(head):  # a callout or toggle title is its own sentence
                blocks += [Block(line, DIALECT.sub("", head)), Block(line + 1, DIALECT.sub("", body))]
            else:
                blocks.append(Block(line, DIALECT.sub("", raw)))
    if not titles:
        found.append(Finding(1, "structure", "the document has no top-level title (# ...)"))
    found += [Finding(n, "structure", f"second top-level title; the title is on line {titles[0]}") for n in titles[1:]]
    return [b for b in blocks if b.text.strip()], found, titles[0] if titles else 0


def check_markdown(text: str, lines: list[str], title_line: int) -> list[Finding]:
    command = ["npx", "--yes", MARKDOWNLINT, "--config", str(ROOT / ".github/.markdownlint-cli2.jsonc"), "-"]
    try:
        run = subprocess.run(command, input=text, capture_output=True, text=True, timeout=300, cwd=ROOT, check=False)
    except (OSError, subprocess.TimeoutExpired) as error:
        raise GateError(f"markdownlint did not run: {error}") from error
    hits = [(int(m[1]), m[2], m[3]) for m in LINT.finditer(run.stdout + run.stderr)]
    if run.returncode not in (0, 1) or (run.returncode == 1 and not hits):
        raise GateError(f"markdownlint failed with exit code {run.returncode}")
    found = []
    for line, rule, message in hits:
        toggle = rule == "MD018" and lines[line - 1].startswith("#> ")  # the engine's toggle syntax
        kicker = rule == "MD036" and line < title_line  # the kicker line above the title
        if not (toggle or kicker):
            found.append(Finding(line, "markdown", f"{message} [{rule}]"))
    return found


class Prose:
    """LanguageTool (spelling, grammar, register) and lingua (language of each sentence)."""

    def __init__(self, cfg: dict) -> None:
        self.cfg = cfg
        codes = [cfg["language"], *cfg["foreign"]["languages"]]
        self.detector = LanguageDetectorBuilder.from_iso_codes_639_1(
            *(getattr(IsoCode639_1, code.upper()) for code in codes)
        ).build()
        entries = sorted(cfg["vocabulary"]["words"], key=len, reverse=True)
        self.vocabulary = re.compile(r"(?<!\w)(?:" + "|".join(map(re.escape, entries)) + r")(?!\w)" if entries else r"(?!)")
        self.tool = language_tool_python.LanguageTool(cfg["language"])

    def close(self) -> None:
        self.tool.close()

    def check(self, block: Block) -> list[Finding]:
        # LanguageTool counts offsets in UTF-16 units: one stand-in per astral character keeps them aligned.
        query = {"text": ASTRAL.sub("\ufffd", block.text), "language": self.cfg["language"], "level": "picky"}
        if self.cfg["languagetool"]["disabled_rules"]:
            query["disabledRules"] = ",".join(self.cfg["languagetool"]["disabled_rules"])
        try:
            with urllib.request.urlopen(self.tool.url + "check", urllib.parse.urlencode(query).encode(), timeout=120) as reply:
                data = json.load(reply)
        except (OSError, ValueError) as error:
            raise GateError(f"LanguageTool did not answer: {error}") from error
        approved = [m.span() for m in self.vocabulary.finditer(block.text)]
        found = []
        for match in data["matches"]:
            start, end = match["offset"], match["offset"] + match["length"]
            if any(a <= start and end <= b for a, b in approved):
                continue
            check = "spelling" if match["rule"]["issueType"] == "misspelling" else "writing"
            line = block.line + block.text.count("\n", 0, start)
            fix = ", ".join(f"«{r['value']}»" for r in match["replacements"][:3])
            suggestion = f" Suggested: {fix}." if fix else ""
            found.append(Finding(line, check, f"«{block.text[start:end]}»: {match['message']}{suggestion} [{match['rule']['id']}]"))
        # LanguageTool's Spanish speller accepts runs of English words, so the language of
        # each sentence is judged separately, after removing approved names and titles.
        masked = self.vocabulary.sub(lambda m: " " * len(m[0]), block.text)
        for start, end in data["sentenceRanges"]:
            sentence = masked[start:end]
            if len(WORD.findall(sentence)) < self.cfg["foreign"]["min_words"]:
                continue
            best = self.detector.compute_language_confidence_values(sentence)[0]
            code = best.language.iso_code_639_1.name.lower()
            if code != self.cfg["language"] and best.value >= self.cfg["foreign"]["confidence"]:
                line = block.line + block.text.count("\n", 0, start)
                excerpt = block.text[start:end].strip()[:60]
                found.append(Finding(line, "language", f"«{excerpt}» reads as '{code}'; the document language is '{self.cfg['language']}'"))
        return found


class Profanity:
    def __init__(self, cfg: dict) -> None:
        self.filter = Filter({
            "languages": cfg["languages"],
            "detect_leetspeak": True,
            "leetspeak_level": "aggressive",
            "custom_words": cfg["block"],
            "whitelist": cfg["allow"],
        })

    def words(self, text: str) -> list[str]:
        folded = urllib.parse.unquote(html.unescape(text)).lower().translate(FOLD)
        # The word lists hold singular forms only: also try each word without -s / -es.
        stems = " ".join(w[:-n] for w in re.findall(r"[a-zñ]+", folded) for n in (1, 2) if w.endswith("es"[2 - n:]))
        return sorted(set(self.filter.check_profanity(f"{folded}\n{stems}")["profane_words"]))


def gate(text: str, cfg: dict, prose: Prose, profanity: Profanity) -> list[Finding]:
    lines = text.split("\n")
    blocks, found, title_line = read_blocks(text)
    found += check_characters(lines, cfg["characters"]["allow"])
    found += check_markdown(text, lines, title_line)
    words = sum(len(WORD.findall(block.text)) for block in blocks)
    if words < cfg["min_words"]:
        found.append(Finding(1, "structure", f"only {words} words; the document needs at least {cfg['min_words']}"))
    # Raw lines cover URLs, link titles and code; rendered blocks cover words split by markup.
    for line, piece in [*enumerate(lines, 1), *blocks]:
        if bad := profanity.words(piece):
            found.append(Finding(line, "profanity", "vulgar or blocked word: " + ", ".join(bad)))
    for block in blocks:
        found += prose.check(block)
        if code := SHORTCODE.search(block.text):
            found.append(Finding(block.line, "characters", f"emoji shortcode {code[0]} is not allowed"))
    return sorted(set(found))


def gate_added(base: str, text: str, cfg: dict, profanity: Profanity) -> list[Finding]:
    """An article: only the lines a proposal adds, and only what no reader should meet (vulgar words, emoji,
    look-alike and invisible characters). Characters the article already uses stay allowed, so nobody
    answers for text they did not write."""
    old, lines = base.split("\n"), text.split("\n")
    matcher = difflib.SequenceMatcher(None, old, lines, autojunk=False)
    added = [(n + 1, lines[n]) for tag, _, _, start, end in matcher.get_opcodes()
             if tag in ("replace", "insert") for n in range(start, end)]
    allow = cfg["characters"]["allow"] + "".join(set(base) - {"\r", "\t"})
    # The filter's false alarms on the article as it stands ("construyó" reads as a vulgar word) stay tolerated.
    known = {word for line in old for word in profanity.words(line)}
    found = []
    for number, line in added:
        found += [finding._replace(line=number) for finding in check_characters([line], allow)]
        if bad := sorted((set(profanity.words(line)) | set(profanity.words(re.sub(r"[*_`~]", "", line)))) - known):
            found.append(Finding(number, "profanity", "vulgar or blocked word: " + ", ".join(bad)))
        if code := SHORTCODE.search(line):
            found.append(Finding(number, "characters", f"emoji shortcode {code[0]} is not allowed"))
    return sorted(set(found))


def report(found: list[Finding], name: str) -> None:
    def escape(value: str) -> str:  # student text must never become a workflow command
        return value.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")

    for finding in found:
        message = " ".join(finding.message.split())
        print(f"{name}:{finding.line}: [{finding.check}] {message}")
        if os.environ.get("GITHUB_ACTIONS") == "true":
            print(f"::error file={name},line={finding.line},title=README gate ({finding.check})::{escape(message)}")
    for check in dict.fromkeys(finding.check for finding in found):
        print(f"  To fix {check}: {FIXES[check]}")
    print(f"README gate: {len(found)} finding(s) in {name}" if found else f"README gate: {name} is clean")


# (expected check, one line of Markdown). Each line is a way people try to slip past a checker.
TRICKS = [
    ("profanity", "Esto es una mierda."),
    ("profanity", "Esto es una m1erd4 enorme."),
    ("profanity", "Menuda p u t a broma."),
    ("profanity", "Vaya mi**er**da de texto."),
    ("profanity", "Eran unos cabrones."),
    ("profanity", "No hay que joder al lector."),
    ("profanity", "Una &#109;ierda escondida."),
    ("profanity", "Un [enlace](https://example.com/mierda) normal."),
    ("profanity", "El valor `mierda` en el código."),
    ("characters", "Una m\u0456erda con letra cirílica."),
    ("characters", "Una palabra con espa\u200bcio invisible."),
    ("characters", "Un texto con emoji \U0001f600 dentro."),
    ("characters", "Un texto con :smile: dentro."),
    ("hidden", "<!-- markdownlint-disable -->"),
    ("hidden", "Un texto con <span>etiquetas</span> dentro."),
    ("markdown", "[//]: # (un comentario oculto)"),
    ("markdown", "#### Un salto de nivel"),
    ("spelling", "La batalla fue increible."),
    ("spelling", "Fue muy fuerte, jajaja."),
    ("writing", "La problema eran los soldado."),
    ("language", "This sentence was written in English."),
    ("language", "Napoleón ganó la batalla. He was a great general. Después volvió a París."),
    ("structure", "# Otro título"),
]
CLEAN = "Napoleón nació en Córcega en 1769 y murió en Santa Elena en 1821."


def self_test(cfg: dict, prose: Prose, profanity: Profanity) -> int:
    parts = ["---", "titulo: prueba", "---", "", "# Título de prueba", ""]
    clean_line = len(parts) + 1
    parts += [CLEAN, ""]
    expected = {1: "hidden"}
    for check, line in TRICKS:
        expected[len(parts) + 1] = check
        parts += [line, ""]
    found = gate("\n".join(parts), cfg | {"min_words": 0}, prose, profanity)
    seen = {(f.line, f.check) for f in found}
    failures = [f"line {n} ({parts[n - 1]!r}): expected a '{c}' finding" for n, c in expected.items() if (n, c) not in seen]
    failures += [f"clean line flagged: {f}" for f in found if f.line == clean_line]
    failures += [f"no fix is written for '{c}' findings" for c in sorted({c for c, _ in TRICKS} - FIXES.keys())]
    if not any(f.check == "structure" for f in gate("# Hola\n", cfg | {"min_words": 50}, prose, profanity)):
        failures.append("an emptied document was accepted")
    quoted = [f.message for f in prose.check(Block(1, "\U0001f600 Un texto con un errror dentro."))]
    if not any("«errror»" in message for message in quoted):
        failures.append(f"findings after an emoji quote the wrong text: {quoted}")
    failures += self_test_article(cfg, profanity)
    print("\n".join(failures) or f"self-test: {len(expected) + 4} checks passed")
    return 1 if failures else 0


def self_test_article(cfg: dict, profanity: Profanity) -> list[str]:
    base = "Napoleón cruzó los Alpes ↓\n**Lo que construyó**\n"
    tricks = [line for check, line in TRICKS if check in ("profanity", "characters")]
    text = base.replace("construyó", "construyó y perdió") + "\n".join(tricks) + "\n" + CLEAN + " ↓\n"
    found = gate_added(base, text, cfg, profanity)
    flagged = {f.line for f in found}
    missed = [line for n, line in enumerate(tricks, 3) if n not in flagged]
    wrong = [f for f in found if f.line in (1, 2, 3 + len(tricks))]
    return ([f"article: an added line slipped through: {line!r}" for line in missed]
            + [f"article: a line the proposal did not add, or a clean one, was flagged: {f}" for f in wrong])


def main() -> int:
    parser = argparse.ArgumentParser(description="README quality gate")
    parser.add_argument("readme", nargs="?", default="README.md")
    parser.add_argument("--config", default=str(ROOT / ".github/readme-gate.toml"))
    parser.add_argument("--self-test", action="store_true", help="prove the gate catches known tricks")
    parser.add_argument("--article", metavar="BASE", help="judge only the lines the file adds to BASE")
    args = parser.parse_args()
    try:
        cfg = tomllib.loads(Path(args.config).read_text(encoding="utf-8"))
        path = Path(args.readme)
        if not args.self_test and (path.is_symlink() or not path.is_file() or path.stat().st_size > MAX_BYTES):
            raise GateError(f"{path} must be a regular file of at most {MAX_BYTES} bytes")
        if args.article:  # no LanguageTool: an article's names and dates would drown the real findings
            base = Path(args.article).read_text(encoding="utf-8")
            found = gate_added(base, path.read_text(encoding="utf-8"), cfg, Profanity(cfg["profanity"]))
            report(found, args.readme)
            return 1 if found else 0
        prose = Prose(cfg)
        try:
            profanity = Profanity(cfg["profanity"])
            if args.self_test:
                return self_test(cfg, prose, profanity)
            found = gate(path.read_text(encoding="utf-8"), cfg, prose, profanity)
        finally:
            prose.close()
    except (GateError, OSError, ValueError, KeyError) as error:
        print(f"README gate could not run: {type(error).__name__}: {error}", file=sys.stderr)
        return 2
    report(found, args.readme)
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
