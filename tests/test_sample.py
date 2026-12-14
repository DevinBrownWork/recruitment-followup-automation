import csv
from collections import Counter
from datetime import date, datetime
from io import BytesIO, StringIO
from pathlib import Path

from openpyxl import load_workbook

from recruitment.inputs import read_applications
from recruitment.rules import build_report


SAMPLE = (
    Path(__file__).resolve().parents[1]
    / "Forward Deployed AI Engineer - Practical Exercise Sample Export (1).xlsx"
)
REPORT_DATE = date(2026, 11, 30)


def test_sample_report_matches_worked_examples():
    with SAMPLE.open("rb") as source:
        rows = read_applications(source, SAMPLE.name)
    report = build_report(rows, REPORT_DATE)

    assert len(rows) == 47
    assert report.source_row_count == 47
    assert len({(row.email.casefold(), row.job_title.casefold()) for row in rows}) == 44
    assert report.exact_duplicates_removed == 1
    assert report.follow_up_counts_by_manager == {"Dana Wu": 13, "Mike Torres": 5}
    assert len(report.unassigned_follow_ups) == 5
    assert report.total_follow_ups == 23
    assert {
        manager: [item.application.row_number for item in items]
        for manager, items in report.unknown_waits_by_manager.items()
    } == {"Dana Wu": [20, 46], "Mike Torres": [3, 4]}
    assert [item.application.row_number for item in report.unassigned_unknown_waits] == [45]
    assert report.total_unknown_waits == 5
    assert report.total_manager_reviews == 0

    dana = report.follow_ups_by_manager["Dana Wu"]
    mike = report.follow_ups_by_manager["Mike Torres"]
    assert next(item.days_in_status for item in dana if item.application.row_number == 14) == 2
    assert next(item.days_in_status for item in dana if item.application.row_number == 2) == 20
    assert [item.days_in_status for item in mike if item.application.row_number in (5, 47)] == [18]
    assert next(item.days_in_status for item in mike if item.application.row_number == 7) == 18
    assert all(item.application.row_number not in (6, 24, 25, 48) for item in mike)
    assert {item.application.row_number for item in report.unassigned_follow_ups} == {
        10, 18, 21, 22, 32,
    }

    resolved_conflicts = {
        tuple(sorted(row.row_number for row in warning.source_rows)): warning.selected_row_number
        for warning in report.warnings
        if warning.selected_row_number is not None
    }
    assert resolved_conflicts == {(6, 48): 48, (24, 25): 24}
    assert Counter(warning.issue for warning in report.warnings) == {
        "Missing hiring manager": 10,
        "Missing status date": 5,
        "Conflicting application records": 2,
    }
    assert {
        warning.issue
        for warning in report.warnings
        if [row.row_number for row in warning.source_rows] == [45]
    } == {"Missing hiring manager", "Missing status date"}


def test_sample_csv_and_xlsx_make_the_same_report_decisions():
    with SAMPLE.open("rb") as source:
        workbook_rows = read_applications(source, SAMPLE.name)
    workbook = load_workbook(SAMPLE, read_only=True, data_only=True)
    csv_text = StringIO()
    try:
        writer = csv.writer(csv_text)
        for values in workbook.worksheets[0].values:
            writer.writerow(
                value.date().isoformat() if isinstance(value, datetime) else value
                for value in values
            )
    finally:
        workbook.close()
    csv_rows = read_applications(BytesIO(csv_text.getvalue().encode("utf-8")), "sample.csv")

    # Raw cells intentionally retain their input types, so compare the decisions.
    def decisions(report):
        return (
            {
                manager: [(item.application.row_number, item.days_in_status) for item in items]
                for manager, items in report.follow_ups_by_manager.items()
            },
            [(item.application.row_number, item.days_in_status) for item in report.unassigned_follow_ups],
            {
                manager: [(item.application.row_number, item.reason) for item in items]
                for manager, items in report.unknown_waits_by_manager.items()
            },
            [(item.application.row_number, item.reason) for item in report.unassigned_unknown_waits],
            report.reviews_by_manager,
            [
                (warning.issue, [row.row_number for row in warning.source_rows], warning.selected_row_number)
                for warning in report.warnings
            ],
            report.exact_duplicates_removed,
        )

    assert decisions(build_report(csv_rows, REPORT_DATE)) == decisions(
        build_report(workbook_rows, REPORT_DATE)
    )


def test_large_csv_produces_complete_manager_lists():
    header = "Candidate Name,Email,Job Title,Hiring Manager,Status,Status Date\n"
    entries = "".join(
        f"Candidate {index},candidate{index}@example.com,Electrician,Manager {index % 2},"
        "Assessment Completed,2026-11-28\n"
        for index in range(10_001)
    )
    rows = read_applications(BytesIO((header + entries).encode("utf-8")), "large.csv")
    report = build_report(rows, REPORT_DATE)

    assert {manager: len(items) for manager, items in report.follow_ups_by_manager.items()} == {
        "Manager 0": 5_001,
        "Manager 1": 5_000,
    }
    assert report.follow_ups_by_manager["Manager 0"][-1].application.row_number == 10_002
    assert report.unassigned_follow_ups == report.warnings == ()
    assert report.exact_duplicates_removed == 0
