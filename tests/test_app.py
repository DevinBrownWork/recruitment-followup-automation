import re
from html import unescape
from io import BytesIO
from pathlib import Path

import pytest

from app import app


HEADERS = b"Candidate Name,Email,Job Title,Hiring Manager,Status,Status Date\n"
REPORT_DATE = "2026-11-30"
SAMPLE = (
    Path(__file__).resolve().parents[1]
    / "Forward Deployed AI Engineer - Practical Exercise Sample Export (1).xlsx"
)


@pytest.fixture
def client():
    return app.test_client()


def upload_csv(client, content, *, date_value=REPORT_DATE, filename="weekly.csv"):
    return client.post("/", data={
        "report_date": date_value,
        "export": (BytesIO(content), filename),
    })


def test_landing_page_has_labeled_upload_and_date_fields(client):
    response = client.get("/")
    page = response.get_data(as_text=True)

    assert response.status_code == 200
    assert 'enctype="multipart/form-data"' in page
    assert 'for="export"' in page
    assert 'accept=".csv,.xlsx"' in page
    assert 'for="report-date"' in page
    assert "Generate report" in page
    assert 'id="overview"' not in page


def test_sample_workbook_report_and_manager_specific_drafts(client):
    with SAMPLE.open("rb") as source:
        response = client.post("/", data={
            "report_date": REPORT_DATE,
            "export": (source, SAMPLE.name),
        })
    page = response.get_data(as_text=True)
    drafts = [unescape(value) for value in re.findall(r"<textarea[^>]*>(.*?)</textarea>", page, re.S)]

    assert response.status_code == 200
    assert response.headers["Cache-Control"] == "no-store"
    assert 'id="rows-reviewed">47<' in page
    assert 'id="total-follow-ups">23<' in page
    assert 'id="total-unknown-waits">5<' in page
    assert 'id="total-manager-reviews">0<' in page
    assert 'id="unassigned-count">6<' in page
    assert 'id="warning-count">17<' in page
    assert "Dana Wu (13 overdue, 2 unknown wait)" in page
    assert "Mike Torres (5 overdue, 2 unknown wait)" in page
    assert 'id="unassigned-heading"' in page and 'id="warnings-heading"' in page
    assert "Used row 48" in page and "Used row 24" in page
    dana, mike = drafts
    assert "Subject: Recruitment follow-ups for 2026-11-30" in dana
    assert "Hi Dana Wu," in dana and "Carla Patel" in dana and "Hana Lee" not in dana
    assert "Hi Mike Torres," in mike and "Hana Lee" in mike and "Carla Patel" not in mike
    assert "Hana Smith" not in dana and "Hana Smith" not in mike
    for draft, confirmed_count, expected_unknown in (
        (dana, 13, [
            ("Pia Lee <pia.lee@example.com> — Customer Service Rep", "Interview Requested",
             "Check whether the candidate booked and offer help scheduling if needed."),
            ("Quinn Santos <quinn.santos@example.com> — Office Assistant", "Send Assessment",
             "Check whether the assessment was sent and send it if needed."),
        ]),
        (mike, 5, [
            ("Lena Lee <lena.lee@example.com> — HVAC Technician", "Interview Requested",
             "Check whether the candidate booked and offer help scheduling if needed."),
            ("Carla Nguyen <carla.nguyen@example.com> — HVAC Technician", "Interview Scheduled",
             "Check the scheduled interview date and outcome."),
        ]),
    ):
        confirmed, unknown = draft.split("Unknown wait (2)\n\n")
        assert f"Confirmed overdue ({confirmed_count})" in confirmed
        assert confirmed.count("Next step:") == confirmed_count
        assert "Waiting time: Unknown" not in confirmed
        assert unknown.strip().split("\n\n") == [
            f"{identity}\n{status}\nWaiting time: Unknown\nReason: Missing status date\n"
            "Verify date: Check when the current status was last updated.\n"
            f"Next step: {action}"
            for identity, status, action in expected_unknown
        ] + ["Thanks"]
        assert "Needs review" not in draft
        assert "Eli Kim" not in draft

    assert "Lena Lee <lena.lee@example.com> — Plumber\nInterview Requested since 2026-11-15 (15 days)" in mike
    unassigned = page.split('id="unassigned"')[1].split("</section>")[0]
    assert "Eli Kim" in unassigned and "Missing status date" in unassigned


