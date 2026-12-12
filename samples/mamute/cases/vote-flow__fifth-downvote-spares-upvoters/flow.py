"""E2E flow: mamute/vote-flow__fifth-downvote-spares-upvoters

The case's seed leaves a question five trusted users downvoted and one
upvoted (vote count -4). The seeded moderator opens it from the question
list and downvotes it through the vote widget: the count reaches -5 and
VotingMachine removes the question and gives back the karma each
downvote cost its voter. The upvoter's karma is left as it was. A
visitor then finds the question neither in the list nor at its own
address (404).

Credentials come from the harness-injected environment only
(MAMUTE_ADMIN_USER / MAMUTE_ADMIN_PASSWORD) — never hardcoded here.
Every case gets its own fresh stack, so consecutive runs are identical.
"""

import os
import re

from settings import CASE_TIMEOUT_MS

QUESTION_TITLE = "How do I decouple a JSP frontend from its backend?"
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


def _login(page, base_url, email, password):
    _open(page, base_url + "/login")
    page.fill("input[name=email]", email)
    page.fill("input[name=password]", password)
    with page.expect_navigation(wait_until="load"):
        page.click("input[type=submit]")
    page.wait_for_load_state("networkidle")


def _listed(page):
    return page.locator("a", has_text=QUESTION_TITLE).count() > 0


def run(page, base_url):
    admin_user = os.environ["MAMUTE_ADMIN_USER"]
    admin_password = os.environ["MAMUTE_ADMIN_PASSWORD"]

    # --- arrange: the moderator opens the question from the list ---------
    _login(page, base_url, admin_user, admin_password)
    _open(page, base_url + "/")
    assert _listed(page), "the seeded question must be listed"
    link = page.locator("a", has_text=QUESTION_TITLE).first
    question_url = base_url + link.get_attribute("href")
    _open(page, question_url)

    container = page.locator(".vote-container").first
    count_before = container.locator(".vote-count").inner_text().strip()
    assert count_before == "-4", (
        "expected the seeded count '-4', got %r" % count_before
    )
    dom_before = _normalize(page.content())

    # --- act: the fifth downvote -----------------------------------------
    with page.expect_response("**/voto/negativo") as resp_info:
        container.locator(DOWN).click()
    assert resp_info.value.status == 200, (
        "downvote POST failed with HTTP %d" % resp_info.value.status
    )
    page.wait_for_function(
        "() => !document.querySelector('.vote-container .vote-option.stop')",
        timeout=CASE_TIMEOUT_MS,
    )
    count_after = container.locator(".vote-count").inner_text().strip()
    assert count_after == "-5", (
        "expected vote count '-5' after the downvote, got %r" % count_after
    )

    # --- assert: a visitor no longer finds the question -------------------
    _open(page, base_url + "/logout")
    _open(page, base_url + "/")
    listed_after = _listed(page)
    assert not listed_after, "a hidden question must leave the list"
    response = _open(page, question_url)
    status_after = response.status
    dom_after = _normalize(page.content())
    assert status_after == 404, (
        "a hidden question must be not found, got HTTP %d" % status_after
    )
    assert QUESTION_TITLE not in page.locator("body").inner_text()

    return {
        "question_url": question_url,
        "vote_count_before": count_before,
        "vote_count_after": count_after,
        "listed_after": listed_after,
        "status_after": status_after,
        "dom_before": dom_before,
        "dom_after": dom_after,
    }
