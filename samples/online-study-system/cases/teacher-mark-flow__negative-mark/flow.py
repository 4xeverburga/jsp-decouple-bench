"""E2E flow: online-study-system/teacher-mark-flow__negative-mark

小明 has studied every period of course 1 and taken its exam (seed.sql).
The course's teacher 李老师 opens the mark page for him, types -5 and
submits the form once. The flow records the page the app answers with
and the grade page after it; it asserts nothing about either.

The form is submitted through its own POST action, as in
teacher-mark-flow__save-mark-sets-grade, which says why.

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


COURSE_NAME = "C语言从入门到放弃"
STUDENT_NAME = "小明"
MARK = "-5"


def run(page, base_url):
    _login(page, base_url, "OSS_TEACHER_USER")

    # --- arrange: the mark page of the student who took the exam -----------
    _goto(page, base_url + "/teacher/showCourse")
    row = page.locator("tr", has_text=COURSE_NAME).first
    _click(page, row.locator("button", has_text="课程管理"))
    assert "/teacher/gradeCourse" in page.url, (
        "expected the grade page, got %s" % page.url
    )
    grade_url = page.url
    dom_before = _normalize(page.content())

    grade_row = page.locator("tr", has_text=STUDENT_NAME).first
    _click(page, grade_row.locator("button", has_text="打分"))
    assert page.locator("input[name=mark]").count() == 1, (
        "expected the mark form, got %s" % page.url
    )
    dom_form = _normalize(page.content())

    # --- act: one submit with a negative mark ------------------------------
    page.fill("input[name=mark]", MARK)
    with page.expect_navigation(wait_until="load"):
        page.evaluate("document.getElementById('editfrom').submit()")
    page.wait_for_load_state("networkidle")

    dom_result = _normalize(page.content())
    text_result = _text(page)

    _goto(page, grade_url)
    dom_list = _normalize(page.content())

    return {
        "dom_before": dom_before,
        "dom_form": dom_form,
        "dom_result": dom_result,
        "text_result": text_result,
        "dom_list": dom_list,
    }
