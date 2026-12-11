from datetime import date, datetime
from io import BytesIO

import pytest
from openpyxl import Workbook

from recruitment.inputs import InputError, read_applications


HEADERS = ("Candidate Name", "Email", "Job Title", "Hiring Manager", "Status", "Status Date")
HEADER_LINE = ",".join(HEADERS)


def xlsx_stream(*rows):
    workbook = Workbook()
    for row in rows:
        workbook.active.append(row)
    source = BytesIO()
    workbook.save(source)
    source.seek(0)
    return source


def test_csv_preserves_values_and_physical_lines_with_reordered_headers():
    content = (
        '\r\nNote,Status Date,Status, hiring manager ,Job Title,EMAIL,Candidate Name\r\n'
        '"First line\r\nSecond line",28 NOV 2026,Assessment Completed, Dana Wu ,'
        'Technician,CANDIDATE@example.com,Caf\u00e9 Example\r\n'
        '\r\n'
        'Ragged, ,Interview Requested, ,Plumber,plumber@example.com\r\n'
    )
    source = BytesIO(content.encode("utf-8-sig"))

    first, second = read_applications(source, "Weekly Export.CSV")

    assert not source.closed
    assert first.row_number == 3
    assert first.status_date == date(2026, 11, 28)
    assert first.candidate_name == "Caf\u00e9 Example"
    assert first.email == "CANDIDATE@example.com"
    assert first.hiring_manager == "Dana Wu"
    assert first.raw_values[" hiring manager "] == " Dana Wu "
    assert first.raw_values["Status Date"] == "28 NOV 2026"
    assert first.raw_values["Note"] == "First line\r\nSecond line"
    assert second.row_number == 6
    assert second.status_date is None
    assert second.hiring_manager is None
    assert second.candidate_name is None
    assert second.raw_values["Status Date"] == " "
    assert second.raw_values["Candidate Name"] is None


def test_xlsx_preserves_native_dates_error_values_and_source_rows():
    recorded_at = datetime(2026, 11, 28, 15, 30)
    source = xlsx_stream(
        (),
        (*HEADERS, "Assessment Score", "Location"),
        ("Candidate", "first@example.com", "Electrician", "Dana", "New candidate", recorded_at, 0, "North"),
        (),
        ("Second", "second@example.com", "Plumber", None, "Offer Sent", "#VALUE!"),
        ("Third", "third@example.com", "Technician", "Dana", "Offer Sent", 46354),
    )

    first, second, third = read_applications(source, "export.XLSX")

    assert not source.closed
    assert [first.row_number, second.row_number, third.row_number] == [3, 5, 6]
    assert first.status_date == date(2026, 11, 28)
    assert first.raw_values["Status Date"] == recorded_at
    assert first.raw_values["Assessment Score"] == 0
    assert first.raw_values["Location"] == "North"
    assert second.raw_values["Status Date"] == "#VALUE!"
    assert second.status_date is None
    assert third.raw_values["Status Date"] == 46354
    assert third.status_date is None


@pytest.mark.parametrize(
    ("raw_value", "expected"),
    [
        (" 2026-11-30 ", date(2026, 11, 30)),
        ("7 Dec 2026", date(2026, 12, 7)),
        ("04/05/2026", date(2026, 4, 5)),
        ("", None),
        ("2026-02-29", None),
        ("31/12/2026", None),
        ("31 Foo 2026", None),
        ("2026-11-30T12:00:00", None),
    ],
)
def test_csv_text_dates_use_only_agreed_formats(raw_value, expected):
    content = f"{HEADER_LINE}\nCandidate,c@example.com,Plumber,Dana,New candidate,{raw_value}"

    [application] = read_applications(BytesIO(content.encode()), "export.csv")

    assert application.status_date == expected
    assert application.raw_values["Status Date"] == raw_value


@pytest.mark.parametrize("content", [b"", b"\xef\xbb\xbf\r\n , , \r\n", HEADER_LINE.encode()])
def test_empty_or_header_only_csv(content):
    assert read_applications(BytesIO(content), "export.csv") == []


@pytest.mark.parametrize("rows", [(), ((),), (HEADERS,)])
def test_empty_or_header_only_xlsx(rows):
    assert read_applications(xlsx_stream(*rows), "export.xlsx") == []


def test_duplicate_extra_headers_keep_their_raw_values():
    content = f"{HEADER_LINE},Extra,Extra\nCandidate,c@example.com,Plumber,Dana,Offer Sent,,East,West"

    [application] = read_applications(BytesIO(content.encode()), "export.csv")

    assert application.raw_values["Extra"] == ("East", "West")


@pytest.mark.parametrize(
    ("content", "match"),
    [
        (b"Name,Email\nCandidate,c@example.com", "Missing required column.*Candidate Name"),
        (f"{HEADER_LINE}, email ".encode(), 'Column "email" appears more than once'),
        (HEADER_LINE.encode() + b'\n"missing close quote', "CSV is malformed"),
        (HEADER_LINE.encode() + b"\ncandidat\xe9", "could not be read as UTF-8"),
        (f"{HEADER_LINE}\nCandidate,c@example.com,Plumber,Dana,Offer Sent,,extra".encode(),
         "Row 2, column 7 has a value but no header"),
    ],
)
def test_invalid_csv_has_a_clear_error(content, match):
    source = BytesIO(content)

    with pytest.raises(InputError, match=match):
        read_applications(source, "export.csv")

    assert not source.closed


def test_invalid_xlsx_has_a_clear_error():
    with pytest.raises(InputError, match=r"\.xlsx workbook could not be read"):
        read_applications(BytesIO(b"not an xlsx workbook"), "export.xlsx")


@pytest.mark.parametrize("filename", ["export.csv", "export.xlsx"])
def test_populated_cell_under_blank_header_is_reported(filename):
    headers = (*HEADERS, "", "Note")
    row = ("Candidate", "c@example.com", "Plumber", "Dana", "Offer Sent", "", "orphan", "note")
    if filename.endswith(".csv"):
        source = BytesIO((",".join(headers) + "\n" + ",".join(row)).encode())
    else:
        source = xlsx_stream(headers, row)

    with pytest.raises(InputError, match=r"Row 2, column 7 has a value but no header"):
        read_applications(source, filename)


def test_malformed_multiline_csv_reports_where_the_record_started():
    content = f'{HEADER_LINE}\nCandidate,c@example.com,Plumber,Dana,Offer Sent,\n"broken\nquote'
    with pytest.raises(InputError, match=r"CSV is malformed at row 3"):
        read_applications(BytesIO(content.encode()), "export.csv")


def test_zero_byte_xlsx_is_reported_as_unreadable():
    with pytest.raises(InputError, match=r"\.xlsx workbook could not be read"):
        read_applications(BytesIO(), "export.xlsx")


def test_missing_xlsx_headers_report_actual_header_row():
    with pytest.raises(InputError, match="Missing required column.*row 2.*Status Date"):
        read_applications(xlsx_stream((), HEADERS[:-1]), "export.xlsx")


def test_unsupported_extension_has_a_clear_error():
    with pytest.raises(InputError, match=r"Choose a CSV or \.xlsx file"):
        read_applications(BytesIO(), "export.xls")
