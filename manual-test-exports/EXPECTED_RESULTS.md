# Manual test exports

Open the [weekly recruitment app](http://127.0.0.1:5055/), select **November 30, 2026** as the report date, and upload one file at a time. Each CSV and Excel pair should produce the same report. All names and addresses in these exports are fictional.

## Expected overview

| Scenario | Files | Rows reviewed | Mira Vale | Theo Park | Unassigned | Follow-ups due | Data warnings | Duplicates removed |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Normal applications | [CSV](01-normal.csv) · [Excel](01-normal.xlsx) | 6 | 2 | 1 | 0 | 3 | 0 | 0 |
| Missing and invalid fields | [CSV](02-missing-fields.csv) · [Excel](02-missing-fields.xlsx) | 7 | 0 | 1 | 1 | 2 | 9 | 0 |
| Mixed date formats | [CSV](03-mixed-dates.csv) · [Excel](03-mixed-dates.xlsx) | 4 | 2 | 2 | 0 | 4 | 0 | 0 |
| Duplicates, conflicts, and multiple jobs | [CSV](04-duplicates-conflicts-multiple-jobs.csv) · [Excel](04-duplicates-conflicts-multiple-jobs.xlsx) | 7 | 1 | 2 | 0 | 3 | 2 | 1 |
| Future dates | [CSV](05-future-dates.csv) · [Excel](05-future-dates.xlsx) | 5 | 1 | 0 | 0 | 1 | 3 | 0 |
| Reordered columns and an extra column | [CSV](06-reordered-columns.csv) · [Excel](06-reordered-columns.xlsx) | 3 | 1 | 1 | 0 | 2 | 0 | 0 |
| No overdue applications | [CSV](09-no-overdue.csv) · [Excel](09-no-overdue.xlsx) | 5 | 0 | 0 | 0 | 0 | 0 | 0 |
| Large export | [CSV](10-large-10024.csv) · [Excel](10-large-10024.xlsx) | 10,024 | 8 | 8 | 8 | 24 | 8 | 0 |
| Large export with every application overdue | [Excel](12-large-all-overdue-10024.xlsx) | 10,024 | 5,012 | 5,012 | 0 | 10,024 | 0 | 0 |

The manager picker shows managers with at least one follow-up. The total includes unassigned follow-ups. Data warnings count individual issues, so one row can have more than one warning.

## What to spot-check

- **Normal.** Mira’s list shows Cora Field at **8 days** before Ari North at **2 days**. Theo’s list shows Bella Quill at **4 days**. Drew Finch is at exactly **7 days** and stays off the list. Eden Lake is rejected.
- **Missing fields.** Gina Moss goes to **Unassigned** at **4 days**. Theo gets one entry at **8 days** for `leni.shore@example.test`, labeled **Name missing**. Warnings cover missing manager (rows **2, 3**), missing date (**3**), invalid date (**4**), missing email (**5**), missing job title and status (**6**), missing name (**7**), and unrecognized status (**8**).
- **Mixed dates.** Mira sees Paz Dune (**8 days**) then Nova Alder (**2 days**). Theo sees Quinn Brook (**18 days**) then Oren Vale (**3 days**). The Excel file uses a native date for Quinn alongside the three text formats.
- **Duplicates, conflicts, and multiple jobs.** Remy Gale appears once for Electrician under Mira (**6 days**) and once for Plumber under Theo (**3 days**). Rows **2 and 3** are duplicates. Sol Lane stays on Theo’s list at **2 days** using **row 6**. Tavi March’s two statuses share the same date, so rows **7 and 8** get a conflict warning without a follow-up.
- **Future dates.** Mira gets Yara Flint at **8 days**. Vega Moss (**row 2**) and Wyn Snow (**row 4**) get future-date warnings. Wyn’s rows **3 and 4** also get an unresolved conflict warning. Xavi Finch’s same-day update is zero days old.
- **Reordered columns.** Mira gets Lee Hart (**8 days**) and Theo gets Kim Grove (**2 days**). The extra Region column has no effect on the report.
- **No overdue.** The app shows that five rows were reviewed and that there are no assigned follow-ups, unassigned follow-ups, or data warnings.
- **Large export.** Mira gets Applicants **00001–00008** at **2 days**. Theo gets **00009–00016** at **4 days**. Applicants **00017–00024** are unassigned at **8 days**, with missing-manager warnings on rows **18–25**.
- **Large export with every application overdue.** Mira gets Overdue Applicants **00001–05012** at **4 days**. Theo gets **05013–10024** at **8 days**. Both lists are ordered by source row within their respective waiting times. Theo’s draft contains all **5,012** of his applications.

## Empty and invalid uploads

| File | Expected result |
|---|---|
| [Header-only CSV](07-header-only.csv) or [header-only Excel](07-header-only.xlsx) | **No application rows found** with no report overview. |
| [Zero-byte CSV](07-zero-byte.csv) | **No application rows found** with no report overview. |
| [Malformed CSV](08-malformed.csv) | The upload field reports **The CSV is malformed at row 2.** The report date stays selected. |
| [Unreadable Excel](08-unreadable.xlsx) | The upload field reports **The .xlsx workbook could not be read.** This file contains plain text with an `.xlsx` extension. |
| [Excel with missing required headers](11-missing-required-headers.xlsx) | The upload field reports **Missing required column(s) on row 1: Email, Status Date.** The app shows no report. |

### Invalid upload after a successful report

Generate a report from [the normal Excel export](01-normal.xlsx), then submit either [the workbook with missing headers](11-missing-required-headers.xlsx) or [the unreadable workbook](08-unreadable.xlsx). The app shows the upload error, clears the previous report and its filename, and keeps the selected report date. Submitting a valid file again generates its report normally.

To test email drafts, use a file with results for both managers. Switch to Theo, copy the draft, and download the text file. Both should contain Theo’s applications, with Mira’s and the unassigned applications absent.
