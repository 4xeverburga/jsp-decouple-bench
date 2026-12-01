"""Mutation testing of a manifest's cases: see this package's README.md."""

import asyncio
import hashlib
import json
import re
import sys
from pathlib import Path

from tabulate import tabulate

import settings
from src.core.cases import db
from src.core.cases.cases import compare, golden
from src.core.cases.delta import canonical
from src.core.observe import observe
from src.core.stack import BuildError, Stack

from .coverage import measure, source


def _say(line: str) -> None:
    print(f"[mutation] {line.rstrip()}", file=sys.stderr, flush=True)


STRING = re.compile(r'"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'')
COMMENT = re.compile(r"//.*$|/\*.*?\*/")


def _code(line: str) -> str:
    """The line with its literals and comments blanked, columns kept."""

    def blank(match: re.Match[str]) -> str:
        return " " * len(match.group(0))

    return COMMENT.sub(blank, STRING.sub(blank, line))


def _replace(line: str, code: str, pattern: str, swap: dict) -> list[str]:
    """One mutant per match of `pattern` in the code, swapped by `swap`."""
    out = []
    for match in re.finditer(pattern, code):
        token = match.group(1)
        start, end = match.span(1)
        out.append(line[:start] + swap[token] + line[end:])
    return out


def _closing(code: str, opening: int) -> int:
    depth = 0
    for at in range(opening, len(code)):
        if code[at] == "(":
            depth += 1
        elif code[at] == ")":
            depth -= 1
            if depth == 0:
                return at
    return -1


def negate(line: str, code: str) -> list[str]:
    """`if (c)` and `while (c)` become `if (!(c))`, on one line only."""
    out = []
    for match in re.finditer(r"\b(?:if|while)\s*(\()", code):
        opening = match.start(1)
        closing = _closing(code, opening)
        if closing < 0:
            continue
        inner = line[opening + 1 : closing]
        out.append(line[:opening] + "(!(" + inner + "))" + line[closing + 1 :])
    return out


BOUNDARY = {">": ">=", ">=": ">", "<": "<=", "<=": "<"}


def boundary(line: str, code: str) -> list[str]:
    """A relational operator moved across its boundary."""
    # Spaced on both sides, so generics (`List<Course>`) are never taken.
    return _replace(line, code, r"\s(<=|>=|<|>)\s", BOUNDARY)


def equality(line: str, code: str) -> list[str]:
    """`==` and `!=` swapped, outside conditions `negate` already flips."""
    if re.search(r"\b(?:if|while)\s*\(", code):
        return []
    return _replace(line, code, r"(==|!=)", {"==": "!=", "!=": "=="})


MATH = {"+=": "-=", "-=": "+=", "*=": "/=", "/=": "*=", "++": "--", "--": "++"}


def math(line: str, code: str) -> list[str]:
    """A compound assignment or an increment turned around."""
    return _replace(line, code, r"(\+=|-=|\*=|/=|\+\+|--)", MATH)


CALL = re.compile(r"^\s*[\w$]+(?:\.[\w$]+)*\s*\(.*\)\s*;\s*$")


def remove_call(line: str, code: str) -> list[str]:
    """A statement that is only a call, removed: a save, a set, a model."""
    if not CALL.match(code) or re.match(r"\s*(?:return|throw)\b", code):
        return []
    return [re.sub(r"\S.*", ";", line, count=1)]


def remove_throw(line: str, code: str) -> list[str]:
    """A one-line `throw`, removed: the refusal no longer happens."""
    if not re.match(r"\s*throw\b.*;\s*$", code):
        return []
    return [re.sub(r"\S.*", ";", line, count=1)]


def literal(line: str, code: str) -> list[str]:
    """A boolean literal flipped."""
    return _replace(
        line, code, r"\b(true|false)\b", {"true": "false", "false": "true"}
    )


OPERATORS = {
    "negate": negate,
    "boundary": boundary,
    "equality": equality,
    "math": math,
    "remove_call": remove_call,
    "remove_throw": remove_throw,
    "literal": literal,
}


def mutants(text: str, lines: dict[int, dict], wanted: list[str]) -> list:
    """Every mutant of the slice's executable lines, in line order."""
    rows = text.splitlines(keepends=True)
    found = []
    for nr in sorted(lines):
        if lines[nr]["method"] not in wanted:
            continue
        line = rows[nr - 1]
        code = _code(line)
        for name, operator in OPERATORS.items():
            for mutated in operator(line, code):
                if mutated != line:
                    found.append(
                        {
                            "method": lines[nr]["method"],
                            "line": nr,
                            "operator": name,
                            "original": line.strip(),
                            "mutated": mutated,
                        }
                    )
    return found


def _key(digest: str, version: int, mutant: dict) -> str:
    payload = f"{digest}:{version}:{mutant['line']}:{mutant['mutated']}"
    return hashlib.sha256(payload.encode()).hexdigest()[:16]


def _killed(slug: str, case: str, seen) -> str | None:
    """What parity would fail this case on, or None if it would pass."""
    if seen.failure is not None:
        if seen.failure["screenshot"]:
            (settings.ROOT / seen.failure["screenshot"]).unlink(
                missing_ok=True
            )
        return f"flow failed: {seen.failure['reason']}"
    shown = compare(slug, case, seen.artifacts, seen.screenshot)
    if shown["screenshot"]:
        (settings.ROOT / shown["screenshot"]).unlink(missing_ok=True)
    tables = golden(slug, case)["db"]["tables"]
    rows = [
        f"db:{table}"
        for table, spec in tables.items()
        if canonical(seen.deltas[table]) != canonical(spec)
    ]
    differing = shown["differing"] + rows
    return ", ".join(differing) if differing else None


async def _play(slug: str, case: str, target: db.Target) -> str | None:
    specs = golden(slug, case)["db"]["tables"]
    seen = await observe(slug, case, specs, target)
    return _killed(slug, case, seen)


def _covering(
    xmls: dict[str, Path], controller: str
) -> tuple[dict[int, dict], dict[int, list[str]]]:
    """The controller's lines, and the cases that executed each one."""
    lines: dict[int, dict] = {}
    by: dict[int, list[str]] = {}
    for case, xml in xmls.items():
        for nr, line in measure(xml, controller)["lines"].items():
            lines.setdefault(nr, line)
            if line["covered"]:
                by.setdefault(nr, []).append(case)
    return lines, by


def _test(
    slug: str,
    path: Path,
    original: str,
    mutant: dict,
    cases: list[str],
    target: db.Target,
) -> dict:
    """Build one mutant and play the cases that reach its line."""
    if not cases:
        return {"status": "no_coverage", "by": None, "reason": None}
    rows = original.splitlines(keepends=True)
    rows[mutant["line"] - 1] = mutant["mutated"]
    path.write_text("".join(rows), encoding="utf-8")
    try:
        try:
            Stack(slug, ()).build()
        except BuildError:
            return {"status": "stillborn", "by": None, "reason": None}
        for case in cases:
            reason = asyncio.run(_play(slug, case, target))
            if reason is not None:
                return {"status": "killed", "by": case, "reason": reason}
        return {"status": "survived", "by": None, "reason": None}
    finally:
        path.write_text(original, encoding="utf-8")


def run(manifest: dict, cases: list[str], tree: Path) -> Path:
    """Mutate the slice's covered lines; play the cases that reach each."""
    covers = manifest["scope"].get("covers")
    if covers is None:
        raise SystemExit(f"manifest {manifest['id']} declares no covers")
    slug = manifest["sample"]
    measured = settings.COVERAGE / manifest["name"]
    xmls = {case: measured / f"{case}.xml" for case in cases}
    missing = sorted(case for case, xml in xmls.items() if not xml.exists())
    if missing:
        raise SystemExit(
            f"no coverage for {missing}: run `main.py coverage --manifest "
            f"{manifest['id']}` first, it says which case reaches each line"
        )
    out = settings.MUTATION / manifest["name"]
    out.mkdir(parents=True, exist_ok=True)
    ledger = out / "results.jsonl"
    done = {}
    if ledger.exists():
        for row in ledger.read_text().splitlines():
            entry = json.loads(row)
            done[entry["key"]] = entry
    target = db.Target.from_options(manifest["bindings"]["db"]["options"])
    results = []
    for controller, claim in covers["controllers"].items():
        path = source(tree, controller)
        original = path.read_text(encoding="utf-8")
        digest = hashlib.sha256(original.encode()).hexdigest()
        lines, by = _covering(xmls, controller)
        found = mutants(original, lines, claim["slice"])
        _say(f"{controller}: {len(found)} mutants")
        for number, mutant in enumerate(found, 1):
            key = _key(digest, manifest["version"], mutant)
            if key in done:
                results.append(done[key])
                continue
            _say(
                f"{number}/{len(found)} line {mutant['line']} "
                f"{mutant['operator']}: {mutant['mutated'].strip()}"
            )
            verdict = _test(
                slug,
                path,
                original,
                mutant,
                by.get(mutant["line"], []),
                target,
            )
            entry = {
                "key": key,
                "controller": controller,
                "version": manifest["version"],
                **mutant,
                **verdict,
            }
            _say(f"  -> {verdict['status']} {verdict['by'] or ''}")
            with ledger.open("a") as handle:
                handle.write(json.dumps(entry, ensure_ascii=False) + "\n")
            results.append(entry)
    return _report(manifest, results, out)


def _report(manifest: dict, results: list[dict], out: Path) -> Path:
    counts = {
        status: sum(1 for r in results if r["status"] == status)
        for status in ("killed", "survived", "no_coverage", "stillborn")
    }
    scored = counts["killed"] + counts["survived"] + counts["no_coverage"]
    score = f"{100 * counts['killed'] / scored:.0f}%" if scored else "n/a"
    (out / "report.json").write_text(
        json.dumps(
            {
                "manifest": manifest["name"],
                "version": manifest["version"],
                "counts": counts,
                "score": score,
                "mutants": results,
            },
            indent=2,
            ensure_ascii=False,
        )
        + "\n"
    )
    table = [
        [
            r["line"],
            r["method"],
            r["operator"],
            r["mutated"].strip(),
            r["status"],
            r["by"] or "—",
        ]
        for r in results
    ]
    text = "\n".join(
        [
            f"# Mutation — {manifest['name']} v{manifest['version']}",
            "",
            f"**{counts['killed']}/{scored} non-stillborn mutants killed "
            f"({score})**; {counts['stillborn']} did not compile.",
            "",
            "A survivor is either a case still missing or an equivalent "
            "mutant: read each one before writing a case for it.",
            "",
            tabulate(
                table,
                ["line", "method", "operator", "mutant", "status", "by"],
                tablefmt="github",
            ),
            "",
        ]
    )
    written = out / "report.md"
    written.write_text(text)
    return written