def test_csv_reports_warnings_even_without_an_overdue_application(client):
    response = upload_csv(client, HEADERS + b"Casey,casey@example.test,Plumber,,Offer Sent,2026-11-29\n")
    page = response.get_data(as_text=True)

    assert response.status_code == 200
    assert 'id="rows-reviewed">1<' in page
    assert 'id="total-follow-ups">0<' in page
    assert 'id="warning-count">1<' in page
    assert "Missing hiring manager" in page
    assert "No assigned follow-ups for this report date." in page
    assert "No unassigned follow-ups." in page


def test_manager_name_variations_share_one_list_and_draft(client):
    content = (
        HEADERS
        + b"Casey,casey@example.test,Plumber,  Mira  Vale  ,Offer Sent,2026-11-20\n"
        + b"Jordan,jordan@example.test,Plumber,mira vale,Offer Sent,2026-11-19\n"
        + b"Robin,robin@example.test,Plumber,MIRA\tVALE,Offer Sent,2026-11-18\n"
        + b"Quinn,quinn@example.test,Electrician,Theo Park,Offer Sent,2026-11-18\n"
    )
    response = upload_csv(client, content)
    page = response.get_data(as_text=True)

    assert response.status_code == 200
    assert re.findall(r'<option value="manager-\d+">(.*?)</option>', page) == [
        "Mira Vale (3 overdue)",
        "Theo Park (1 overdue)",
    ]
    mira, theo = [
        unescape(value) for value in re.findall(r"<textarea[^>]*>(.*?)</textarea>", page, re.S)
    ]
    assert "Hi Mira Vale," in mira
    assert all(candidate in mira for candidate in ["Casey", "Jordan", "Robin"])
    assert "Quinn" in theo and "Quinn" not in mira


@pytest.mark.parametrize(("export_name", "expected_drafts", "office_only", "counts"), [
    ("02-missing-fields", {
        "Mira Vale": ("Unknown wait (1)", "Ines Dell", "Reason: Invalid status date",
                      "Next step: Check whether the candidate booked"),
        "Theo Park": ("Confirmed overdue (1)", "Name missing <leni.shore@example.test>"),
    }, ("Hugo Birch", "Joss Pine", "Kai Stone", "Mina Reed"), (2, 1, 0, 9)),
    ("04-duplicates-conflicts-multiple-jobs", {
        "Mira Vale": ("Confirmed overdue (1)", "Needs review (1)", "Tavi March",
                      "Possible statuses: Assessment Completed, Offer Sent"),
        "Theo Park": ("Confirmed overdue (2)", "Sol Lane"),
    }, (), (3, 0, 1, 2)),
    ("05-future-dates", {
        "Mira Vale": ("Confirmed overdue (1)", "Unknown wait (1)", "Vega Moss",
                      "Reason: Status date is after the report date"),
        "Theo Park": ("Needs review (1)", "Wyn Snow",
                      "Possible statuses: Offer Sent, Assessment Completed"),
    }, (), (1, 1, 1, 3)),
])
@pytest.mark.parametrize("extension", ["csv", "xlsx"])
def test_manual_exports_route_date_and_conflict_cases(client, export_name, expected_drafts,
                                                       office_only, counts, extension):
    path = SAMPLE.parent / "manual-test-exports" / f"{export_name}.{extension}"
    response = upload_csv(client, path.read_bytes(), filename=path.name)
    page = response.get_data(as_text=True)
    drafts = [unescape(value) for value in re.findall(r"<textarea[^>]*>(.*?)</textarea>", page, re.S)]

    assert response.status_code == 200
    for count_id, count in zip(
        ("total-follow-ups", "total-unknown-waits", "total-manager-reviews", "warning-count"), counts
    ):
        assert f'id="{count_id}">{count}<' in page
    assert len(drafts) == len(expected_drafts)
    for draft, (manager, entries) in zip(drafts, expected_drafts.items()):
        assert f"Hi {manager}," in draft
        for entry in entries:
            assert entry in draft
        if "Needs review" in draft:
            review = draft.split("Needs review (1)")[1]
            assert "Reason: Conflicting application records" in review
            assert " since " not in review and "Waiting time:" not in review
            assert "Verify the current status and status date before following up." in review
    warnings = page.split('id="warnings"')[1]
    for candidate in office_only:
        assert candidate in warnings
        assert all(candidate not in draft for draft in drafts)


