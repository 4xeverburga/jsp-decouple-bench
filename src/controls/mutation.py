"""Mutation testing of a manifest's cases: see this package's README.md."""

import asyncio
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

from tabulate import tabulate

import settings
from src.core.cases import db
from src.core.cases.cases import FlowAssertionError, compare, drive, golden
from src.core.cases.delta import canonical, delta_table
from src.core.observe import arrange
from src.core.stack import Stack, running

from .coverage import jvm_hook, measure


def _say(line: str) -> None:
    print(f"[mutation] {line.rstrip()}", file=sys.stderr, flush=True)


def _docker(*argv: str) -> str:
    done = subprocess.run(
        ["docker", *argv], capture_output=True, text=True
    )
    if done.returncode != 0:
        raise RuntimeError(f"docker {argv[0]}: {done.stderr.strip()}")
    return done.stdout


PLACEHOLDER = """package bench;

public class PlaceholderTest {
    @org.junit.Test
    public void nothing() {
    }
}
"""

POM = """<project xmlns="http://maven.apache.org/POM/4.0.0">
  <modelVersion>4.0.0</modelVersion>
  <groupId>bench</groupId><artifactId>pit</artifactId><version>1</version>
  <dependencies>
    <dependency><groupId>org.pitest</groupId>
      <artifactId>pitest-command-line</artifactId>
      <version>{pit}</version></dependency>
    <dependency><groupId>junit</groupId><artifactId>junit</artifactId>
      <version>{junit}</version></dependency>
  </dependencies>
</project>
"""


def _in_pit_image(mounts: dict[Path, str], script: str) -> None:
    """Run `script` in the PIT image, as the host's user, with `mounts`."""
    volumes = [arg for host, inside in mounts.items()
               for arg in ("-v", f"{host}:{inside}")]
    _docker(
        "run", "--rm", "--user", f"{os.getuid()}:{os.getgid()}",
        "-e", "HOME=/tmp", *volumes, settings.PIT_IMAGE,
        "sh", "-c", script,
    )


def tools() -> Path:
    """PIT's command line and JUnit, resolved once, and the placeholder.

    PIT refuses to run without a test; the placeholder runs none of the
    app, so every mutant comes out NO_COVERAGE and is exported as is.
    """
    home = settings.TOOLS / f"pitest-{settings.PITEST_VERSION}"
    if (home / "test" / "bench" / "PlaceholderTest.class").exists():
        return home
    home.mkdir(parents=True, exist_ok=True)
    (home / "pom.xml").write_text(
        POM.format(
            pit=settings.PITEST_VERSION, junit=settings.PIT_JUNIT_VERSION
        )
    )
    (home / "test" / "bench").mkdir(parents=True, exist_ok=True)
    (home / "test" / "bench" / "PlaceholderTest.java").write_text(PLACEHOLDER)
    _say(f"resolving PIT {settings.PITEST_VERSION}")
    _in_pit_image(
        {home: "/tools"},
        "mvn -q -B --strict-checksums -Dmaven.repo.local=/tools/m2 "
        "-f /tools/pom.xml dependency:copy-dependencies "
        "-DoutputDirectory=/tools/cli && "
        "javac --release 8 -cp '/tools/cli/*' -d /tools/test "
        "/tools/test/bench/PlaceholderTest.java",
    )
    return home


def _base(slug: str, tree: Path) -> tuple[str, str]:
    """Build the pristine image once; return its local tag and service."""
    service, _key, _value = jvm_hook(slug)
    stack = Stack(slug, "single", ())
    stack.build()
    built = f"{stack.project}-{service}"
    digest = hashlib.sha256(str(tree).encode()).hexdigest()[:12]
    tag = f"bench-mutation-base:{slug}-{digest}"
    # BuildKit takes a bare image id for a registry name: a tag it is.
    _docker("tag", built, tag)
    _docker("rmi", built)
    return tag, service


