"""E2E flow: openclinica/subject-flow__year-of-birth-refused

The study collects only the year of birth. Three submits, each with
a year the form refuses (not a number, before 1000, in the far
future); each shows the form again with its reason and writes
nothing.

Single actor: the seeded admin (credentials from the harness-injected
environment only). The study's parameter is set by seed.sql, the row its
Update Study page writes. Dates are filled explicitly; each case gets its
own fresh stack, so consecutive runs are identical. Navigation waits for
`domcontentloaded` (see subject-flow__subject-creation for why).
"""

import datetime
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


YEARS = ["abc", "999", "3000"]


def _timeless(text):
    """The upper bound a refusal names is the current year."""
    return text.replace(str(datetime.date.today().year), "YYYY")


def _attempt(page, base_url, yob):
    _goto(page, base_url + "/AddNewSubject")
    _fill(
        page,
        {
            "label": SUBJECT_LABEL,
            "uniqueIdentifier": PERSON_ID,
            "enrollmentDate": ENROLLMENT_DATE,
            "gender": GENDER,
            "yob": yob,
        },
    )
    _submit(page, DONE)
    assert page.locator("input[name=yob]").count() == 1, (
        "a refused add must show the form again, got %s" % page.url
    )
    alerts = [_timeless(alert) for alert in _alerts(page)]
    assert alerts, "the refusal for %r must say why" % yob
    return alerts, _timeless(_normalize(page.content()))


def run(page, base_url):
    _login(page, base_url)

    alerts = {}
    doms = {}
    for index, yob in enumerate(YEARS):
        alerts[index], doms[index] = _attempt(page, base_url, yob)

    return {
        "alerts_not_a_number": alerts[0],
        "alerts_before_1000": alerts[1],
        "alerts_in_the_future": alerts[2],
        "dom_after": doms[2],
        "dom_list": _listed(page, base_url),
    }
