# Testing evidence

## Revision browser checks

The updated app was checked in the browser with **November 30, 2026** as the report date. The original workbook showed **47 rows reviewed, 23 confirmed overdue, 5 unknown waits, 0 manager reviews, 6 unassigned follow-ups, and 17 warnings**. Dana Wu's draft showed 13 confirmed overdue entries and two unknown waits. Mike Torres's draft showed five confirmed overdue entries and two unknown waits. His downloaded text matched the browser preview exactly. Eli Kim appeared in Unassigned with an unknown wait.

The missing-fields, duplicate-and-conflict, and future-date fixtures produced identical counts and drafts in Excel and CSV. The invalid and future date entries showed the specific reason and retained the usual follow-up action. Manager-review drafts showed the possible statuses and asked the manager to verify the record. Warnings retained their original source rows.

The final browser check verified **Copy draft** and **Download .txt** for Dana Wu's unknown-wait draft and Theo Park's review-only draft for Wyn Snow. The pasted clipboard text and downloaded file each matched the complete preview. The mixed 10,024-row workbook showed 24 confirmed overdue, including 8 unassigned, with 8 warnings. The all-overdue workbook showed 10,024 confirmed overdue and 5,012 complete entries in each manager's draft.

| Screenshot | What it shows |
|---|---|
| [Original sample overview](revision-screenshots/01-sample-overview.jpg) | Separate totals for confirmed overdue, unknown waits, manager review, and warnings. |
| [Original sample draft](revision-screenshots/02-sample-mike-draft.jpg) | Lena Lee's HVAC Technician application and Carla Nguyen have unknown waits, date verification steps, and their usual follow-up actions. |
| [Original sample Unassigned](revision-screenshots/03-sample-unassigned.jpg) | Five confirmed overdue applications and one unknown wait for Eli Kim. |
| [Invalid status date](revision-screenshots/04-invalid-date-draft.jpg) | Ines Dell's entry has an unknown wait and retains the interview booking action. |
| [Tied status conflict](revision-screenshots/05-tied-status-review.jpg) | Tavi March appears once under Needs review with both possible statuses. |
| [Future status date](revision-screenshots/06-future-date-unknown-wait.jpg) | Vega Moss appears under Unknown wait while Yara Flint remains confirmed overdue. |
| [Future-date conflict draft](revision-screenshots/07-conflict-review-draft.jpg) | Wyn Snow appears in Theo Park's review-only draft with both possible statuses. |
| [Future-date warnings](revision-screenshots/08-future-date-warnings.jpg) | Both future-date warnings and Wyn's conflict warning remain, with source rows. |
| [Dana's sample draft](revision-screenshots/09-sample-dana-draft.jpg) | Pia Lee and Quinn Santos show unknown waits, the missing-date reason, and their usual follow-up actions. |
| [Final all-overdue large run](revision-screenshots/10-large-all-overdue.jpg) | 10,024 rows reviewed and confirmed overdue, with 5,012 entries for the selected manager. |

## Automated tests

**101 passed** in the [latest pytest run](pytest-results-revision.txt) on Windows with Python 3.12.10. The [original pytest output](pytest-results.txt) records the 78-test submission run. The suite covers CSV and Excel input, follow-up thresholds, manager grouping, data warnings, upload errors, and the sample workbook. The revision adds cases for unknown waits, conflict routing, and manager draft contents.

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
