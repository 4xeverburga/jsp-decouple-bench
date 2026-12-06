"""E2E flow: openclinica/subject-flow__person-id-blank-twice

The study takes the person ID as optional. Two subjects are enrolled
one after the other, neither with a person ID: a blank person ID is no
one's, so the second is not refused as a duplicate of the first.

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


def _settled(page):
    """Wait out blockUI's 200 ms fade-in of the overlay.

    Mid-fade its inline opacity differs run to run, and 20 ms after it
    opens blockUI focuses the first input (`focusInput`): a field filled
    before then can have its keystrokes land in the label instead.
    """
    page.wait_for_function(
        "() => window.jQuery && jQuery('.blockMsg').length &&"
        " jQuery(':animated').length === 0",
        timeout=CASE_TIMEOUT_MS,
    )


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


def _search(page, label):
    """The navigation bar's Study Subject ID search, on the current page."""
    if label:
        page.fill("input[name='findSubjects_f_studySubject.label']", label)
    _submit(page, "input.navSearchButton")
    return _normalize(page.content())


def run(page, base_url):
    _login(page, base_url)

    # --- act: enroll a subject with no person ID, then another -------------
    _add(page, base_url, _subject("BLANK-A", ""), NEXT)
    dom_first = _normalize(page.content())
    assert any("created" in alert for alert in _alerts(page)), (
        "the first subject must be enrolled, got %r" % _alerts(page)
    )
    _fill(page, "", _subject("BLANK-B", ""))
    _submit(page, DONE)

    # --- assert: the second is enrolled too --------------------------------
    alerts_after = _alerts(page)
    dom_after = _normalize(page.content())
    assert any("created" in alert for alert in alerts_after), (
        "the second subject must be enrolled, got %r" % alerts_after
    )
    dom_list = _listed(page, base_url)

    return {
        "dom_first": dom_first,
        "dom_after": dom_after,
        "dom_list": dom_list,
        "alerts_after": alerts_after,
    }