def _webapp(tag: str, controller: str, into: Path) -> None:
    """Copy the deployed app's WEB-INF classes and libraries out of it."""
    relative = controller.replace(".", "/") + ".class"
    found = _docker(
        "run", "--rm", "--entrypoint", "sh", tag, "-c",
        f"find / -xdev -path '*/WEB-INF/classes/{relative}' 2>/dev/null",
    ).split()
    if not found:
        raise RuntimeError(f"{tag}: no WEB-INF/classes/{relative}")
    webinf = min(found, key=len)[: -len("classes/" + relative)]
    container = _docker("create", tag).strip()
    try:
        shutil.rmtree(into, ignore_errors=True)
        into.mkdir(parents=True)
        for part in ("classes", "lib"):
            _docker("cp", "-q", f"{container}:{webinf}{part}", str(into))
    finally:
        _docker("rm", container)


DETAIL = re.compile(
    r"clazz=(?P<clazz>[\w.$]+), method=(?P<method>[^,]+), "
    r"methodDesc=(?P<desc>[^\]]+)\], indexes=\[(?P<indexes>[^\]]*)\], "
    r"mutator=(?P<mutator>[\w.$]+)\].*?lineNumber=(?P<line>\d+), "
    r"description=(?P<description>.*), testsInOrder"
)
# Removing a boxing or unboxing call is a mutant of the compiler's glue,
# not of the code anyone wrote.
BOXING = re.compile(
    r"removed call to java/lang/(?:Integer|Long|Short|Byte|Boolean|"
    r"Character|Float|Double)::(?:valueOf|\w+Value)$"
)


def generate(home: Path, app: Path, controllers: list[str]) -> list[dict]:
    """Every mutant PIT makes of the classes, with its exported class."""
    report = app.parent / "pit"
    shutil.rmtree(report, ignore_errors=True)
    entries = ["/app/classes", "/tools/test"]
    entries += [f"/tools/cli/{jar.name}" for jar in (home / "cli").iterdir()
                if jar.name.startswith(("junit", "hamcrest"))]
    entries += [f"/app/lib/{jar.name}" for jar in (app / "lib").iterdir()]
    (app / "classpath.txt").write_text("\n".join(entries) + "\n")
    _say(f"PIT {settings.PITEST_VERSION} on {', '.join(controllers)}")
    _in_pit_image(
        {home: "/tools", app: "/app", report.parent: "/work"},
        "java -cp '/tools/cli/*' "
        "org.pitest.mutationtest.commandline.MutationCoverageReport "
        f"--reportDir /work/pit --targetClasses {','.join(controllers)} "
        "--targetTests bench.PlaceholderTest --sourceDirs /app/classes "
        "--classPathFile /app/classpath.txt --features +EXPORT "
        "--outputFormats XML --timestampedReports=false "
        f"--mutators {settings.PIT_MUTATORS} > /work/pit.log 2>&1",
    )
    found = []
    for details in sorted((report / "export").rglob("details.txt")):
        match = DETAIL.search(details.read_text())
        if match is None:
            raise RuntimeError(f"{details}: not a PIT mutant")
        if BOXING.search(match["description"]):
            continue
        found.append(
            {
                "controller": match["clazz"],
                "method": match["method"],
                "line": int(match["line"]),
                "operator": match["mutator"].rpartition(".")[2],
                "description": match["description"],
                "identity": "|".join(
                    match.group("clazz", "method", "desc", "indexes",
                                "mutator")
                ),
                "class_file": str(next(details.parent.glob("*.class"))),
            }
        )
    return found


DOCKERFILE = """ARG BASE
FROM ${{BASE}} AS mutant
COPY {relative} /tmp/mutant/WEB-INF/classes/{relative}
RUN set -e; patched=0; \\
    for copy in $(find / -xdev -path '*/WEB-INF/classes/{relative}' \\
                  -not -path '/tmp/mutant/*'); do \\
      cp /tmp/mutant/WEB-INF/classes/{relative} "$copy"; \\
      patched=$((patched + 1)); \\
    done; \\
    for war in $(find / -xdev -name '*.war'); do \\
      if jar tf "$war" | grep -qx 'WEB-INF/classes/{relative}'; then \\
        (cd /tmp/mutant && jar uf "$war" WEB-INF/classes/{relative}); \\
        patched=$((patched + 1)); \\
      fi; \\
    done; \\
    test "$patched" -gt 0
"""


