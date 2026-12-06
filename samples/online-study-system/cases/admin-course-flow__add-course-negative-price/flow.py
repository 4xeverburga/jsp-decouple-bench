"""E2E flow: online-study-system/admin-course-flow__add-course-negative-price

The seeded admin fills the add-course form with a price of -50 and
submits it once. The flow records the page the app answers with and the
course list after it; it asserts nothing about either.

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


COURSE_NAME = "负价课程"
TEACHER_NAME = "李老师"


def run(page, base_url):
    _login(page, base_url, "OSS_ADMIN_USER")

    _goto(page, base_url + "/admin/showCourse")
    dom_before = _normalize(page.content())
    assert COURSE_NAME not in dom_before, (
        "course %r must not exist before the act" % COURSE_NAME
    )

    _click(page, page.locator("button", has_text="添加课程信息"))
    assert "/admin/addCourse" in page.url, (
        "expected the add-course form, got %s" % page.url
    )

    # --- act: one submit with a negative price -----------------------------
    page.fill("input[name=name]", COURSE_NAME)
    page.select_option("select[name=teacherId]", label=TEACHER_NAME)
    page.fill("input[name=period]", "10")
    page.fill("input[name=price]", "-50")
    _click(page, page.locator("button[type=submit]"))

    dom_result = _normalize(page.content())
    text_result = _text(page)

    _goto(page, base_url + "/admin/showCourse")
    dom_list = _normalize(page.content())

    return {
        "dom_before": dom_before,
        "dom_result": dom_result,
        "text_result": text_result,
        "dom_list": dom_list,
    }
