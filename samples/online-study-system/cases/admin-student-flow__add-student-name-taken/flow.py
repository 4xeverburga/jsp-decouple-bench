"""E2E flow: online-study-system/admin-student-flow__add-student-name-taken

The seeded admin fills the add-student form with the login name of a
student who already exists and submits it once. The flow records the
page the app answers with and the student list after it; it asserts
nothing about either.

Both dates are filled explicitly. Credentials and the taken name come
from the harness-injected environment only.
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


def run(page, base_url):
    taken = os.environ["OSS_STUDENT2_USER"]
    _login(page, base_url, "OSS_ADMIN_USER")

    _goto(page, base_url + "/admin/showStudent")
    dom_before = _normalize(page.content())
    assert taken in dom_before, "student %r must already exist" % taken

    _click(page, page.locator("button", has_text="添加学生信息"))
    assert "/admin/addStudent" in page.url, (
        "expected the add-student form, got %s" % page.url
    )

    # --- act: one submit under the taken name ------------------------------
    page.fill("input[name=name]", taken)
    page.fill("input[name=birthday]", "2000-01-01")
    page.fill("input[name=registerTime]", "2020-01-01")
    _click(page, page.locator("button[type=submit]"))

    dom_result = _normalize(page.content())
    text_result = _text(page)

    _goto(page, base_url + "/admin/showStudent")
    dom_list = _normalize(page.content())

    return {
        "dom_before": dom_before,
        "dom_result": dom_result,
        "text_result": text_result,
        "dom_list": dom_list,
    }
