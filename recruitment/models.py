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
    """An eligible application with a confirmed overdue or unknown wait."""

    application: ApplicationRow
    days_in_status: int | None
    reason: str
    suggested_action: str
    verification_action: str | None = None


@dataclass(frozen=True, kw_only=True)
class ApplicationReview:
    """An application whose manager can verify its conflicting records."""

    candidate_name: str
    email: str
    job_title: str
    possible_statuses: tuple[str, ...]
    suggested_action: str = "Verify the current status and status date before following up."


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
    unknown_waits_by_manager: Mapping[str, tuple[FollowUp, ...]] = field(default_factory=dict)
    unassigned_unknown_waits: tuple[FollowUp, ...] = ()
    reviews_by_manager: Mapping[str, tuple[ApplicationReview, ...]] = field(default_factory=dict)

    @property
    def managers(self) -> tuple[str, ...]:
        return tuple(sorted(
            self.follow_ups_by_manager.keys()
            | self.unknown_waits_by_manager.keys()
            | self.reviews_by_manager.keys(),
            key=str.casefold,
        ))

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

    @property
    def total_unknown_waits(self) -> int:
        return len(self.unassigned_unknown_waits) + sum(
            len(items) for items in self.unknown_waits_by_manager.values()
        )

    @property
    def total_manager_reviews(self) -> int:
        return sum(len(items) for items in self.reviews_by_manager.values())
