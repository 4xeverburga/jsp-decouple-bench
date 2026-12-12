"""E2E flow: mamute/vote-flow__fifth-upvote-to-one-author-earns-no-karma

The case's seed leaves one author with five questions and no votes. The
seeded moderator upvotes all five through the vote widget. Every count
goes 0 -> 1, but MassiveVote counts karma for at most four votes from
one voter to one author within a day: the first four upvotes give the
author +5 each, the fifth is recorded as MASSIVE_VOTE_IGNORED and gives
nothing. The DB delta carries the difference.

Credentials come from the harness-injected environment only
(MAMUTE_ADMIN_USER / MAMUTE_ADMIN_PASSWORD) — never hardcoded here.
Every case gets its own fresh stack, so consecutive runs are identical.
"""

import os
import re

from settings import CASE_TIMEOUT_MS

# The seed's five questions: (id, sluggedTitle).
QUESTIONS = [
    (206, "question-one-on-decoupling-a-jsp-page-from-its-backend"),
    (208, "question-two-on-decoupling-a-jsp-page-from-its-backend"),
    (210, "question-three-on-decoupling-a-jsp-page-from-its-backend"),
    (212, "question-four-on-decoupling-a-jsp-page-from-its-backend"),
    (214, "question-five-on-decoupling-a-jsp-page-from-its-backend"),
]
UP = "a.up-arrow"


def _normalize(html):
    """Strip volatile markup so two runs of this flow are identical."""
    html = re.sub(r"<script\b.*?</script>", "", html, flags=re.S | re.I)
    html = re.sub(r"<style\b.*?</style>", "", html, flags=re.S | re.I)
    html = re.sub(r"\s+", " ", html)
    return html.strip()


def _open(page, url):
    page.goto(url)
    page.wait_for_load_state("networkidle")
    return page.locator(".vote-container").first


def _login(page, base_url, email, password):
    page.goto(base_url + "/login")
    page.wait_for_load_state("networkidle")
    page.fill("input[name=email]", email)
    page.fill("input[name=password]", password)
    with page.expect_navigation(wait_until="load"):
        page.click("input[type=submit]")
    page.wait_for_load_state("networkidle")


def _click(page, container, arrow, route):
    """Click an arrow and wait until the widget has applied the answer."""
    with page.expect_response(route) as resp_info:
        container.locator(arrow).click()
    assert resp_info.value.status == 200, "%s failed with HTTP %d" % (
        route,
        resp_info.value.status,
    )
    page.wait_for_function(
        "() => !document.querySelector("
        "'.vote-container .vote-option.stop')",
        timeout=CASE_TIMEOUT_MS,
    )
    return container.locator(".vote-count").inner_text().strip()


def run(page, base_url):
    admin_user = os.environ["MAMUTE_ADMIN_USER"]
    admin_password = os.environ["MAMUTE_ADMIN_PASSWORD"]
    _login(page, base_url, admin_user, admin_password)

    urls = ["%s/%d-%s" % (base_url, qid, slug) for qid, slug in QUESTIONS]
    counts = []
    dom_before = dom_after = None
    for index, url in enumerate(urls):
        container = _open(page, url)
        if index == len(urls) - 1:
            dom_before = _normalize(page.content())
        count = _click(page, container, UP, "**/voto/positivo")
        assert count == "1", (
            "upvote %d of 5 should give '1', got %r" % (index + 1, count)
        )
        counts.append(count)

    # A reload of the fifth question agrees with the widget.
    container = _open(page, urls[-1])
    counts.append(container.locator(".vote-count").inner_text().strip())
    dom_after = _normalize(page.content())

    return {
        "question_urls": urls,
        "vote_counts": counts,
        "dom_before": dom_before,
        "dom_after": dom_after,
    }
