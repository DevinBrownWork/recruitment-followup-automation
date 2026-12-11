# Weekly recruitment report

**Status** — Finalized. The requirements and customer questions below record the original agreement.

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

- **Hiring manager** — A ready-to-send list of that manager’s overdue applications, oldest first. Include the report date, candidate name and email, job title, current status, status date, days in status, reason flagged, and suggested action.
- **Office manager** — Show the report date, overdue counts by manager, and overdue applications without an owner. Include a separate data quality section covering every missing manager, missing or invalid date, and conflicting record, including applications that are within their waiting period or are rejected. Give the application, source row numbers, issue, and action needed. Show the row used for resolved conflicts and the number of exact duplicates removed.

## Messy data and edge cases

- **Application identity** — Remove exact duplicate rows. Use trimmed, case-insensitive email and job title as the application key. Keep different jobs separate. This assumes one application per email and job title.
- **Conflicts** — Use the uniquely latest dated row when valid dates establish the order and report the conflict. If a missing or invalid date or a tie at the latest date leaves the current row uncertain, send the conflict for review. Its overdue status stays undetermined.
- **Missing fields and dates** — A missing manager prevents routing. A missing, unreadable, or future status date leaves the wait time unknown. Surface rows with a missing email or job title, or a blank or unrecognized status, for review. Accept Excel dates and the sample’s three date formats (`yyyy-mm-dd`, `d mmm yyyy`, and month-first `m/d/yyyy`).
- **File shape and size** — Match columns by header and ignore extras. Report missing required headers or an unreadable workbook clearly. An empty or header-only export should give a clear no-data result. Exports with 10,000 or more rows should produce complete reports under the same rules.

## Testing starting point

For **November 30, 2026**, expect 47 source rows, 1 exact duplicate removed, and 44 email-and-job pairs. Verify 23 follow-ups (13 Dana Wu, 5 Mike Torres, 5 unassigned) and warnings for 10 missing managers, 5 missing dates, and 2 conflicts. Verify both file formats and test the thresholds, unresolved conflicts, date formats, and file edge cases above.

## Questions we would ask the customer

- Does the Monday export cover all open applications? Older cases outside the export cannot appear in the report.
- Does `Status Date` change only when the status changes? Can the export include call, booking, or scheduled interview details?
- Are the thresholds and calendar-day convention right for every role? Who owns unassigned applications, including Electrician?
- Can the export include an application ID and a hiring manager email? What date convention does the live CSV use?
