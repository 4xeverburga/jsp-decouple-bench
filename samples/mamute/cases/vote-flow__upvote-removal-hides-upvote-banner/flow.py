"""E2E flow: mamute/vote-flow__upvote-removal-hides-upvote-banner

The case's seed leaves a question the seeded moderator upvoted weeks
ago, so the question page shows them the banner asking them to upvote
more (User.isVotingEnough). The moderator clicks the highlighted up
arrow to take the vote back; on a reload the banner is gone, because
removing an upvote also records it as their last vote (User.votedUp).

Credentials come from the harness-injected environment only
(MAMUTE_ADMIN_USER / MAMUTE_ADMIN_PASSWORD) — never hardcoded here.
Every case gets its own fresh stack, so consecutive runs are identical.
"""

import os
import re

from settings import CASE_TIMEOUT_MS

QUESTION_PATH = "/206-how-do-i-decouple-a-jsp-frontend-from-its-backend"
UP = "a.up-arrow"
BANNER = "p.banner-mark-as-solution"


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


def _voted(container, arrow):
    classes = container.locator(arrow).get_attribute("class") or ""
    return "voted" in classes.split()


def run(page, base_url):
    admin_user = os.environ["MAMUTE_ADMIN_USER"]
    admin_password = os.environ["MAMUTE_ADMIN_PASSWORD"]
    _login(page, base_url, admin_user, admin_password)

    question_url = base_url + QUESTION_PATH
    container = _open(page, question_url)
    banner_before = page.locator(BANNER).count()
    assert banner_before == 1, (
        "a moderator who has not upvoted for weeks must see the banner"
    )
    assert _voted(container, UP), (
        "the up arrow must start voted"
    )
    dom_before = _normalize(page.content())

    count_after = _click(page, container, UP, "**/voto/remove/positivo")
    assert count_after == "0", (
        "the count should become '0', got %r" % count_after
    )

    _open(page, question_url)
    banner_after = page.locator(BANNER).count()
    dom_after = _normalize(page.content())
    assert banner_after == 0, (
        "after voting the banner must be gone, found %d" % banner_after
    )

    return {
        "question_url": question_url,
        "banner_before": banner_before,
        "vote_count_after": count_after,
        "banner_after": banner_after,
        "dom_before": dom_before,
        "dom_after": dom_after,
    }
