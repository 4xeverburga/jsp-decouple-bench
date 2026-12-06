"""E2E flow: mamute/vote-flow__withdrawn-upvotes-spend-karma-quota

The case's seed leaves one author with one question and no votes. The
seeded moderator upvotes it and takes the vote back, twice, each time
from a freshly loaded page, then upvotes it a third time and leaves that
vote standing. Records the widget's counts, the answer to the last vote
and the question page afterwards; the DB delta carries what the author
earned.

Credentials come from the harness-injected environment only
(MAMUTE_ADMIN_USER / MAMUTE_ADMIN_PASSWORD) — never hardcoded here.
Every case gets its own fresh stack, so consecutive runs are identical.
"""

import os
import re

from settings import CASE_TIMEOUT_MS

QUESTION_ID = 206
QUESTION_SLUG = "question-one-on-decoupling-a-jsp-page-from-its-backend"
UP = "a.up-arrow"
VOTE = "**/voto/positivo"
REMOVAL = "**/voto/remove/positivo"
WITHDRAWN_VOTES = 2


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


def _click(page, container, route):
    """Click the up arrow; the answer's status and the widget's count."""
    with page.expect_response(route) as resp_info:
        container.locator(UP).click()
    status = resp_info.value.status
    page.wait_for_function(
        "() => !document.querySelector("
        "'.vote-container .vote-option.stop')",
        timeout=CASE_TIMEOUT_MS,
    )
    return status, container.locator(".vote-count").inner_text().strip()


def run(page, base_url):
    admin_user = os.environ["MAMUTE_ADMIN_USER"]
    admin_password = os.environ["MAMUTE_ADMIN_PASSWORD"]
    _login(page, base_url, admin_user, admin_password)
    question_url = "%s/%d-%s" % (base_url, QUESTION_ID, QUESTION_SLUG)

    # --- arrange: upvote and take it back, twice --------------------------
    counts = []
    for turn in range(WITHDRAWN_VOTES):
        for route, expected in ((VOTE, "1"), (REMOVAL, "0")):
            container = _open(page, question_url)
            status, count = _click(page, container, route)
            assert status == 200 and count == expected, (
                "turn %d, %s: HTTP %d, count %r, expected %r"
                % (turn + 1, route, status, count, expected)
            )
            counts.append(count)

    # --- act: the third upvote, left standing -----------------------------
    container = _open(page, question_url)
    dom_before = _normalize(page.content())
    status_result, count = _click(page, container, VOTE)
    counts.append(count)

    container = _open(page, question_url)
    counts.append(container.locator(".vote-count").inner_text().strip())
    dom_result = _normalize(page.content())

    return {
        "question_url": question_url,
        "vote_counts": counts,
        "status_result": status_result,
        "dom_before": dom_before,
        "dom_result": dom_result,
    }
