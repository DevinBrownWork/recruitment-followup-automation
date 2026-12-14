# Manual test exports

Open the [weekly recruitment app](http://127.0.0.1:5055/), select **November 30, 2026** as the report date, and upload one file at a time. Each CSV and Excel pair should produce the same report. All names and addresses in these exports are fictional.

## Expected overview

| Scenario | Files | Rows reviewed | Mira Vale overdue | Theo Park overdue | Unassigned overdue | Confirmed overdue | Data warnings | Duplicates removed |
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

The overdue and unknown-wait totals include unassigned applications. The manager picker includes managers with any overdue, unknown-wait, or review items. Data warnings count individual issues, so one row can have more than one warning.

| Scenario | Unknown wait | Needs manager review |
|---|---|---|
| Missing and invalid fields | 1 for Mira Vale | 0 |
| Duplicates, conflicts, and multiple jobs | 0 | 1 for Mira Vale |
| Future dates | 1 for Mira Vale | 1 for Theo Park |

The other scenarios in the overview above have zero unknown waits and zero manager reviews.

## What to spot-check

- **Normal.** Mira’s list shows Cora Field at **8 days** before Ari North at **2 days**. Theo’s list shows Bella Quill at **4 days**. Drew Finch is at exactly **7 days** and stays off the list. Eden Lake is rejected.
- **Missing fields.** Gina Moss goes to **Unassigned** at **4 days**. Theo gets one entry at **8 days** for `leni.shore@example.test`, labeled **Name missing**. Mira gets Ines Dell under **Unknown wait** with an invalid-date reason and the usual interview booking action. Warnings cover missing manager (rows **2, 3**), missing date (**3**), invalid date (**4**), missing email (**5**), missing job title and status (**6**), missing name (**7**), and unrecognized status (**8**).
- **Mixed dates.** Mira sees Paz Dune (**8 days**) then Nova Alder (**2 days**). Theo sees Quinn Brook (**18 days**) then Oren Vale (**3 days**). The Excel file uses a native date for Quinn alongside the three text formats.
- **Duplicates, conflicts, and multiple jobs.** Remy Gale appears once for Electrician under Mira (**6 days**) and once for Plumber under Theo (**3 days**). Rows **2 and 3** are duplicates. Sol Lane stays on Theo’s list at **2 days** using **row 6**. Tavi March appears once in Mira’s **Needs review** section because rows **7 and 8** share a date and disagree on status.
- **Future dates.** Mira gets Yara Flint at **8 days** and Vega Moss under **Unknown wait** because row **2** is dated after the report. Theo gets Wyn Snow under **Needs review** because rows **3 and 4** disagree on status and row **4** is dated after the report. Both future-date warnings and Wyn’s conflict warning remain. Xavi Finch’s same-day update is zero days old.
- **Reordered columns.** Mira gets Lee Hart (**8 days**) and Theo gets Kim Grove (**2 days**). The extra Region column has no effect on the report.
- **No overdue.** The app shows that five rows were reviewed and that there are no assigned follow-ups, unassigned follow-ups, or data warnings.
- **Large export.** Mira gets Applicants **00001–00008** at **2 days**. Theo gets **00009–00016** at **4 days**. Applicants **00017–00024** are unassigned at **8 days**, with missing-manager warnings on rows **18–25**.
- **Large export with every application overdue.** Mira gets Overdue Applicants **00001–05012** at **4 days**. Theo gets **05013–10024** at **8 days**. Both lists are ordered by source row within their respective waiting times. Theo’s draft contains all **5,012** of his applications.

## Revision fixtures

Use **November 30, 2026** for every file below. The overdue and unknown-wait totals include unassigned applications. The **Unassigned** column shows their combined count.

| Scenario | Files | Rows reviewed | Confirmed overdue | Unknown wait | Needs manager review | Unassigned | Warnings | Duplicates removed |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 13. Missing, invalid, and future dates | [CSV](13-revision-status-dates.csv) · [Excel](13-revision-status-dates.xlsx) | 6 | 1 | 3 | 0 | 0 | 4 | 0 |
| 14. Conflicting records | [CSV](14-revision-conflicting-records.csv) · [Excel](14-revision-conflicting-records.xlsx) | 10 | 1 | 0 | 2 | 0 | 7 | 0 |
| 15. Unassigned and rejected applications | [CSV](15-revision-unassigned-and-rejected.csv) · [Excel](15-revision-unassigned-and-rejected.xlsx) | 7 | 1 | 1 | 0 | 2 | 8 | 0 |
| 16. Mixed applications | [CSV](16-revision-mixed-applications.csv) · [Excel](16-revision-mixed-applications.xlsx) | 12 | 2 | 3 | 1 | 1 | 8 | 1 |
| 17. Review routing and missing fields | [CSV](17-revision-review-routing-and-missing-fields.csv) · [Excel](17-revision-review-routing-and-missing-fields.xlsx) | 9 | 0 | 1 | 1 | 0 | 12 | 0 |

- **13. Status dates.** Mira's draft shows Hazel Quinn with a missing date and Jules Shore with a future date. Theo's draft shows Ivan Reed with an invalid date and Keira Finch as overdue at two days. All three unknown waits retain the date verification step and the usual follow-up action. Leon Moss is within the waiting period at seven days. Rejected candidate Mabel Dune appears in the warnings for a future date.
- **14. Conflicts.** Ada Lake appears under **Needs review** for Mira, and Bram Field appears under **Needs review** for Theo. Each draft lists both possible statuses. Cleo Vale stays in the office manager's warnings because the possible records name different managers. Dara Stone also stays with the office manager because one possible status is **Rejected**. Ezra Holt appears under **Confirmed overdue** for Theo at two days, and his warning identifies row 11 as the row used.
- **15. Unassigned and rejected.** **Unassigned** shows Gus Birch at four days and Faye Marsh with an unknown wait. Jade Flint is within the waiting period and has a missing-manager warning. All four rejected candidates stay out of follow-ups, while their field and date warnings remain. This file produces zero hiring-manager drafts.
- **16. Mixed applications.** Ron Ash's duplicate Plumber row is removed. His Plumber application appears once for Mira at two days and his Electrician application appears for Theo at eight days. Noor Gale (invalid date) and Inez Snow (missing date) appear in their managers' **Unknown wait** sections. Wren Lane (future date) appears under **Unassigned** with an unknown wait. Zoe Park appears once under **Needs review** for Mira. Tali Brook's unrecognized status and Uma Vale's missing email and date appear in the office manager's warnings. Sid Grove is within the waiting period, and Vik West is rejected.
- **17. Review routing and missing fields.** Aster Bell (rows 2–3) stays with the office manager because one possible row lacks a manager. Bea Frost (rows 4–5) stays with the office manager because one possible row lacks a status. Theo's review draft shows Cam Reed with **Interview Requested** and **Send Assessment**. An older, superseded rejection under Mira is still visible in the conflict warning. Mira's draft shows `unnamed@example.test` as **Name missing**, with an unknown wait and the interview booking action. Devin Coal's missing job title and invalid date go to the office manager's warnings.

To verify draft actions, use file 13 for **Unknown wait** and file 14 or 17 for **Needs review**. Copy the draft into a blank text editor and compare it and the downloaded text file with the preview. Confirm that office-manager-only cases and unassigned applications stay out of the hiring-manager drafts.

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
