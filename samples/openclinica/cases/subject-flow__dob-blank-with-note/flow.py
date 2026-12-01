"""E2E flow: openclinica/subject-flow__dob-blank-with-note

The date of birth is left blank and refused. The user flags the field
with a discrepancy note, through the flag beside it, which opens the
note's window; the note is kept in the session until the form is saved.
Submitted again with the date still blank, the subject is enrolled with
no birth date, and the note is saved with it.

Single actor: the seeded admin (credentials from the harness-injected
environment only). Dates are filled explicitly; each case gets its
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


def run(page, base_url):
    _login(page, base_url)

    # --- act: submit with no date of birth ---------------------------------
    fields = _subject("SUBJ-BENCH-001", "PERSON-BENCH-001")
    del fields["dob"]
    dom_before = _add(page, base_url, fields, DONE)
    alerts_refused = _alerts(page)
    dom_refused = _normalize(page.content())
    assert alerts_refused, "a blank date of birth must be refused first"

    # --- act: flag the field with a discrepancy note -----------------------
    with page.expect_popup(timeout=CASE_TIMEOUT_MS) as opened:
        page.click("img[name=flag_dob]")
    note = opened.value
    note.wait_for_load_state("domcontentloaded")
    note.fill("input[name=description]", "Birth date unknown")
    note.fill("textarea[name=detailedDes]", "The subject does not know it.")
    with note.expect_navigation(
        wait_until="domcontentloaded", timeout=CASE_TIMEOUT_MS
    ):
        note.click("input[name=Submit]")
    dom_note = _normalize(note.content())
    note.close()
    assert "icon_Note" in page.locator("img[name=flag_dob]").get_attribute(
        "src"
    ), "the flag must show the note"

    # --- act: submit again, the date still blank ---------------------------
    _submit(page, DONE)
    alerts_after = _alerts(page)
    dom_after = _normalize(page.content())
    assert page.locator("text=" + fields["label"]).count() > 0, (
        "the page after the add must name the subject, got %s" % page.url
    )
    dom_list = _listed(page, base_url)

    return {
        "dom_before": dom_before,
        "dom_refused": dom_refused,
        "alerts_refused": alerts_refused,
        "dom_note": dom_note,
        "dom_after": dom_after,
        "dom_list": dom_list,
        "alerts_after": alerts_after,
    }
