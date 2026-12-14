# Weekly recruitment report

Turn a weekly Discovered export into a follow-up list and email draft for each hiring manager. The office manager also gets unassigned applications and data warnings with source row numbers.

## Set up and run locally

Install Python 3.12, then open a terminal in the project folder.

### Windows (PowerShell)

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m flask --app app run --port 5055
```

If your installation provides `python` and `python --version` shows 3.12, you can use `python -m venv .venv` for the first command.

### macOS and Linux

```sh
python3.12 -m venv .venv
./.venv/bin/python -m pip install -r requirements.txt
./.venv/bin/python -m flask --app app run --port 5055
```

After starting the server, open [the local app](http://127.0.0.1:5055/) and keep the terminal open while you use it. Press **Ctrl+C** in the terminal to stop the app. After the first setup, you only need the last command to start it again.

## Generate the weekly report

1. Choose the Discovered export. Use a UTF-8 CSV or an Excel `.xlsx` file with the data on its first worksheet. Choose a file under 16 MiB.
2. Set **Report date** to the Monday the report is for, then select **Generate report**. Use the same date if you rerun that week's report.
3. Confirm the filename under **Current report file** and check the **Confirmed overdue**, **Unknown wait**, and **Needs manager review** counts. The overdue and unknown-wait totals include unassigned applications.
4. Select a hiring manager. Review the list, then choose **Copy draft** or **Download .txt**. Send the draft from your email client.
5. Review **Unassigned follow-ups** to assign an owner to overdue and unknown-wait applications. Use the source row numbers in **Data quality warnings** to check the original export and resolve records that could not be routed.

See the [definition of done](DEFINITION_OF_DONE.md) for the rules that determine when an application needs follow-up.

## Try the sample and run the tests

Upload the provided sample workbook and choose **November 30, 2026**. Expect **47 rows reviewed**, **23 confirmed overdue** (13 for Dana Wu, 5 for Mike Torres, and 5 unassigned), **5 unknown waits** (2 for Dana Wu, 2 for Mike Torres, and 1 unassigned), **17 data warnings**, and **1 duplicate removed**. The [manual test guide](manual-test-exports/EXPECTED_RESULTS.md) covers additional cases and their expected results.

The [testing evidence](testing-evidence/README.md) includes the full pytest output and screenshots from manual testing.

Run the automated suite from the project folder with the virtual environment you created.

- **Windows** — `.\.venv\Scripts\python.exe -m pytest`
- **macOS and Linux** — `./.venv/bin/python -m pytest`

## Why this approach

The browser page lets the office manager review every list and resolve data issues in one place. Plain-text email drafts fit the existing handoff and can be copied into the office manager’s usual email client.

Flask and Jinja render the page, locally served Bootstrap CSS handles the layout, and a small JavaScript file switches between managers and handles draft actions. Python’s CSV reader and openpyxl feed the same follow-up rules. Keeping those rules separate from the web page makes them easy to test and reuse. The app processes each upload in memory on the local machine.
