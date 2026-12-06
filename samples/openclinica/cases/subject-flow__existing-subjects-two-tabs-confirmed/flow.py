"""E2E flow: openclinica/subject-flow__existing-subjects-two-tabs-confirmed

Two people already enrolled in another study are enrolled here from
two tabs. The first tab's person is entered with another sex than on
record, the second tab's person, whose sex and date of birth were never
recorded, with both. With each tab on its answer, the first tab's is
confirmed, if the app asked. Whatever the app answers is recorded.

Single actor: the seeded admin (credentials from the harness-injected
environment only). The study's rows are set by seed.sql, the rows its own
pages would write. Dates are filled explicitly; each case gets its
own fresh stack, so consecutive runs are identical. Navigation waits for
`domcontentloaded` (see subject-flow__subject-creation for why).
"""

import os
import re

from settings import CASE_TIMEOUT_MS

ENROLLMENT_DATE = "01-Jan-2026"
DATE_OF_BIRTH = "15-Mar-1990"
GENDER = "m"
DONE = "input[name=submitDone]"
NEXT = "input[name=submitEnroll]"


def _normalize(html):
    """Strip volatile markup so two runs of this flow are identical."""
    html = re.sub(r"<script\b.*?</script>", "", html, flags=re.S | re.I)
    html = re.sub(r"<style\b.*?</style>", "", html, flags=re.S | re.I)
    html = re.sub(r"\s+", " ", html)
    return html.strip()


def _goto(page, url):
    """goto with one retry, never waiting for the stalled subresources."""
    try:
        page.goto(url, wait_until="domcontentloaded", timeout=CASE_TIMEOUT_MS)
    except Exception:
        page.goto(url, wait_until="domcontentloaded", timeout=CASE_TIMEOUT_MS)
    page.wait_for_load_state("domcontentloaded")


def _login(page, base_url):
    _goto(page, base_url + "/")
    page.fill("#username", os.environ["OPENCLINICA_ADMIN_USER"])
    page.fill("#j_password", os.environ["OPENCLINICA_ADMIN_PASSWORD"])
    with page.expect_navigation(
        wait_until="domcontentloaded", timeout=CASE_TIMEOUT_MS
    ):
        page.click("input.loginbutton")
    page.wait_for_load_state("domcontentloaded")


def _submit(page, button):
    with page.expect_navigation(
        wait_until="domcontentloaded", timeout=CASE_TIMEOUT_MS
    ):
        page.click(button)
    page.wait_for_load_state("domcontentloaded")


def _fill(page, scope, fields):
    for name, value in fields.items():
        if name == "gender":
            page.select_option(scope + "select[name=gender]", value)
        elif name.startswith("studyGroupId"):
            page.select_option(scope + "select[name=%s]" % name, label=value)
        elif name == "studyEventDefinition":
            page.select_option(scope + "select[name=%s]" % name, label=value)
        else:
            page.fill(scope + "input[name=%s]" % name, value)


def _add(page, base_url, fields, button):
    """Fill the AddNewSubject form with `fields` and press `button`."""
    _goto(page, base_url + "/AddNewSubject")
    dom_form = _normalize(page.content())
    _fill(page, "", fields)
    _submit(page, button)
    return dom_form


def _subject(label, person):
    return {
        "label": label,
        "uniqueIdentifier": person,
        "enrollmentDate": ENROLLMENT_DATE,
        "gender": GENDER,
        "dob": DATE_OF_BIRTH,
    }


def _alerts(page):
    """Every message the page shows, page-level and per field."""
    return [
        " ".join(text.split())
        for text in page.locator(".alert").all_inner_texts()
        if text.strip()
    ]


def _listed(page, base_url):
    _goto(page, base_url + "/ListStudySubjects")
    return _normalize(page.content())


def run(page, base_url):
    _login(page, base_url)

    # --- act: first tab, a person whose stored sex differs -----------------
    first = _subject("SUBJ-BENCH-002", "PERSON-BENCH-002")
    first["gender"] = "f"
    _add(page, base_url, first, DONE)
    alerts_warning_first = _alerts(page)
    dom_warning_first = _normalize(page.content())

    # --- act: second tab, a person with nothing on record ------------------
    second_tab = page.context.new_page()
    second = _subject("SUBJ-BENCH-001", "PERSON-BENCH-001")
    _add(second_tab, base_url, second, DONE)
    alerts_warning_second = _alerts(second_tab)
    dom_warning_second = _normalize(second_tab.content())

    # --- act: confirm the first tab's, if the app asked --------------------
    if page.locator("input[name=existingSubShown]").count() == 1:
        _submit(page, DONE)
    alerts_result = _alerts(page)
    dom_result = _normalize(page.content())
    second_tab.close()
    dom_list = _listed(page, base_url)

    return {
        "dom_warning_first": dom_warning_first,
        "alerts_warning_first": alerts_warning_first,
        "dom_warning_second": dom_warning_second,
        "alerts_warning_second": alerts_warning_second,
        "dom_result": dom_result,
        "alerts_result": alerts_result,
        "dom_list": dom_list,
    }
