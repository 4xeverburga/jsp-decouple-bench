"""E2E flow: mamute/ask-flow__title-in-non-latin-script

Self-contained: signs up its own author and asks a question whose title
is written in Japanese, without spaces, with an English body and a new
tag. Records what the app answers and what the question list shows
afterwards; it asserts nothing about either.

The arrange user is deterministic (fixed email/password); every case
gets its own fresh stack, so consecutive runs are identical.
"""

import re

from settings import CASE_TIMEOUT_MS

ARRANGE_EMAIL = "author@bench.test"
ARRANGE_PASSWORD = "bench-author-pass"
ARRANGE_NAME = "Bench Author"
QUESTION_TITLE = "日本語だけで書いた質問のタイトルです、読めますか？"
QUESTION_BODY = (
    "I have a legacy JSP page that renders questions server side. "
    "What is the recommended way to expose the same data through REST "
    "endpoints instead of rendering HTML on the server?"
)
QUESTION_TAG = "jsp"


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


def _fill_question(page, base_url):
    """Fill the /ask form; select2 v3 hides the real tag input."""
    _open(page, base_url + "/ask")
    assert page.locator("input[name=title]").count() == 1, (
        "the ask form must show, got %s" % page.url
    )
    dom_form = _normalize(page.content())
    page.fill("input[name=title]", QUESTION_TITLE)
    page.fill("textarea[name=description]", QUESTION_BODY)
    page.click(".select2-container")
    page.fill(".select2-input", QUESTION_TAG)
    page.wait_for_selector(
        ".select2-result-selectable", timeout=CASE_TIMEOUT_MS
    )
    page.click(".select2-result-selectable")
    return dom_form


def _submit(page):
    with page.expect_navigation(wait_until="load") as navigation:
        page.click("input[type=submit]")
    page.wait_for_load_state("networkidle")
    response = navigation.value
    return response.status if response is not None else None


def _alerts(page):
    """The text of every message box the page shows, in order."""
    return [
        " ".join(text.split())
        for text in page.locator(".message").all_inner_texts()
        if text.strip()
    ]


def run(page, base_url):
    _signup_author(page, base_url)

    # --- act: ask with a title in a script the slug does not keep --------
    dom_before = _fill_question(page, base_url)
    status_result = _submit(page)

    alerts_result = _alerts(page)
    dom_result = _normalize(page.content())
    _open(page, base_url + "/")
    dom_list = _normalize(page.content())

    return {
        "dom_before": dom_before,
        "status_result": status_result,
        "alerts_result": alerts_result,
        "dom_result": dom_result,
        "dom_list": dom_list,
    }