def _context(mutant: dict, base: str, service: str, at: Path) -> Path:
    """A build context that puts the mutant's class over the base image."""
    relative = mutant["controller"].replace(".", "/") + ".class"
    shutil.rmtree(at, ignore_errors=True)
    (at / relative).parent.mkdir(parents=True)
    shutil.copyfile(mutant["class_file"], at / relative)
    (at / "Dockerfile").write_text(DOCKERFILE.format(relative=relative))
    override = at / "override.yaml"
    override.write_text(
        json.dumps(
            {
                "services": {
                    service: {
                        "build": {
                            "context": str(at),
                            "dockerfile": str(at / "Dockerfile"),
                            "target": "mutant",
                            "args": {"BASE": base},
                        }
                    }
                }
            }
        )
    )
    return override


# A class that does not load is the instrument's failure, not a kill.
BROKEN = re.compile(r"\b(VerifyError|ClassFormatError|IncompatibleClassChange"
                    r"Error|NoSuchMethodError|NoClassDefFoundError)\b")


def _killed(slug: str, case: str, seen: dict) -> str | None:
    """What parity would fail this case on, or None if it would pass."""
    if seen["failure"] is not None:
        return f"flow failed: {seen['failure']}"
    shown = compare(slug, case, seen["artifacts"], seen["screenshot"])
    if shown["screenshot"]:
        (settings.ROOT / shown["screenshot"]).unlink(missing_ok=True)
    tables = golden(slug, case)["db"]["tables"]
    rows = [
        f"db:{table}"
        for table, spec in tables.items()
        if canonical(seen["deltas"][table]) != canonical(spec)
    ]
    differing = shown["differing"] + rows
    return ", ".join(differing) if differing else None


async def _play(
    slug: str, case: str, override: Path, service: str, target: db.Target
) -> dict:
    """One case on a fresh stack running the mutant: what parity sees."""
    specs = golden(slug, case)["db"]["tables"]
    failure = artifacts = shot = None
    async with running(slug, "single", (override,)) as stack:
        await arrange(stack, slug, case, target)
        before = await db.snapshot(stack, target, list(specs))
        try:
            artifacts, shot = await asyncio.to_thread(
                drive, slug, case, stack.base_url
            )
        except FlowAssertionError as error:
            failure = error.reason
            if error.screenshot:
                (settings.ROOT / error.screenshot).unlink(missing_ok=True)
        except Exception as error:
            # The pristine tree passes every case, so whatever else a
            # flow raises on a mutant's stack the mutant caused: a page
            # missing the element a script reads raises a plain
            # Playwright Error, which `drive` leaves to the bench.
            failure = f"flow raised {type(error).__name__}: {error}"[:600]
        after = await db.snapshot(stack, target, list(specs))
        logs = await asyncio.to_thread(stack.logs, service)
    return {
        "failure": failure,
        "artifacts": artifacts,
        "screenshot": shot,
        "deltas": {
            table: delta_table(
                before[table], after[table],
                spec["key_columns"], spec["ignore_columns"],
            )
            for table, spec in specs.items()
        },
        "logs": logs,
    }