def test_unroutable_conflicts_are_visible_to_office_manager(client):
    content = (
        HEADERS
        + b"Casey,casey@example.test,Plumber,Sam,Offer Sent,2026-11-20\n"
        + b"Casey,casey@example.test,Plumber,Dana,Interview Requested,\n"
        + b"Quinn,quinn@example.test,Plumber,Sam,Offer Sent,2026-11-20\n"
        + b"Quinn,quinn@example.test,Plumber,Sam,Rejected,invalid\n"
    )
    page = upload_csv(client, content).get_data(as_text=True)

    assert "<textarea" not in page
    assert 'id="total-manager-reviews">0<' in page
    warnings = page.split('id="warnings"')[1]
    assert "Casey" in warnings and "Quinn" in warnings
    assert warnings.count("Office manager should verify the current status and hiring manager before routing.") == 2


def test_current_report_filename_updates_after_each_successful_upload(client):
    content = HEADERS + b"Casey,casey@example.test,Plumber,Sam,Offer Sent,2026-11-20\n"
    first = upload_csv(client, content, filename="first weekly export.csv")
    second = upload_csv(client, content, filename="replacement & report.csv")

    assert first.status_code == second.status_code == 200
    assert 'id="current-report-file">first weekly export.csv<' in first.get_data(as_text=True)
    updated_page = second.get_data(as_text=True)
    assert 'id="current-report-file">replacement &amp; report.csv<' in updated_page
    assert "first weekly export.csv" not in updated_page


@pytest.mark.parametrize("content", [b"", HEADERS])
def test_empty_exports_show_no_application_rows(client, content):
    response = upload_csv(client, content)
    page = response.get_data(as_text=True)

    assert response.status_code == 200
    assert "No application rows found" in page
    assert 'id="overview"' not in page


def test_missing_fields_are_reported_on_the_form(client):
    response = client.post("/", data={"report_date": ""})
    page = response.get_data(as_text=True)

    assert response.status_code == 400
    assert "Select a valid report date." in page
    assert "Choose a CSV or Excel (.xlsx) export." in page
    assert 'id="date-error"' in page and 'id="export-error"' in page


@pytest.mark.parametrize("date_value", ["2026-02-30", "20261130"])
def test_invalid_report_dates_are_reported(client, date_value):
    response = upload_csv(client, HEADERS, date_value=date_value)

    assert response.status_code == 400
    assert "Select a valid report date." in response.get_data(as_text=True)


@pytest.mark.parametrize(("content", "filename", "expected"), [
    (b"Candidate Name,Email\n", "bad.csv", "Missing required column"),
    (HEADERS + b'\"unterminated', "bad.csv", "CSV is malformed at row 2"),
    (b"not a workbook", "bad.xlsx", "workbook could not be read"),
    (b"unknown format", "bad.xls", "Choose a CSV or .xlsx file."),
])
def test_upload_errors_preserve_the_report_date(client, content, filename, expected):
    response = upload_csv(client, content, filename=filename)
    page = response.get_data(as_text=True)

    assert response.status_code == 400
    assert expected in page
    assert 'value="2026-11-30"' in page
    assert response.headers["Cache-Control"] == "no-store"


def test_uploads_larger_than_the_default_spool_threshold_stay_in_memory(client, monkeypatch):
    def check_stream(stream, filename):
        assert isinstance(stream, BytesIO)
        assert filename == "weekly.csv"
        assert len(stream.getbuffer()) > 512_000
        return []

    monkeypatch.setattr("app.read_applications", check_stream)
    response = upload_csv(client, HEADERS + b"\n" * 530_000)

    assert response.status_code == 200


def test_oversized_upload_shows_a_clear_error_before_processing(client, monkeypatch):
    def unexpected_read(*args):
        pytest.fail("The oversized upload reached the application reader.")

    monkeypatch.setattr("app.read_applications", unexpected_read)
    response = upload_csv(client, HEADERS + b"\n" * app.config["MAX_CONTENT_LENGTH"])
    page = response.get_data(as_text=True)

    assert response.status_code == 413
    assert response.headers["Cache-Control"] == "no-store"
    assert 'id="export-error"' in page
    assert "The upload is too large. Choose a CSV or Excel export under 16 MiB." in page
    assert 'id="overview"' not in page


def test_escaped_candidate_values_remain_plain_text_in_drafts(client):
    content = HEADERS + b"</textarea><script>alert(1)</script>,casey@example.test,Plumber,Sam,Offer Sent,2026-11-20\n"
    page = upload_csv(client, content).get_data(as_text=True)

    assert "</textarea><script>alert(1)</script>" not in page
    assert "&lt;/textarea&gt;&lt;script&gt;alert(1)&lt;/script&gt;" in page
