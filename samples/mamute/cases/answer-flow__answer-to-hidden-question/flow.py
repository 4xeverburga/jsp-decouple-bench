"""E2E flow: mamute/answer-flow__answer-to-hidden-question

The case's seed leaves a question four trusted users have already
downvoted (vote count -4). A user signs up and opens it, and the answer
form shows. In a second tab of the same browser the seeded moderator
logs in and casts the fifth downvote, and the user logs back in. The
first tab still shows the form it loaded before that vote, and the user
submits an answer from it. Records what the app answers and what the
question list shows afterwards; it asserts nothing about either.

Moderator credentials come from the harness-injected environment only
(MAMUTE_ADMIN_USER / MAMUTE_ADMIN_PASSWORD) — never hardcoded here.
The answering user is deterministic (fixed email/password); every case
gets its own fresh stack, so consecutive runs are identical.
"""

import os
import re

from settings import CASE_TIMEOUT_MS

ANSWERER_EMAIL = "answerer@bench.test"
ANSWERER_PASSWORD = "bench-answerer-pass"
ANSWERER_NAME = "Bench Answerer"
QUESTION_ID = 206
QUESTION_SLUG = "how-do-i-decouple-a-jsp-frontend-from-its-backend"
ANSWER_BODY = (
    "Expose the question list through a REST endpoint that returns JSON, "
    "then render it client side. Keep the JSP only as a fallback while "
    "you migrate each flow."
)
FORM = "form.answer-form"
DOWN = "a.down-arrow"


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


def _signup(page, base_url):
    _open(page, base_url + "/sign-up")
    page.fill("#name", ANSWERER_NAME)
    page.fill("#email", ANSWERER_EMAIL)
    page.fill("#password", ANSWERER_PASSWORD)
    page.fill("#password-confirmation", ANSWERER_PASSWORD)
    with page.expect_navigation(wait_until="load"):
        page.click("input[type=submit]")
    page.wait_for_load_state("networkidle")


def _login(page, base_url, email, password):
    _open(page, base_url + "/login")
    page.fill("input[name=email]", email)
    page.fill("input[name=password]", password)
    with page.expect_navigation(wait_until="load"):
        page.click("input[type=submit]")
    page.wait_for_load_state("networkidle")


def _fifth_downvote(page, question_url):
    _open(page, question_url)
    container = page.locator(".vote-container").first
    with page.expect_response("**/voto/negativo") as resp_info:
        container.locator(DOWN).click()
    assert resp_info.value.status == 200, (
        "downvote POST failed with HTTP %d" % resp_info.value.status
    )
    page.wait_for_function(
        "() => !document.querySelector("
        "'.vote-container .vote-option.stop')",
        timeout=CASE_TIMEOUT_MS,
    )
    count = container.locator(".vote-count").inner_text().strip()
    assert count == "-5", "expected the count '-5', got %r" % count


def _alerts(page):
    """The text of every message box the page shows, in order."""
    return [
        " ".join(text.split())
        for text in page.locator(".message").all_inner_texts()
        if text.strip()
    ]


def run(page, base_url):
    admin_user = os.environ["MAMUTE_ADMIN_USER"]
    admin_password = os.environ["MAMUTE_ADMIN_PASSWORD"]
    question_url = "%s/%d-%s" % (base_url, QUESTION_ID, QUESTION_SLUG)

    # --- arrange: the user opens the question, the form shows -------------
    _signup(page, base_url)
    _open(page, question_url)
    assert page.locator(FORM).count() == 1, (
        "the answer form must show, got %s" % page.url
    )

    # --- arrange: meanwhile the fifth downvote hides the question ---------
    other = page.context.new_page()
    _open(other, base_url + "/logout")
    _login(other, base_url, admin_user, admin_password)
    _fifth_downvote(other, question_url)
    _open(other, base_url + "/logout")
    _login(other, base_url, ANSWERER_EMAIL, ANSWERER_PASSWORD)
    other.close()

    # --- act: the user answers from the page loaded before that vote ------
    dom_before = _normalize(page.content())
    page.fill(FORM + " textarea[name=description]", ANSWER_BODY)
    with page.expect_navigation(wait_until="load") as navigation:
        page.locator(FORM + " input[type=submit]").click()
    page.wait_for_load_state("networkidle")
    response = navigation.value
    status_result = response.status if response is not None else None

    alerts_result = _alerts(page)
    dom_result = _normalize(page.content())
    _open(page, base_url + "/")
    dom_list = _normalize(page.content())

    return {
        "question_url": question_url,
        "dom_before": dom_before,
        "status_result": status_result,
        "alerts_result": alerts_result,
        "dom_result": dom_result,
        "dom_list": dom_list,
    }
