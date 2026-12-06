"""Playing one case: its flow, its golden, and the difference.

A case is a directory under `samples/<sample>/cases/`. Its `flow.py` drives
the app with Playwright and `expect.json` (the frozen artifacts and the
database delta). The golden is read as JSON; the flow is loaded by path,
because a case is data: adding one must not mean touching Python.
"""

import hashlib
import importlib.util
import json
from pathlib import Path
from uuid import uuid4

import settings

from .artifacts import normalize, reduce
from .delta import canonical

# The goldens a case can be compared against. Every case has `expect`,
# what the pristine pin does; a defect case has `repaired` beside it,
# what the pin does with the case's `repair.patch` applied.
EXPECT = "expect"
REPAIRED = "repaired"


def load(path: Path, name: str):
    """A module from its file: no package layout to satisfy."""
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def golden_path(slug: str, case: str, reference: str) -> Path:
    return settings.SAMPLES / slug / "cases" / case / f"{reference}.json"


def golden(slug: str, case: str, reference: str) -> dict:
    return json.loads(golden_path(slug, case, reference).read_text())


def repair(slug: str, case: str) -> Path:
    """A defect case's reference fix, a diff against the pin."""
    return settings.SAMPLES / slug / "cases" / case / "repair.patch"


def contract(slug: str, case: str) -> dict:
    """The case's hand-written half: what it drives, and which rows it owns.

    `expect.json` is generated and owns the values; `case.json` is the
    author's declaration of which tables and columns the behaviour touches.
    Capturing reads it — replay needs only the frozen golden.
    """
    case_dir = settings.SAMPLES / slug / "cases" / case
    return json.loads((case_dir / "case.json").read_text())


def seed(slug: str, case: str) -> Path | None:
    """The case's own rows, loaded after the dump; None if it has none."""
    path = settings.SAMPLES / slug / "cases" / case / "seed.sql"
    return path if path.is_file() else None


def seed_digest(slug: str, case: str) -> str | None:
    """What a golden records of the seed it was captured on."""
    path = seed(slug, case)
    if path is None:
        return None
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _screenshot(page, slug: str, case: str) -> str | None:
    """Stage the page a case ended on, under out/evidence.

    The name carries a random suffix so two runs of the same case — of the
    same manifest, with different trees — never write the same file. The
    scorer keeps the file only if the case actually fails.

    Best effort: a case that failed must report why it failed, not a second
    error from the camera.
    """
    target = settings.EVIDENCE / slug / f"{case}-{uuid4().hex[:8]}.png"
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        page.screenshot(path=str(target), full_page=True)
    except Exception:
        return None
    return str(target.relative_to(settings.ROOT))


class FlowAssertionError(Exception):
    """The app did the wrong thing — a failed case, not a broken bench.

    A flow asserts what the user should have seen. When that assertion
    fails, or the page never reaches the signal it waits for, the verdict is
    `INCORRECT`: the submission behaved differently. Only an exception that
    is *not* one of these (no stack, no credentials, a corrupt golden) is
    infrastructure, and only that may leave a case unmeasured.
    """

    def __init__(self, case: str, screenshot: str | None, reason: str) -> None:
        self.case = case
        self.screenshot = screenshot
        self.reason = reason
        super().__init__(f"{case}: {reason}")


def drive(slug: str, case: str, base_url: str) -> tuple[dict, str | None]:
    """Run one case's flow against the stack at ``base_url``; report it.

    ``base_url`` is the stack's own (`Stack.base_url`): stacks of one
    sample run side by side, each on its own port.

    The page it ended on is staged beside the artifacts, always: whether
    the case passes is not known here, and the classic failure is DB-only
    (the DOM shows the right count, no row was written), so a picture only
    of the failures `drive` can already see would miss the important ones.
    """
    from playwright.sync_api import TimeoutError as PlaywrightTimeout
    from playwright.sync_api import sync_playwright

    case_dir = settings.SAMPLES / slug / "cases" / case
    flow = load(case_dir / "flow.py", f"flow_{case.replace('-', '_')}")

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=settings.HEADLESS)
        context = browser.new_context(
            viewport={
                "width": settings.VIEWPORT_WIDTH,
                "height": settings.VIEWPORT_HEIGHT,
            },
            locale=settings.LOCALE,
            timezone_id=settings.TIMEZONE_ID,
        )
        page = context.new_page()
        try:
            actual = normalize(flow.run(page, base_url), base_url)
            shot = _screenshot(page, slug, case)
        except Exception as error:
            shot = _screenshot(page, slug, case)
            if isinstance(error, (AssertionError, PlaywrightTimeout)):
                raise FlowAssertionError(
                    case, shot, f"{type(error).__name__}: {error}"[:600]
                ) from error
            raise
        finally:
            browser.close()

    return actual, shot


def compare(
    slug: str, case: str, reference: str, actual: dict, shot: str | None
) -> dict:
    """The artifacts a flow returned, against one of the case's goldens.

    A difference is not left as a list of keys: the page it happened on
    stays staged under out/evidence, because "the count differs" is not
    evidence.
    """
    expect = reduce(golden(slug, case, reference)["artifacts"])
    differing = [key for key in expect if actual.get(key) != expect[key]]
    return {"differing": differing, "screenshot": shot}


def rows_differing(
    slug: str, case: str, reference: str, deltas: dict
) -> list[str]:
    """The tables whose delta is not the one that golden froze."""
    tables = golden(slug, case, reference)["db"]["tables"]
    return [
        table
        for table, spec in tables.items()
        if canonical(deltas[table]) != canonical(spec)
    ]