async def _grade(
    slug: str,
    mutant: dict,
    cases: list[str],
    base: str,
    service: str,
    target: db.Target,
    at: Path,
) -> dict:
    """Play the cases that reach the mutant's line, until one kills it."""
    if not cases:
        return {"status": "no_coverage", "by": None, "reason": None}
    override = _context(mutant, base, service, at)
    try:
        for case in cases:
            try:
                seen = await _play(slug, case, override, service, target)
            except RuntimeError as error:
                return {"status": "non_viable", "by": case,
                        "reason": f"stack did not come up: {error}"}
            reason = _killed(slug, case, seen)
            if reason is None:
                continue
            broken = BROKEN.search(seen["logs"])
            if broken:
                return {"status": "non_viable", "by": case,
                        "reason": f"{broken.group(1)} in the app's log"}
            return {"status": "killed", "by": case, "reason": reason}
        return {"status": "survived", "by": None, "reason": None}
    finally:
        shutil.rmtree(at, ignore_errors=True)


def _key(mutant: dict, digest: str, version: int) -> str:
    payload = (f"{settings.PITEST_VERSION}:{digest}:{version}:"
               f"{mutant['identity']}")
    return hashlib.sha256(payload.encode()).hexdigest()[:16]


def _covering(xmls: dict[str, Path], controller: str) -> dict[int, list]:
    """The cases that executed each line of the controller."""
    by: dict[int, list[str]] = {}
    for case, xml in xmls.items():
        for nr, line in measure(xml, controller)["lines"].items():
            if line["covered"]:
                by.setdefault(nr, []).append(case)
    return by


def run(manifest: dict, cases: list[str], tree: Path) -> Path:
    """Generate the slice's mutants with PIT; grade each on the stack."""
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
    claims = covers["controllers"]
    wanted = {name: set(claim["slice"]) for name, claim in claims.items()}
    for name, methods in covers["reaches"].items():
        wanted.setdefault(name, set()).update(methods)
    home = tools()
    base, service = _base(slug, tree)
    app = out / "work" / "app"
    _webapp(base, next(iter(claims)), app)
    generated = generate(home, app, list(wanted))
    found = [
        m for m in generated
        if m["method"] in wanted[m["controller"]]
    ]
    barren = sorted(
        f"{name}.{method}"
        for name, methods in covers["reaches"].items()
        for method in methods
        if not any(m["controller"] == name and m["method"] == method
                   for m in found)
    )
    if barren:
        _say(f"no mutant in {', '.join(barren)}: a wrong name, or nothing "
             f"PIT mutates")
    by = {name: _covering(xmls, name) for name in wanted}
    for mutant in found:
        digest = hashlib.sha256(
            Path(mutant["class_file"]).read_bytes()
        ).hexdigest()
        mutant["key"] = _key(mutant, digest, manifest["version"])
    found.sort(key=lambda m: m["key"])
    total = len(found)
    if total > settings.MUTATION_SAMPLE:
        found = found[: settings.MUTATION_SAMPLE]
    found.sort(key=lambda m: (m["controller"], m["line"], m["key"]))
    _say(f"{total} slice mutants, grading {len(found)}")
    target = db.Target.from_options(manifest["bindings"]["db"]["options"])
    gate = asyncio.Semaphore(settings.STACK_MAX_LIVE)

    async def one(index: int, mutant: dict) -> dict:
        if mutant["key"] in done:
            return done[mutant["key"]]
        async with gate:
            verdict = await _grade(
                slug, mutant,
                by[mutant["controller"]].get(mutant["line"], []),
                base, service, target, out / "work" / mutant["key"],
            )
        entry = {
            "key": mutant["key"],
            "version": manifest["version"],
            "pitest": settings.PITEST_VERSION,
            **{k: mutant[k] for k in ("controller", "method", "line",
                                      "operator", "description")},
            **verdict,
        }
        _say(f"{index}/{len(found)} line {mutant['line']} "
             f"{mutant['description']}: {verdict['status']} "
             f"{verdict['by'] or ''}")
        with ledger.open("a") as handle:
            handle.write(json.dumps(entry, ensure_ascii=False) + "\n")
        return entry

    async def every() -> list[dict]:
        return await asyncio.gather(
            *(one(i, m) for i, m in enumerate(found, 1))
        )

    try:
        results = asyncio.run(every())
    finally:
        _docker("rmi", base)
    return _report(manifest, results, total, out)


