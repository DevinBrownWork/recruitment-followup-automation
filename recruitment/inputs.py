"""Read Discovered exports while retaining their source rows and cell values."""

import csv
import re
from collections.abc import Iterable, Iterator, Sequence
from datetime import date, datetime
from io import TextIOWrapper
from pathlib import Path
from typing import BinaryIO
from zipfile import BadZipFile

from openpyxl import load_workbook
from openpyxl.utils.exceptions import InvalidFileException

from .models import ApplicationRow


class InputError(ValueError):
    """The upload cannot be read as a recruitment export."""


_REQUIRED_HEADERS = (
    "Candidate Name",
    "Email",
    "Job Title",
    "Hiring Manager",
    "Status",
    "Status Date",
)
_KNOWN_HEADERS = {header.casefold() for header in (*_REQUIRED_HEADERS, "Assessment Score")}
_NUMERIC_DATE_FORMATS = ("%Y-%m-%d", "%m/%d/%Y")
_ENGLISH_MONTHS = {
    month: number
    for number, month in enumerate("jan feb mar apr may jun jul aug sep oct nov dec".split(), start=1)
}
_MONTH_NAME_DATE = re.compile(r"([0-9]{1,2})\s+([a-zA-Z]{3})\s+([0-9]{4})")


def read_applications(source: BinaryIO, filename: str) -> list[ApplicationRow]:
    """Read a CSV or the first XLSX worksheet from a caller-owned upload stream."""
    extension = Path(filename).suffix.lower()
    if extension == ".csv":
        return _read_csv(source)
    if extension == ".xlsx":
        return _read_xlsx(source)
    raise InputError("Choose a CSV or .xlsx file.")


def _read_csv(source: BinaryIO) -> list[ApplicationRow]:
    wrapper = TextIOWrapper(source, encoding="utf-8-sig", newline="")
    try:
        return _read_rows(_csv_rows(wrapper))
    except UnicodeError as error:
        raise InputError("The CSV could not be read as UTF-8. Export it as a UTF-8 CSV.") from error
    except OSError as error:
        raise InputError("The CSV file could not be read.") from error
    finally:
        wrapper.detach()


def _csv_rows(source: Iterable[str]) -> Iterator[tuple[int, list[str]]]:
    reader = csv.reader(source, strict=True)
    row_number = 1
    try:
        for row in reader:
            yield row_number, row
            row_number = reader.line_num + 1
    except csv.Error as error:
        raise InputError(f"The CSV is malformed at row {row_number}. {error}.") from error


def _read_xlsx(source: BinaryIO) -> list[ApplicationRow]:
    try:
        workbook = load_workbook(source, read_only=True)
        try:
            if not workbook.worksheets:
                raise InputError("The workbook has no worksheet to read.")
            worksheet = workbook.worksheets[0]
            worksheet.reset_dimensions()
            return _read_rows(enumerate(worksheet.values, start=1))
        finally:
            workbook.close()
    except InputError:
        raise
    except (BadZipFile, InvalidFileException, IndexError, KeyError, OSError, SyntaxError, ValueError) as error:
        raise InputError("The .xlsx workbook could not be read. Open and re-save it as .xlsx.") from error


def _read_rows(rows: Iterable[tuple[int, Sequence[object]]]) -> list[ApplicationRow]:
    populated_rows = ((number, row) for number, row in rows if any(_text(value) for value in row))
    first_row = next(populated_rows, None)
    if first_row is None:
        return []

    header_number, headers = first_row
    positions: dict[str, int] = {}
    raw_positions: dict[str, list[int]] = {}
    for index, value in enumerate(headers):
        heading = _text(value)
        if heading is None:
            continue
        raw_positions.setdefault(str(value), []).append(index)
        key = heading.casefold()
        if key in _KNOWN_HEADERS:
            if key in positions:
                raise InputError(f'Column "{heading}" appears more than once on row {header_number}.')
            positions[key] = index

    missing = [header for header in _REQUIRED_HEADERS if header.casefold() not in positions]
    if missing:
        raise InputError(f"Missing required column(s) on row {header_number}: {', '.join(missing)}.")

    named_columns = {index for indexes in raw_positions.values() for index in indexes}
    applications = []
    for row_number, row in populated_rows:
        for index, value in enumerate(row):
            if index not in named_columns and _text(value) is not None:
                raise InputError(f"Row {row_number}, column {index + 1} has a value but no header.")
        applications.append(_application(row_number, row, positions, raw_positions))
    return applications


def _application(
    row_number: int,
    row: Sequence[object],
    positions: dict[str, int],
    raw_positions: dict[str, list[int]],
) -> ApplicationRow:
    def value_at(index: int) -> object:
        return row[index] if index < len(row) else None

    raw_values = {}
    for heading, indexes in raw_positions.items():
        values = tuple(value_at(index) for index in indexes)
        raw_values[heading] = values[0] if len(values) == 1 else values

    return ApplicationRow(
        row_number=row_number,
        raw_values=raw_values,
        candidate_name=_text(value_at(positions["candidate name"])),
        email=_text(value_at(positions["email"])),
        job_title=_text(value_at(positions["job title"])),
        hiring_manager=_text(value_at(positions["hiring manager"])),
        status=_text(value_at(positions["status"])),
        status_date=_date(value_at(positions["status date"])),
    )


def _text(value: object) -> str | None:
    if value is None:
        return None
    return str(value).strip() or None


def _date(value: object) -> date | None:
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if not isinstance(value, str):
        return None

    text = value.strip()
    if match := _MONTH_NAME_DATE.fullmatch(text):
        day, month, year = match.groups()
        month_number = _ENGLISH_MONTHS.get(month.lower())
        if month_number is None:
            return None
        text = f"{month_number}/{day}/{year}"

    for pattern in _NUMERIC_DATE_FORMATS:
        try:
            return datetime.strptime(text, pattern).date()
        except ValueError:
            continue
    return None
