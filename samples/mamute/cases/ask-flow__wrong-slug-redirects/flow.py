"""E2E flow: mamute/ask-flow__wrong-slug-redirects

Self-contained: signs up its own author, who asks a question, then opens
the question by its id under a title that is not its own — an old link
after an edit, or a hand-typed one. showQuestion redirects to the
question's own slugged URL (redirectToRightUrl) and renders it there.

The arrange user is deterministic (fixed email/password); every case
gets its own fresh stack, so consecutive runs are identical.
"""

import re

from settings import CASE_TIMEOUT_MS

ARRANGE_EMAIL = "author@bench.test"
ARRANGE_PASSWORD = "bench-author-pass"
ARRANGE_NAME = "Bench Author"
QUESTION_TITLE = "Where does a question page live once it is decoupled?"
QUESTION_BODY = (
    "Our question pages are addressed by id and a slug of the title. "
    "When the page moves behind an API, how should a link with an "
    "outdated slug keep landing on the right page?"
)
QUESTION_TAGS = "jsp"
WRONG_SLUG = "an-outdated-title"


def _normalize(html):
    """Strip volatile markup so two runs of this flow are identical."""
    html = re.sub(r"<script\b.*?</script>", "", html, flags=re.S | re.I)
    html = re.sub(r"<style\b.*?</style>", "", html, flags=re.S | re.I)
    html = re.sub(r"\s+", " ", html)
    return html.strip()


def _open(page, url):
    response = page.goto(url)
    page.wait_for_load_state("networkidle")
    return response


def _signup_author(page, base_url):
    _open(page, base_url + "/sign-up")
    page.fill("#name", ARRANGE_NAME)
    page.fill("#email", ARRANGE_EMAIL)
    page.fill("#password", ARRANGE_PASSWORD)
    page.fill("#password-confirmation", ARRANGE_PASSWORD)
    with page.expect_navigation(wait_until="load"):
        page.click("input[type=submit]")
    page.wait_for_load_state("networkidle")


def _ask_question(page, base_url):
    _open(page, base_url + "/ask")
    page.fill("input[name=title]", QUESTION_TITLE)
    page.fill("textarea[name=description]", QUESTION_BODY)
    page.click(".select2-container")
    page.fill(".select2-input", QUESTION_TAGS)
    page.wait_for_selector(
        ".select2-result-selectable", timeout=CASE_TIMEOUT_MS
    )
    page.click(".select2-result-selectable")
    with page.expect_navigation(wait_until="load"):
        page.click("input[type=submit]")
    page.wait_for_load_state("networkidle")
    return page.url


def run(page, base_url):
    # --- arrange: the author asks a question -----------------------------
    _signup_author(page, base_url)
    question_url = _ask_question(page, base_url)
    path = question_url[len(base_url):]
    match = re.match(r"^/(\d+)-", path)
    assert match, "the question landed on an unexpected URL %r" % path
    wrong_url = "%s/%s-%s" % (base_url, match.group(1), WRONG_SLUG)

    # --- act: open the question under a slug that is not its own ---------
    response = _open(page, wrong_url)

    # --- assert: the page lands on the question's own URL ----------------
    assert response.status == 200, (
        "the question must render, got HTTP %d at %s"
        % (response.status, page.url)
    )
    assert page.url == question_url, (
        "expected a redirect to %r, stayed on %r" % (question_url, page.url)
    )

    return {
        "question_url": question_url,
        "landed_url": page.url,
        "dom_after": _normalize(page.content()),
    }
