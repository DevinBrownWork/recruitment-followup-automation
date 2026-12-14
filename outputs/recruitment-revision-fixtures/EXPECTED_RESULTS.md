# Recruitment report revision fixtures

Open the weekly recruitment app and set **Report date** to **November 30, 2026**. Upload one file at a time. Each CSV and Excel pair contains the same fictional applications and should produce the same report, warnings, and drafts.

| Scenario | Files | Rows reviewed | Confirmed overdue | Unknown wait | Needs manager review | Unassigned total | Data warnings | Duplicates removed |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Missing, invalid, and future dates | [CSV](01-status-dates.csv) · [Excel](01-status-dates.xlsx) | 6 | 1 | 3 | 0 | 0 | 4 | 0 |
| Conflicting records | [CSV](02-conflicting-records.csv) · [Excel](02-conflicting-records.xlsx) | 10 | 1 | 0 | 2 | 0 | 7 | 0 |
| Missing managers and rejected candidates | [CSV](03-unassigned-and-rejected.csv) · [Excel](03-unassigned-and-rejected.xlsx) | 7 | 1 | 1 | 0 | 2 | 8 | 0 |
| Normal and messy applications together | [CSV](04-mixed-applications.csv) · [Excel](04-mixed-applications.xlsx) | 12 | 2 | 3 | 1 | 1 | 8 | 1 |

The overdue and unknown-wait totals include applications in **Unassigned**. **Data warnings** counts issues, so one application can contribute multiple warnings.

## 01. Missing, invalid, and future dates

- **Mira Vale** gets Hazel Quinn (blank date) and Jules Shore (December 2) under **Unknown wait**. **Theo Park** gets Ivan Reed (November 31) under **Unknown wait** and Keira Finch under **Confirmed overdue** at two days.
- Each unknown-wait entry should show the specific reason, a date verification step, and the usual follow-up action for its status.
- Leon Moss is still within the waiting period at seven days. Mabel Dune is rejected. Her future date still appears in **Data quality warnings**.

## 02. Conflicting records

- **Mira Vale** gets Ada Lake under **Needs review**. Rows 2 and 3 tie on date and agree on the manager after normalizing capitalization and spacing.
- **Theo Park** gets Bram Field under **Needs review**. Rows 4 and 5 agree on manager, and both statuses are eligible even though one date is invalid. The draft should list both possible statuses without choosing a current one.
- Cleo Vale (rows 6–7) and Dara Stone (rows 8–9) stay in the office manager's warnings. Cleo's possible records name different managers. One of Dara's possible statuses is **Rejected**.
- Ezra Holt goes to **Theo Park** under **Confirmed overdue** at two days. His conflict warning identifies row 11 as the record used.

## 03. Missing managers and rejected candidates

- **Unassigned** shows Gus Birch under **Confirmed overdue** at four days and Faye Marsh under **Unknown wait** with a missing-date reason and the offer follow-up action.
- Jade Flint is still within the waiting period. The missing manager appears in the warnings.
- All four rejected candidates are excluded from follow-ups. Warnings still show Hana Pike's missing date, Idris Wood's missing manager, and Kim North's missing manager and invalid date. This file produces zero hiring-manager drafts.

## 04. Normal and messy applications together

- Ron Ash's duplicate Plumber row is counted once for **Mira Vale** at two days. His Electrician application appears separately for **Theo Park** at eight days.
- **Unknown wait** shows Noor Gale for Mira (invalid date), Inez Snow for Theo (missing date), and Wren Lane in **Unassigned** (future date and missing manager).
- Zoe Park appears once in Mira's **Needs review** section with both possible statuses.
- Tali Brook's unrecognized status and Uma Vale's missing email appear in the office manager's warnings. Uma also has a missing-date warning. Sid Grove is within the waiting period, and Vik West is rejected.
