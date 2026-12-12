"""E2E flow: openclinica/subject-flow__generated-subject-id-editable

The study generates the study subject ID but lets it be edited: the
form offers the placeholder in a field that can be typed over, and
the subject is enrolled under the ID typed in its place.

Single actor: the seeded admin (credentials from the harness-injected
environment only). The study's parameter is set by seed.sql, the row its
Update Study page writes. Dates are filled explicitly; each case gets its
own fresh stack, so consecutive runs are identical. Navigation waits for
`domcontentloaded` (see subject-flow__subject-creation for why).
"""

import os
import re

from settings import CASE_TIMEOUT_MS

SUBJECT_LABEL = "SUBJ-BENCH-001"
PERSON_ID = "PERSON-BENCH-001"
ENROLLMENT_DATE = "01-Jan-2026"
DATE_OF_BIRTH = "15-Mar-1990"
GENDER = "m"
DONE = "input[name=submitDone]"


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


def _fill(page, fields):
    for name, value in fields.items():
        if name == "gender":
            page.select_option("select[name=gender]", value)
        else:
            page.fill("input[name=%s]" % name, value)


def _submit(page, button):
    with page.expect_navigation(
        wait_until="domcontentloaded", timeout=CASE_TIMEOUT_MS
    ):
        page.click(button)
    page.wait_for_load_state("domcontentloaded")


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

    _goto(page, base_url + "/AddNewSubject")
    dom_before = _normalize(page.content())
    label = page.locator("input[name=label]")
    assert label.is_editable(), "the ID can be typed over"
    label_before = label.input_value()
    assert label_before, "the form offers a generated ID"
    _fill(
        page,
        {
            "label": SUBJECT_LABEL,
            "uniqueIdentifier": PERSON_ID,
            "enrollmentDate": ENROLLMENT_DATE,
            "gender": GENDER,
            "dob": DATE_OF_BIRTH,
        },
    )
    _submit(page, DONE)

    subject_url = page.url
    dom_after = _normalize(page.content())
    assert page.locator("text=" + SUBJECT_LABEL).count() > 0, (
        "expected %r on the page the add lands on" % SUBJECT_LABEL
    )
    dom_list = _listed(page, base_url)
    assert page.locator("text=" + SUBJECT_LABEL).count() > 0, (
        "expected %r on the study-subject list" % SUBJECT_LABEL
    )

    return {
        "subject_url": subject_url,
        "label_before": label_before,
        "dom_before": dom_before,
        "dom_after": dom_after,
        "dom_list": dom_list,
    }
