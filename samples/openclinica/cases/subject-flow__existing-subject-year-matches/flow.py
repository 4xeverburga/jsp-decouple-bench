"""E2E flow: openclinica/subject-flow__existing-subject-year-matches

A person already enrolled in another study is enrolled here, in a
study that collects only the year of birth and generates study subject
IDs, not editable. The year entered matches the stored birth date, so
the app enrolls the stored subject with no confirmation page, under a
generated ID; "Save and Add Next Subject" returns the form, its ID to be
generated again. That form keeps the person ID, gender and year just
entered, a defect pinned on its own by
subject-flow__save-and-add-next-keeps-previous-person: those three
fields are cleared here before the page is compared.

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


def _without_previous_person(html):
    """The returned form with the three fields the defect fills cleared."""
    html = re.sub(
        r'(name="(?:uniqueIdentifier|yob)"[^>]*?value=")[^"]*"', r'\1"', html
    )
    return re.sub(
        r'(<select name="gender".*?</select>)',
        lambda match: match.group(1).replace(' selected=""', ""),
        html,
        flags=re.S,
    )


def run(page, base_url):
    _login(page, base_url)

    # --- act: enroll a person who is already in another study --------------
    fields = _subject("", "PERSON-BENCH-001")
    del fields["label"], fields["dob"]
    fields["yob"] = "1990"
    dom_before = _add(page, base_url, fields, NEXT)

    # --- assert: enrolled with no confirmation; the form again -------------
    alerts_after = _alerts(page)
    dom_after = _without_previous_person(_normalize(page.content()))
    assert page.locator("input[name=existingSubShown]").count() == 0, (
        "a matching year must not be confirmed"
    )
    assert any("created" in alert for alert in alerts_after), (
        "expected the confirmation, got %r" % alerts_after
    )
    assert page.locator("input[name=uniqueIdentifier]").count() == 1, (
        "expected the form again, got %s" % page.url
    )
    dom_list = _listed(page, base_url)

    return {
        "dom_before": dom_before,
        "dom_after": dom_after,
        "dom_list": dom_list,
        "alerts_after": alerts_after,
    }
