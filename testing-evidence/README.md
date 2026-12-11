# Testing evidence

## Automated tests

**78 passed** on Windows with Python 3.12.10. The [full pytest output](pytest-results.txt) lists every test and its result. The suite covers CSV and Excel input, follow-up thresholds, manager grouping, data warnings, upload errors, and the sample workbook.

Run this command from the project folder in Windows PowerShell.

```powershell
.\.venv\Scripts\python.exe -B -m pytest -vv -ra --color=no -p no:cacheprovider
```

## Manual screenshots

These screenshots show the original manual runs. Each caption uses the report date selected in the screenshot. I checked the visible counts and messages by submitting the same files and dates to the Flask app. The [manual test guide](../manual-test-exports/EXPECTED_RESULTS.md) uses November 30, 2026, so date-sensitive results can differ.

| Scenario | Report date | Result shown |
|---|---|---|
| [Normal report](screenshots/01-normal-report.png) | Dec 7, 2026 | Six rows, five follow-ups, and no warnings. Mira’s list shows two candidates with wait times and next actions. |
| [Missing and invalid fields](screenshots/02-missing-fields.png) | Dec 7, 2026 | Seven rows, two follow-ups including one unassigned, and nine warnings with source row numbers. |
| [Mixed date formats](screenshots/03-mixed-dates.png) | Dec 7, 2026 | Four rows and four follow-ups with no date warnings. |
| [Duplicates and conflicts](screenshots/04-duplicates-and-conflicts.png) | Dec 7, 2026 | Seven rows, one duplicate removed, three follow-ups, and two conflicts. The report shows which row was used for Sol Lane and leaves Tavi March’s conflict unresolved. |
| [Dates relative to the report](screenshots/05-date-relative-to-report.png) | Dec 7, 2026 | Three follow-ups and one conflict warning. The December 1 and 2 dates have passed by this report date. Wyn Snow’s conflict uses row 4. |
| [Reordered columns](screenshots/06-reordered-columns.png) | Dec 7, 2026 | Three rows and three follow-ups with no warnings, despite reordered columns and an extra Region column. |
| [Header-only workbook](screenshots/07-header-only-workbook.png) | Dec 7, 2026 | The app displays “No application rows found.” |
| [Unreadable workbook](screenshots/08-unreadable-workbook.png) | Dec 7, 2026 | The upload form shows a workbook-read error and keeps the selected date. |
| [Missing required headers](screenshots/09-missing-required-headers.png) | Dec 30, 2026 | The upload form identifies the missing Email and Status Date columns. |
| [10,024 overdue applications](screenshots/10-large-all-overdue.png) | Dec 30, 2026 | All 10,024 rows qualify for follow-up. Each manager has 5,012, with no unassigned follow-ups or warnings. |
