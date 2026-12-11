"""File and report records shared by the readers, rules, and web interface."""

from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import date


@dataclass(frozen=True, kw_only=True)
class ApplicationRow:
    """A row with parsed fields and its original values keyed by source header."""

    row_number: int
    raw_values: Mapping[str, object]
    candidate_name: str | None
    email: str | None
    job_title: str | None
    hiring_manager: str | None
    status: str | None
    status_date: date | None


@dataclass(frozen=True, kw_only=True)
class FollowUp:
    """An overdue application and the action suggested by its current status."""

    application: ApplicationRow
    days_in_status: int
    reason: str
    suggested_action: str


@dataclass(frozen=True, kw_only=True)
class DataWarning:
    """A data issue with the original rows needed to investigate it."""

    issue: str
    suggested_action: str
    source_rows: tuple[ApplicationRow, ...]
    selected_row_number: int | None = None


@dataclass(frozen=True, kw_only=True)
class ReportResult:
    """The follow-up lists and data quality findings for one report date."""

    report_date: date
    follow_ups_by_manager: Mapping[str, tuple[FollowUp, ...]] = field(default_factory=dict)
    unassigned_follow_ups: tuple[FollowUp, ...] = ()
    warnings: tuple[DataWarning, ...] = ()
    exact_duplicates_removed: int = 0
    source_row_count: int = 0

    @property
    def follow_up_counts_by_manager(self) -> dict[str, int]:
        return {
            manager: len(follow_ups) for manager, follow_ups in self.follow_ups_by_manager.items()
        }

    @property
    def total_follow_ups(self) -> int:
        return len(self.unassigned_follow_ups) + sum(
            len(follow_ups) for follow_ups in self.follow_ups_by_manager.values()
        )
