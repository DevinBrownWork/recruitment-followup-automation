from dataclasses import replace
from datetime import date

from recruitment.models import ApplicationRow, DataWarning, FollowUp, ReportResult


def test_report_preserves_source_values_for_follow_ups_and_warnings():
    application = ApplicationRow(
        row_number=6,
        raw_values={"Status Date": "11/28/2026", "Assessment Score": None},
        candidate_name="Sample Candidate",
        email="candidate@example.com",
        job_title="Office Assistant",
        hiring_manager="Sample Manager",
        status="Assessment Completed",
        status_date=date(2026, 11, 28),
    )
    invalid_date_row = replace(
        application,
        row_number=3,
        candidate_name="Second Candidate",
        email="second@example.com",
        status_date=None,
        raw_values={"Status Date": "unknown", "Assessment Score": None},
    )
    follow_up = FollowUp(
        application=application,
        days_in_status=2,
        reason="Assessment follow-up",
        suggested_action="Check whether the candidate was contacted.",
    )
    warning = DataWarning(
        issue="Invalid status date",
        suggested_action="Verify the original date.",
        source_rows=(invalid_date_row,),
    )
    report = ReportResult(
        report_date=date(2026, 11, 30),
        follow_ups_by_manager={"Sample Manager": (follow_up,)},
        warnings=(warning,),
    )

    reported_row = report.follow_ups_by_manager["Sample Manager"][0].application
    warning_row = report.warnings[0].source_rows[0]

    assert reported_row.row_number == 6
    assert reported_row.raw_values["Status Date"] == "11/28/2026"
    assert reported_row.status_date == date(2026, 11, 28)
    assert warning_row.row_number == 3
    assert warning_row.raw_values["Status Date"] == "unknown"
    assert warning_row.status_date is None
    assert report.unassigned_follow_ups == ()
