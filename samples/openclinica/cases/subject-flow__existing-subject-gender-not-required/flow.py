"""E2E flow: openclinica/subject-flow__existing-subject-gender-not-required

A person already enrolled in another study, recorded there as male, is
enrolled here, in a study that does not ask for the sex, with a
different date of birth. The app asks to confirm, showing what differs
and leaving the sex out; on confirmation the new enrollment is written.

Single actor: the seeded admin (credentials from the harness-injected
environment only). Dates are filled explicitly; each case gets its own
fresh stack, so consecutive runs are identical. Navigation waits for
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

    # --- act: enroll a person who is already in another study --------------
    fields = {
        **_subject("SUBJ-BENCH-001", "PERSON-BENCH-001"),
        "dob": "20-Apr-1985",
    }
    del fields["gender"]
    dom_before = _add(page, base_url, fields, DONE)

    # --- assert: the app asks first, naming what differs -------------------
    alerts_warning = _alerts(page)
    dom_warning = _normalize(page.content())
    assert page.locator("input[name=existingSubShown]").count() == 1, (
        "the existing-subject page must be shown, got %s" % page.url
    )

    # --- act: confirm -------------------------------------------------------
    _submit(page, DONE)
    alerts_after = _alerts(page)
    dom_after = _normalize(page.content())
    assert page.locator("text=" + fields["label"]).count() > 0, (
        "the page after the confirmation must name the subject, got %s"
        % page.url
    )
    dom_list = _listed(page, base_url)

    return {
        "dom_before": dom_before,
        "dom_warning": dom_warning,
        "alerts_warning": alerts_warning,
        "dom_after": dom_after,
        "dom_list": dom_list,
        "alerts_after": alerts_after,
    }
