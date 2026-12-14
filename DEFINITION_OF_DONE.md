# Weekly recruitment report

**Status** — Includes the approved changes for unknown waits and conflicting records.

The tool takes a weekly Discovered export in CSV or `.xlsx` and prepares one follow-up list per hiring manager and a review report for the office manager.

## Follow-up rules

Use the Monday the report is for as the report date. Keep that date on reruns. Treat `Status Date` as the last update to the current status and count elapsed calendar days. A same-day update is zero days.

| Current status | When to flag | Suggested next action |
| --- | --- | --- |
| Assessment Completed | 2 days or more | Check whether the candidate was contacted and follow up if needed. |
| Interview Requested | 2 days or more | Check whether the candidate booked and offer help scheduling if needed. |
| Interview Scheduled | More than 7 days | Check the interview date and outcome. The interview may still be upcoming. |
| New candidate, Send Assessment, Offer Sent | More than 7 days | Review the application and take the next step for its status. |
| Rejected | Excluded | No follow-up. |

List each application once using its status-specific rule. The export shows status and age, so the suggested actions ask managers to verify what happened. A blank assessment score has no effect on eligibility.

## Expected reports

- **Hiring manager** — A ready-to-send draft with confirmed overdue applications oldest first, followed by separate **Unknown wait** and **Needs review** sections where applicable. Include the report date, candidate name and email, job title, known status and timing, reason, and suggested action. For an unknown wait, give the specific date issue and both the date verification step and the usual follow-up action. For unresolved conflicts routed to the hiring manager, list possible statuses and ask the manager to verify the current record.
- **Office manager** — Show separate counts for confirmed overdue, unknown wait, and cases routed for manager review. Include unassigned overdue and unknown-wait applications and a separate data quality section covering missing fields, date issues, and conflicting records, including applications within their waiting period or rejected. Give the application, source row numbers, issue, and action needed. Show the row used for resolved conflicts and the number of exact duplicates removed.

## Messy data and edge cases

- **Application identity** — Remove exact duplicate rows. Use trimmed, case-insensitive email and job title as the application key. Keep different jobs separate. This assumes one application per email and job title.
- **Conflicts** — Use the uniquely latest dated row when valid dates establish the order and report the conflict. Possible current rows include those tied at the latest valid date and any with blank, invalid, or future dates. Route an unresolved conflict to **Needs review** when all possible current rows name the same manager and all their statuses are eligible for follow-up. Otherwise flag it for office-manager review before routing.
- **Missing fields and dates** — A missing manager sends otherwise eligible applications to Unassigned. A blank, invalid, or future status date on an established current row leaves the wait unknown. Surface rows with a missing email or job title, or a blank or unrecognized status, for office-manager review. Use **Name missing** when email and job title identify the application. Accept Excel dates and the sample’s three date formats (`yyyy-mm-dd`, `d mmm yyyy`, and month-first `m/d/yyyy`).
- **File shape and size** — Match columns by header and ignore extras. Report missing required headers or an unreadable workbook clearly. An empty or header-only export should give a clear no-data result. Exports with 10,000 or more rows should produce complete reports under the same rules.

## Testing starting point

For **November 30, 2026**, expect 47 source rows, 1 exact duplicate removed, and 44 email-and-job pairs. Verify 23 confirmed overdue (13 Dana Wu, 5 Mike Torres, 5 unassigned), 5 unknown waits (2 Dana Wu, 2 Mike Torres, 1 unassigned), and warnings for 10 missing managers, 5 missing dates, and 2 resolved conflicts. Verify both file formats and test the thresholds, unresolved conflicts, date formats, and file edge cases above.

## Questions we would ask the customer

- Does the Monday export cover all open applications? Older cases outside the export cannot appear in the report.
- Does `Status Date` change only when the status changes? Can the export include call, booking, or scheduled interview details?
- Are the thresholds and calendar-day convention right for every role? Who owns unassigned applications, including Electrician?
- Can the export include an application ID and a hiring manager email? What date convention does the live CSV use?