STATUSES = ("killed", "survived", "no_coverage", "non_viable")


def _report(manifest: dict, results: list, total: int, out: Path) -> Path:
    counts = {s: sum(r["status"] == s for r in results) for s in STATUSES}
    scored = counts["killed"] + counts["survived"] + counts["no_coverage"]
    score = f"{100 * counts['killed'] / scored:.0f}%" if scored else "n/a"
    summary = {
        "manifest": manifest["name"],
        "version": manifest["version"],
        "pitest": settings.PITEST_VERSION,
        "mutants": total,
        "graded": len(results),
        "counts": counts,
        "score": score,
    }
    (out / "report.json").write_text(
        json.dumps({**summary, "results": results}, indent=2,
                   ensure_ascii=False) + "\n"
    )
    rows = [
        [r["controller"].rpartition(".")[2], r["line"], r["method"],
         r["operator"], r["description"], r["status"], r["by"] or "—"]
        for r in sorted(results, key=lambda r: (r["controller"], r["line"]))
        if r["status"] != "killed"
    ]
    sampled = (f" (a fixed sample of {len(results)} of {total})"
               if len(results) < total else "")
    text = "\n".join(
        [
            f"# Mutation — {manifest['name']} v{manifest['version']}, "
            f"PIT {settings.PITEST_VERSION}",
            "",
            f"**{counts['killed']}/{scored} killed ({score})**{sampled}; "
            f"{counts['non_viable']} non-viable, not counted.",
            "",
            "Equivalent: unread",
            "",
            "Killed mutants are in report.json. Below, every other one: a "
            "survivor is a case still missing or an equivalent mutant.",
            "",
            tabulate(rows, ["class", "line", "method", "operator",
                            "mutant", "status", "by"], tablefmt="github"),
            "",
        ]
    )
    written = out / "report.md"
    written.write_text(text)
    return written


HEADER = re.compile(
    r"^# Mutation — (?P<name>\S+) v(?P<version>\d+), PIT \S+$", re.M
)
KILLED = re.compile(r"^\*\*(?P<killed>\d+)/(?P<scored>\d+) killed", re.M)
EQUIVALENT = re.compile(r"^Equivalent: (?P<count>\d+|unread)$", re.M)


def quotable(manifest: dict, minimum: int) -> str:
    """The committed report's verdict on a manifest's cases, or a refusal.

    Reads `samples/<sample>/mutation/<name>.md`: the report `run` wrote,
    copied there, with its survivors read and an `Equivalent: N` line
    counting the ones that reading found equivalent. Raises `ValueError`
    when the report is missing, of another version, still unread, or kills
    fewer than `minimum` percent of the non-equivalent mutants.
    """
    path = (settings.SAMPLES / manifest["sample"] / "mutation"
            / f"{manifest['name']}.md")
    if not path.is_file():
        raise ValueError(f"{path} is missing: run `main.py mutation` first")
    text = path.read_text()
    header, killed, equivalent = (
        HEADER.search(text), KILLED.search(text), EQUIVALENT.search(text)
    )
    if header is None or killed is None or equivalent is None:
        raise ValueError(
            f"{path} has no header, killed count or `Equivalent: N` line"
        )
    if (header["name"], int(header["version"])) != (
        manifest["name"], manifest["version"]
    ):
        raise ValueError(
            f"{path} measures {header['name']} v{header['version']}; the "
            f"manifest is {manifest['name']} v{manifest['version']}"
        )
    if equivalent["count"] == "unread":
        raise ValueError(f"{path}: read its survivors and count equivalents")
    graded = int(killed["scored"]) - int(equivalent["count"])
    share = 100 * int(killed["killed"]) / graded if graded else 0
    verdict = (
        f"{killed['killed']}/{graded} non-equivalent mutants killed "
        f"({share:.0f}%)"
    )
    if share < minimum:
        raise ValueError(f"{path}: {verdict}, under {minimum}%")
    return verdict
