"""Evaluate recruitment applications against the weekly follow-up rules."""

from collections import defaultdict
from collections.abc import Iterable
from datetime import date
from operator import attrgetter

from recruitment.models import ApplicationReview, ApplicationRow, DataWarning, FollowUp, ReportResult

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
    """Route eligible applications and retain data warnings for all source rows."""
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
    unknown_by_manager: dict[str, list[FollowUp]] = defaultdict(list)
    reviews_by_manager: dict[str, list[ApplicationReview]] = defaultdict(list)
    manager_names: dict[str, str] = {}
    unassigned: list[FollowUp] = []
    unassigned_unknown: list[FollowUp] = []
    for groups in applications.values():
        candidates = [group[0] for group in groups]
        possible_rows = _possible_current_rows(candidates, report_date)
        selected = possible_rows[0] if len(possible_rows) == 1 else None
        review_manager = _review_manager(possible_rows) if selected is None else None
        if len(candidates) > 1:
            warnings.append(_conflict_warning(groups, selected, review_manager))
        if selected is None:
            if review_manager:
                display_name = manager_names.setdefault(review_manager.casefold(), review_manager)
                reviews_by_manager[display_name].append(_application_review(possible_rows))
            continue

        rule = _FOLLOW_UP_RULES.get(_normalized_text(selected.status))
        if rule is None:
            continue
        threshold, reason, suggested_action = rule
        days = None
        verification_action = None
        if selected.status_date is not None and selected.status_date <= report_date:
            days = (report_date - selected.status_date).days
            if days < threshold:
                continue
        else:
            reason, verification_action = _unusable_status_date(selected)
            if selected.status_date is not None:
                reason = "Status date is after the report date"

        follow_up = FollowUp(
            application=selected,
            days_in_status=days,
            reason=reason,
            suggested_action=suggested_action,
            verification_action=verification_action,
        )
        manager = _manager_name(selected)
        assigned_list = unknown_by_manager if days is None else by_manager
        unassigned_list = unassigned_unknown if days is None else unassigned
        if manager:
            display_name = manager_names.setdefault(manager.casefold(), manager)
            assigned_list[display_name].append(follow_up)
        else:
            unassigned_list.append(follow_up)

    return ReportResult(
        report_date=report_date,
        follow_ups_by_manager={
            manager: tuple(sorted(follow_ups, key=_follow_up_order))
            for manager, follow_ups in by_manager.items()
        },
        unassigned_follow_ups=tuple(sorted(unassigned, key=_follow_up_order)),
        unknown_waits_by_manager={
            manager: tuple(sorted(items, key=_source_row_order))
            for manager, items in unknown_by_manager.items()
        },
        unassigned_unknown_waits=tuple(sorted(unassigned_unknown, key=_source_row_order)),
        reviews_by_manager={manager: tuple(items) for manager, items in reviews_by_manager.items()},
        warnings=tuple(warnings),
        exact_duplicates_removed=exact_duplicates_removed,
        source_row_count=len(duplicate_groups) + exact_duplicates_removed,
    )


def _follow_up_order(follow_up: FollowUp) -> tuple[int, int]:
    return -(follow_up.days_in_status or 0), _source_row_order(follow_up)


def _source_row_order(follow_up: FollowUp) -> int:
    return follow_up.application.row_number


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

    if row.status_date is None or row.status_date > report_date:
        issue, action = _unusable_status_date(row)
        yield DataWarning(issue=issue, suggested_action=action, source_rows=source_rows)


def _unusable_status_date(row: ApplicationRow) -> tuple[str, str]:
    if row.status_date is not None:
        return "Future status date", "Check the status date against the report date."
    raw_date = next(
        (
            value for header, value in row.raw_values.items()
            if _normalized_text(header) == "status date"
        ),
        None,
    )
    blank = raw_date is None or isinstance(raw_date, str) and not raw_date.strip()
    issue = "Missing status date" if blank else "Invalid status date"
    return issue, "Check when the current status was last updated."


def _possible_current_rows(
    candidates: list[ApplicationRow], report_date: date
) -> list[ApplicationRow]:
    latest = max(
        (
            row.status_date for row in candidates
            if row.status_date is not None and row.status_date <= report_date
        ),
        default=None,
    )
    # Older dated rows cannot be current when a later valid record exists.
    return [
        row for row in candidates
        if row.status_date is None or row.status_date > report_date or row.status_date == latest
    ]


def _manager_name(row: ApplicationRow) -> str:
    return " ".join((row.hiring_manager or "").split())


def _review_manager(possible_rows: list[ApplicationRow]) -> str | None:
    manager = _manager_name(possible_rows[0])
    if manager and all(
        _manager_name(row).casefold() == manager.casefold()
        and _normalized_text(row.status) in _FOLLOW_UP_RULES
        for row in possible_rows
    ):
        return manager
    return None


def _application_review(possible_rows: list[ApplicationRow]) -> ApplicationReview:
    first = possible_rows[0]
    names = {
        _normalized_text(row.candidate_name): row.candidate_name
        for row in possible_rows if row.candidate_name
    }
    statuses = {
        _normalized_text(row.status): row.status for row in possible_rows if row.status
    }
    if len(names) > 1:
        candidate_name = "Name needs verification"
    else:
        candidate_name = next(iter(names.values()), None) or "Name missing"
    return ApplicationReview(
        candidate_name=candidate_name,
        email=first.email or "",
        job_title=first.job_title or "",
        possible_statuses=tuple(statuses.values()),
    )


def _conflict_warning(
    groups: list[tuple[ApplicationRow, ...]], selected: ApplicationRow | None,
    review_manager: str | None,
) -> DataWarning:
    if review_manager:
        action = f"Ask {review_manager} to verify the current application status."
    elif selected is None:
        action = "Office manager should verify the current status and hiring manager before routing."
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
