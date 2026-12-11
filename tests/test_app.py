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
    assert 'id="unassigned-count">5<' in page
    assert 'id="warning-count">17<' in page
    assert "Dana Wu (13)" in page and "Mike Torres (5)" in page
    assert 'id="unassigned-heading"' in page and 'id="warnings-heading"' in page
    assert "Used row 48" in page and "Used row 24" in page
    dana, mike = drafts
    assert "Subject: Recruitment follow-ups for 2026-11-30" in dana
    assert "Hi Dana Wu," in dana and "Carla Patel" in dana and "Hana Lee" not in dana
    assert "Hi Mike Torres," in mike and "Hana Lee" in mike and "Carla Patel" not in mike
    assert "Hana Smith" not in dana and "Hana Smith" not in mike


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
        "Mira Vale (3)",
        "Theo Park (1)",
    ]
    mira, theo = [
        unescape(value) for value in re.findall(r"<textarea[^>]*>(.*?)</textarea>", page, re.S)
    ]
    assert "Hi Mira Vale," in mira
    assert all(candidate in mira for candidate in ["Casey", "Jordan", "Robin"])
    assert "Quinn" in theo and "Quinn" not in mira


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
