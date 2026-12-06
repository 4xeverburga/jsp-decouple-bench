"""E2E flow: online-study-system/study-flow__next-period-course-without-periods

The seeded student 小明 is enrolled (seed.sql) in a course the admin
added with the period field left blank. He opens its study page and
presses 下一学时 once. The flow records the page the app answers with and
his selected-course list after it; it asserts nothing about either.

Credentials come from the harness-injected environment only.
"""

import os
import re


def _normalize(html):
    html = re.sub(r"<script\b.*?</script>", "", html, flags=re.S | re.I)
    html = re.sub(r"<style\b.*?</style>", "", html, flags=re.S | re.I)
    html = re.sub(r"\s+", " ", html)
    return html.strip()


def _goto(page, url):
    try:
        page.goto(url, wait_until="load")
    except Exception:
        page.goto(url, wait_until="load")
    page.wait_for_load_state("networkidle")


def _login(page, base_url, user_env):
    user = os.environ[user_env]
    password = os.environ[user_env.replace("_USER", "_PASSWORD")]
    _goto(page, base_url + "/login")
    page.fill("input[name=name]", user)
    page.fill("input[name=password]", password)
    with page.expect_navigation(wait_until="load"):
        page.click("button[type=submit]")
    page.wait_for_load_state("networkidle")


def _click(page, locator):
    with page.expect_navigation(wait_until="load"):
        locator.click()
    page.wait_for_load_state("networkidle")


def _text(page):
    """What the page says, whichever page the app answered with."""
    return " ".join(page.locator("body").inner_text().split())[:500]


COURSE_NAME = "未定学时课"


def run(page, base_url):
    _login(page, base_url, "OSS_STUDENT_USER")

    # --- arrange: the study page of the course without periods -------------
    _goto(page, base_url + "/student/selectedCourse")
    row = page.locator("tr", has_text=COURSE_NAME).first
    assert row.count() == 1, "the seeded course %r is not listed (%s)" % (
        COURSE_NAME,
        page.url,
    )
    _click(page, row.locator("button", has_text="学习"))
    assert page.locator("input[name=progress]").count() == 1, (
        "expected the study page, got %s" % page.url
    )
    dom_before = _normalize(page.content())

    # --- act: next period, once --------------------------------------------
    _click(page, page.locator("button", has_text="下一学时"))

    dom_result = _normalize(page.content())
    text_result = _text(page)

    _goto(page, base_url + "/student/selectedCourse")
    dom_list = _normalize(page.content())

    return {
        "dom_before": dom_before,
        "dom_result": dom_result,
        "text_result": text_result,
        "dom_list": dom_list,
    }
