from dataclasses import replace
from datetime import date, timedelta

import pytest

from recruitment.models import ApplicationRow, ReportResult
from recruitment.rules import build_report

REPORT_DATE = date(2026, 11, 30)


def _row(
    number=2,
    *,
    email="alex@example.com",
    job="Plumber",
    manager="Sam",
    status="Assessment Completed",
    days=8,
):
    status_date = REPORT_DATE - timedelta(days=days) if days is not None else None
    return ApplicationRow(
        row_number=number,
        candidate_name="Alex Example",
        email=email,
        job_title=job,
        hiring_manager=manager,
        status=status,
        status_date=status_date,
        raw_values={
            "Candidate Name": "Alex Example",
            "Email": email,
            "Job Title": job,
            "Hiring Manager": manager,
            "Status": status,
            "Status Date": status_date,
            "Assessment Score": None,
        },
    )


@pytest.mark.parametrize(
    ("status", "days", "overdue"),
    [
        ("Assessment Completed", 0, False),
        ("Assessment Completed", 1, False),
        ("Assessment Completed", 2, True),
        ("Interview Requested", 1, False),
        ("Interview Requested", 2, True),
        ("Interview Scheduled", 7, False),
        ("Interview Scheduled", 8, True),
        ("New candidate", 7, False),
        ("New candidate", 8, True),
        ("Send Assessment", 7, False),
        ("Send Assessment", 8, True),
        ("Offer Sent", 7, False),
        ("Offer Sent", 8, True),
        ("Rejected", 40, False),
    ],
)
def test_follow_up_thresholds(status, days, overdue):
    row = _row(status=status, days=days)

    report = build_report([row], REPORT_DATE)

    follow_ups = report.follow_ups_by_manager.get("Sam", ())
    if overdue:
        (follow_up,) = follow_ups
        assert follow_up.days_in_status == days
        assert follow_up.application == row
        assert follow_up.reason
        assert follow_up.suggested_action
    else:
        assert not follow_ups
    assert not report.warnings


def test_groups_follow_ups_by_manager_in_oldest_first_order():
    newer = _row(email="one@example.com", days=3)
    unassigned = _row(3, email="two@example.com", manager=None, days=11)
    oldest = _row(4, email="three@example.com", days=12)
    other_manager = _row(5, email="four@example.com", manager="Dana")

    report = build_report([newer, unassigned, oldest, other_manager], REPORT_DATE)

    assert report.report_date == REPORT_DATE
    sam_follow_ups = report.follow_ups_by_manager["Sam"]
    assert [follow_up.application for follow_up in sam_follow_ups] == [oldest, newer]
    assert report.follow_ups_by_manager["Dana"][0].application == other_manager
    assert report.unassigned_follow_ups[0].application == unassigned
    (warning,) = report.warnings
    assert warning.issue == "Missing hiring manager"
    assert warning.source_rows == (unassigned,)


def test_removes_exact_duplicates_and_preserves_both_rows_for_warnings():
    first = _row(manager=None)
    duplicate = replace(
        first, row_number=3, raw_values={**first.raw_values, "Unused column": "extra"}
    )

    report = build_report([first, duplicate], REPORT_DATE)

    assert report.exact_duplicates_removed == 1
    (follow_up,) = report.unassigned_follow_ups
    assert follow_up.application == first
    (warning,) = report.warnings
    assert warning.issue == "Missing hiring manager"
    assert warning.source_rows == (first, duplicate)


def test_selects_unique_latest_row_while_preserving_warnings_on_older_rows():
    older = _row(email="  ALEX@example.com ", job=" PLUMBER ", manager=None, days=15)
    latest = _row(3, manager="Dana", days=3)
    same_person_other_job = _row(4, job="HVAC Technician", days=10)

    report = build_report([older, latest, same_person_other_job], REPORT_DATE)

    assert report.follow_ups_by_manager["Dana"][0].application == latest
    assert report.follow_ups_by_manager["Sam"][0].application == same_person_other_job
    assert not report.unassigned_follow_ups
    manager_warning, conflict = report.warnings
    assert manager_warning.issue == "Missing hiring manager"
    assert manager_warning.source_rows == (older,)
    assert conflict.issue == "Conflicting application records"
    assert conflict.source_rows == (older, latest)
    assert conflict.selected_row_number == latest.row_number


def test_recent_rejection_overrides_an_old_overdue_status():
    older = _row(days=15)
    rejected = _row(3, status="Rejected", days=1)

    report = build_report([older, rejected], REPORT_DATE)

    assert not report.follow_ups_by_manager
    (warning,) = report.warnings
    assert warning.selected_row_number == rejected.row_number


