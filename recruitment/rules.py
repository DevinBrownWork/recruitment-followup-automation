"""Evaluate recruitment applications against the weekly follow-up rules."""

from collections import defaultdict
from collections.abc import Iterable
from datetime import date
from operator import attrgetter

from recruitment.models import ApplicationRow, DataWarning, FollowUp, ReportResult

_EXPORT_FIELDS = {
    "candidate name": "candidate_name",
    "email": "email",
    "job title": "job_title",
    "hiring manager": "hiring_manager",
    "status": "status",
    "status date": "status_date",
    "assessment score": None,
}

_FOLLOW_UP_RULES = {
    "assessment completed": (
        2,
        "Assessment follow-up due",
        "Check whether the candidate was contacted and follow up if needed.",
    ),
    "interview requested": (
        2,
        "Interview booking follow-up due",
        "Check whether the candidate booked and offer help scheduling if needed.",
    ),
    "interview scheduled": (
        8,
        "Interview Scheduled status is more than 7 days old",
        "Check the scheduled interview date and outcome.",
    ),
    "new candidate": (
        8,
        "Application has been new for more than 7 days",
        "Review the application and decide the next step.",
    ),
    "send assessment": (
        8,
        "Send Assessment status is more than 7 days old",
        "Check whether the assessment was sent and send it if needed.",
    ),
    "offer sent": (
        8,
        "Application has been at Offer Sent for more than 7 days",
        "Check the offer response and follow up if needed.",
    ),
}


def build_report(rows: Iterable[ApplicationRow], report_date: date) -> ReportResult:
    """Group overdue applications and retain data warnings for all source rows."""
    duplicate_groups: dict[tuple[object, ...], list[ApplicationRow]] = defaultdict(list)
    for row in rows:
        duplicate_groups[_duplicate_key(row)].append(row)

    applications: dict[
        tuple[str, str], list[tuple[ApplicationRow, ...]]
    ] = defaultdict(list)
    warnings: list[DataWarning] = []
    exact_duplicates_removed = 0
    for duplicates in duplicate_groups.values():
        source_rows = tuple(sorted(duplicates, key=attrgetter("row_number")))
        row = source_rows[0]
        exact_duplicates_removed += len(source_rows) - 1
        warnings.extend(_row_warnings(source_rows, report_date))

        email = _normalized_text(row.email)
        job_title = _normalized_text(row.job_title)
        if email and job_title:
            applications[email, job_title].append(source_rows)

    by_manager: dict[str, list[FollowUp]] = defaultdict(list)
    manager_names: dict[str, str] = {}
    unassigned: list[FollowUp] = []
    for groups in applications.values():
        candidates = [group[0] for group in groups]
        selected = _current_row(candidates, report_date)
        if len(candidates) > 1:
            warnings.append(_conflict_warning(groups, selected))
        if selected is None or selected.status_date is None:
            continue

        rule = _FOLLOW_UP_RULES.get(_normalized_text(selected.status))
        if rule is None:
            continue
        threshold, reason, suggested_action = rule
        days = (report_date - selected.status_date).days
        if days < threshold:
            continue

        follow_up = FollowUp(
            application=selected,
            days_in_status=days,
            reason=reason,
            suggested_action=suggested_action,
        )
        manager = " ".join((selected.hiring_manager or "").split())
        if manager:
            display_name = manager_names.setdefault(manager.casefold(), manager)
            by_manager[display_name].append(follow_up)
        else:
            unassigned.append(follow_up)

    return ReportResult(
        report_date=report_date,
        follow_ups_by_manager={
            manager: tuple(sorted(follow_ups, key=_follow_up_order))
            for manager, follow_ups in by_manager.items()
        },
        unassigned_follow_ups=tuple(sorted(unassigned, key=_follow_up_order)),
        warnings=tuple(warnings),
        exact_duplicates_removed=exact_duplicates_removed,
        source_row_count=len(duplicate_groups) + exact_duplicates_removed,
    )


def _follow_up_order(follow_up: FollowUp) -> tuple[int, int]:
    return -follow_up.days_in_status, follow_up.application.row_number


def _duplicate_key(row: ApplicationRow) -> tuple[object, ...]:
    raw_values = {
        _normalized_text(header): value for header, value in row.raw_values.items()
    }
    field_values = (
        raw_values.get(header, getattr(row, attribute) if attribute is not None else None)
        for header, attribute in _EXPORT_FIELDS.items()
    )
    # Ragged CSV rows omit trailing cells that other exports write as empty strings.
    return tuple(None if value == "" else value for value in field_values)


def _row_warnings(
    source_rows: tuple[ApplicationRow, ...], report_date: date
) -> Iterable[DataWarning]:
    row = source_rows[0]
    for value, label, action in (
        (row.candidate_name, "candidate name", "Check the candidate's name."),
        (row.email, "email", "Verify the candidate's email address."),
        (row.job_title, "job title", "Verify which job the candidate applied for."),
        (row.hiring_manager, "hiring manager", "Assign a hiring manager."),
        (row.status, "status", "Verify the application's current status."),
    ):
        if not _normalized_text(value):
            yield DataWarning(
                issue=f"Missing {label}", suggested_action=action, source_rows=source_rows
            )

    status = _normalized_text(row.status)
    if status and status != "rejected" and status not in _FOLLOW_UP_RULES:
        yield DataWarning(
            issue="Unrecognized status",
            suggested_action="Check the application's status in Discovered.",
            source_rows=source_rows,
        )

    if row.status_date is None:
        raw_date = next(
            (
                value
                for header, value in row.raw_values.items()
                if _normalized_text(header) == "status date"
            ),
            None,
        )
        blank = raw_date is None or isinstance(raw_date, str) and not raw_date.strip()
        yield DataWarning(
            issue="Missing status date" if blank else "Invalid status date",
            suggested_action="Check when the current status was last updated.",
            source_rows=source_rows,
        )
    elif row.status_date > report_date:
        yield DataWarning(
            issue="Future status date",
            suggested_action="Check the status date against the report date.",
            source_rows=source_rows,
        )


def _current_row(
    candidates: list[ApplicationRow], report_date: date
) -> ApplicationRow | None:
    if any(row.status_date is None or row.status_date > report_date for row in candidates):
        return None
    latest = max(candidates, key=lambda row: row.status_date or date.min)
    if sum(row.status_date == latest.status_date for row in candidates) == 1:
        return latest
    return None


def _conflict_warning(
    groups: list[tuple[ApplicationRow, ...]], selected: ApplicationRow | None
) -> DataWarning:
    if selected is None:
        action = "Verify which row describes the current application status."
    else:
        action = "Review the conflicting rows and verify the selected latest record."
    source_rows = sorted(
        (row for group in groups for row in group), key=attrgetter("row_number")
    )
    return DataWarning(
        issue="Conflicting application records",
        suggested_action=action,
        source_rows=tuple(source_rows),
        selected_row_number=selected.row_number if selected is not None else None,
    )


def _normalized_text(value: str | None) -> str:
    return value.strip().casefold() if value is not None else ""
