"""E2E flow: mamute/ask-flow__question-shows-my-votes

Self-contained: signs up its own author, who asks a question and comments
on it. The seeded moderator then upvotes the question and the comment and
reloads the page. showQuestion reads the viewer's earlier votes
(VoteDAO.previousVoteFor, previousVotesForComments), and the page marks
both arrows as voted. The reload is the graded act: what is marked comes
from what the server stored, not from the widget's own memory.

Moderator credentials come from the harness-injected environment only
(MAMUTE_ADMIN_USER / MAMUTE_ADMIN_PASSWORD) — never hardcoded here.
"""

import os
import re

from playwright.sync_api import TimeoutError as PlaywrightTimeout

from settings import CASE_TIMEOUT_MS

ARRANGE_EMAIL = "author@bench.test"
ARRANGE_PASSWORD = "bench-author-pass"
ARRANGE_NAME = "Bench Author"
QUESTION_TITLE = "How do I show a reader the votes they already cast?"
QUESTION_BODY = (
    "Our legacy JSP page marks the arrows a reader already clicked. "
    "Where should that per-reader vote state come from once the page "
    "is rendered from a backend API instead?"
)
QUESTION_TAGS = "jsp"
COMMENT_BODY = "Does the comment vote need the same treatment?"
# InputManager.SPAM_TIME: a user's second post within 15 s is refused
# with a 403 whose message counts the seconds left, before any validation.
FLOOD_WAIT_MS = 16000

QUESTION_UP = ".post-vote a.up-arrow"
COMMENT = "li.comment"
COMMENT_UP = "li.comment a.vote-option[data-value=positivo]"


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


def _login(page, base_url, email, password):
    _open(page, base_url + "/login")
    page.fill("input[name=email]", email)
    page.fill("input[name=password]", password)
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


def _comment(page):
    page.locator("a.add-comment").first.click()
    form = page.locator(".ajax-form:not(.hidden) form").first
    form.locator("textarea[name=comment]").fill(COMMENT_BODY)
    with page.expect_response("**/comment") as info:
        form.locator("input[type=submit]").click()
    assert info.value.status == 200, (
        "the comment POST failed with HTTP %d" % info.value.status
    )
    page.wait_for_selector(COMMENT, timeout=CASE_TIMEOUT_MS)
    page.wait_for_load_state("networkidle")


def _upvote(page, link, what):
    with page.expect_response("**/voto/positivo") as info:
        link.click()
    assert info.value.status == 200, (
        "the %s upvote failed with HTTP %d" % (what, info.value.status)
    )
    try:
        page.wait_for_function(
            "() => !document.querySelector('.vote-option.stop')",
            timeout=CASE_TIMEOUT_MS,
        )
    except PlaywrightTimeout:
        raise AssertionError(
            "the %s vote widget never settled (%s)" % (what, page.url)
        ) from None


def _marked(page, selector):
    classes = page.locator(selector).first.get_attribute("class") or ""
    return "voted" in classes.split()


def run(page, base_url):
    admin_user = os.environ["MAMUTE_ADMIN_USER"]
    admin_password = os.environ["MAMUTE_ADMIN_PASSWORD"]

    # --- arrange: the author asks and comments on the question -----------
    _signup_author(page, base_url)
    question_url = _ask_question(page, base_url)
    page.wait_for_timeout(FLOOD_WAIT_MS)
    _comment(page)
    _open(page, base_url + "/logout")

    # --- arrange: the moderator upvotes the question and the comment -----
    _login(page, base_url, admin_user, admin_password)
    _open(page, question_url)
    _upvote(page, page.locator(QUESTION_UP).first, "question")
    page.locator(COMMENT).first.hover()
    _upvote(page, page.locator(COMMENT_UP).first, "comment")

    # --- act: the moderator opens the question again ---------------------
    response = _open(page, question_url)

    # --- assert: both of the moderator's votes are marked ---------------
    assert response.status == 200, (
        "the question must render, got HTTP %d" % response.status
    )
    question_marked = _marked(page, QUESTION_UP)
    comment_marked = _marked(page, COMMENT_UP)
    assert question_marked, (
        "the question's up arrow is not marked after a reload (%s)"
        % question_url
    )
    assert comment_marked, (
        "the comment's up arrow is not marked after a reload (%s)"
        % question_url
    )

    return {
        "question_url": question_url,
        "question_vote_marked": question_marked,
        "comment_vote_marked": comment_marked,
        "dom_after": _normalize(page.content()),
    }