@pytest.mark.parametrize(
    ("days", "raw_date", "issue"),
    [
        (8, REPORT_DATE - timedelta(days=8), None),
        (None, "  ", "Missing status date"),
        (None, "31/31/2026", "Invalid status date"),
        (-1, REPORT_DATE + timedelta(days=1), "Future status date"),
    ],
)
def test_ambiguous_conflicts_with_agreed_manager_and_eligible_statuses_need_review(days, raw_date, issue):
    first = _row(days=8)
    second = _row(3, status="Offer Sent", days=days, manager="  sAM ")
    second = replace(
        second,
        raw_values={**second.raw_values, "Status Date": raw_date},
    )

    report = build_report([first, second], REPORT_DATE)

    assert not report.follow_ups_by_manager
    assert not report.unassigned_follow_ups
    assert report.total_unknown_waits == 0
    assert report.total_manager_reviews == 1
    (review,) = report.reviews_by_manager["Sam"]
    assert review.candidate_name == "Alex Example"
    assert review.possible_statuses == ("Assessment Completed", "Offer Sent")
    assert {warning.issue for warning in report.warnings} == {
        label for label in (issue, "Conflicting application records") if label
    }
    conflict = report.warnings[-1]
    assert conflict.selected_row_number is None
    assert conflict.source_rows == (first, second)
    assert "Ask Sam" in conflict.suggested_action


@pytest.mark.parametrize(("manager", "status"), [
    ("Dana", "Offer Sent"),
    (None, "Offer Sent"),
    ("Sam", "Rejected"),
    ("Sam", None),
    ("Sam", "On hold"),
])
def test_conflicts_with_uncertain_routing_or_eligibility_are_office_only(manager, status):
    first = _row()
    second = _row(3, status=status, manager=manager, days=None)

    report = build_report([first, second], REPORT_DATE)

    assert not report.managers
    assert report.total_follow_ups == report.total_unknown_waits == report.total_manager_reviews == 0
    conflict = report.warnings[-1]
    assert conflict.issue == "Conflicting application records"
    assert conflict.source_rows == (first, second)
    assert "Office manager" in conflict.suggested_action


def test_review_only_considers_rows_that_could_be_current():
    older = _row(manager="Dana", status="Rejected", days=20)
    latest = _row(3, days=2)
    undated = _row(4, days=None, status="Interview Requested")

    report = build_report([older, latest, undated], REPORT_DATE)

    (review,) = report.reviews_by_manager["Sam"]
    assert review.possible_statuses == ("Assessment Completed", "Interview Requested")
    assert report.warnings[-1].source_rows == (older, latest, undated)


@pytest.mark.parametrize(("days", "raw_date", "issue", "reason"), [
    (None, None, "Missing status date", "Missing status date"),
    (None, "  ", "Missing status date", "Missing status date"),
    (None, "31/31/2026", "Invalid status date", "Invalid status date"),
    (-1, REPORT_DATE + timedelta(days=1), "Future status date", "Status date is after the report date"),
])
@pytest.mark.parametrize("manager", ["Sam", None])
def test_unusable_date_keeps_original_action_and_warning(days, raw_date, issue, reason, manager):
    row = _row(status="Offer Sent", days=days, manager=manager)
    row = replace(row, raw_values={**row.raw_values, "Status Date": raw_date})

    report = build_report([row], REPORT_DATE)

    assert report.total_follow_ups == report.total_manager_reviews == 0
    assert report.total_unknown_waits == 1
    entries = report.unknown_waits_by_manager["Sam"] if manager else report.unassigned_unknown_waits
    (item,) = entries
    assert item.application == row
    assert item.days_in_status is None
    assert item.reason == reason
    assert item.suggested_action == "Check the offer response and follow up if needed."
    assert {warning.issue for warning in report.warnings} == (
        {issue} if manager else {issue, "Missing hiring manager"}
    )
    date_warning = next(warning for warning in report.warnings if warning.issue == issue)
    assert item.verification_action == date_warning.suggested_action


def test_undated_duplicates_and_different_jobs_keep_distinct_application_counts():
    first = _row(days=None)
    duplicate = replace(first, row_number=3)
    other_job = _row(4, job="Electrician", days=None)

    report = build_report([first, duplicate, other_job], REPORT_DATE)

    assert report.exact_duplicates_removed == 1
    assert report.total_unknown_waits == 2
    assert report.total_manager_reviews == 0
    assert [item.application for item in report.unknown_waits_by_manager["Sam"]] == [first, other_job]
    assert report.warnings[0].source_rows == (first, duplicate)


def test_missing_identity_or_status_prevents_unknown_wait_routing():
    rows = [
        _row(email=None, days=None),
        _row(3, email="no-job@example.com", job=None, days=None),
        _row(4, email="missing-status@example.com", status=None, days=None),
        _row(5, email="unrecognized-status@example.com", status="On hold", days=None),
        _row(6, email="rejected@example.com", status="Rejected", days=None),
    ]
    report = build_report(rows, REPORT_DATE)

    assert report.total_unknown_waits == 0
    assert not report.managers
    assert [warning.source_rows[0] for warning in report.warnings if warning.issue == "Missing status date"] == rows
    assert {warning.issue for warning in report.warnings} == {
        "Missing email", "Missing job title", "Missing status date", "Missing status", "Unrecognized status",
    }


def test_validates_non_overdue_and_rejected_rows_and_rows_without_an_identity():
    recent = _row(manager=None, days=1)
    rejected = _row(3, email="two@example.com", status="Rejected", days=None)
    missing_email = _row(4, email=None, status="Send Assessment", days=12)
    missing_job = _row(5, email="five@example.com", job=None, days=12)
    unknown_status = _row(6, email="six@example.com", status="On hold", days=20)
    missing_status = _row(7, email="seven@example.com", status=None, days=20)

    report = build_report(
        [recent, rejected, missing_email, missing_job, unknown_status, missing_status],
        REPORT_DATE,
    )

    assert not report.follow_ups_by_manager
    assert not report.unassigned_follow_ups
    issues = [
        (warning.issue, warning.source_rows[0].row_number) for warning in report.warnings
    ]
    assert issues == [
        ("Missing hiring manager", 2),
        ("Missing status date", 3),
        ("Missing email", 4),
        ("Missing job title", 5),
        ("Unrecognized status", 6),
        ("Missing status", 7),
    ]


def test_empty_input_produces_an_empty_report():
    assert build_report(iter(()), REPORT_DATE) == ReportResult(report_date=REPORT_DATE)


def test_report_summary_distinguishes_empty_export_from_no_follow_ups():
    empty = build_report([], REPORT_DATE)
    recent = build_report([_row(days=0)], REPORT_DATE)
    overdue = build_report([
        _row(days=2),
        _row(3, email="unassigned@example.com", manager=None, days=8),
    ], REPORT_DATE)

    assert empty.source_row_count == 0
    assert recent.source_row_count == 1
    assert recent.total_follow_ups == 0
    assert recent.follow_up_counts_by_manager == {}
    assert overdue.source_row_count == 2
    assert overdue.total_follow_ups == 2
    assert overdue.follow_up_counts_by_manager == {"Sam": 1}


def test_same_age_and_duplicate_representatives_use_source_row_order():
    first = _row(2, days=2)
    duplicate = replace(first, row_number=5)
    second = _row(3, email="second@example.com", days=2)
    report = build_report([duplicate, second, first], REPORT_DATE)

    assert report.source_row_count == 3
    assert report.exact_duplicates_removed == 1
    assert [item.application.row_number for item in report.follow_ups_by_manager["Sam"]] == [2, 3]


def test_omitted_optional_cell_and_explicit_empty_cell_are_duplicates():
    first = _row()
    second = replace(first, row_number=3, raw_values={**first.raw_values, "Assessment Score": ""})

    report = build_report([first, second], REPORT_DATE)

    assert report.exact_duplicates_removed == 1
    assert report.follow_ups_by_manager["Sam"][0].application == first
    assert report.warnings == ()


def test_future_conflict_preserves_warnings_from_every_source_row_on_rerun():
    older = _row(2, manager=None, days=9)
    future = _row(4, days=-1)
    duplicate = replace(older, row_number=3)

    report = build_report([future, duplicate, older], REPORT_DATE)
    assert report.total_follow_ups == 0
    assert report.total_unknown_waits == report.total_manager_reviews == 0
    assert report.exact_duplicates_removed == 1
    assert {
        warning.issue: tuple(row.row_number for row in warning.source_rows)
        for warning in report.warnings
    } == {
        "Missing hiring manager": (2, 3),
        "Future status date": (4,),
        "Conflicting application records": (2, 3, 4),
    }
    assert report.warnings[-1].selected_row_number is None

    later_report = build_report([future, duplicate, older], REPORT_DATE + timedelta(days=3))
    assert later_report.follow_ups_by_manager["Sam"][0].application == future
    assert later_report.total_unknown_waits == later_report.total_manager_reviews == 0
    assert later_report.warnings[-1].selected_row_number == 4
    assert {warning.issue for warning in later_report.warnings} == {
        "Missing hiring manager", "Conflicting application records",
    }
