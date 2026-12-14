from datetime import date
from io import BytesIO

from flask import Flask, Request, render_template, request
from werkzeug.exceptions import RequestEntityTooLarge

from recruitment.inputs import InputError, read_applications
from recruitment.rules import build_report


MAX_UPLOAD_MIB = 16


class InMemoryUploadRequest(Request):
    """Keep multipart uploads in memory for the lifetime of the request."""

    def _get_file_stream(
        self, total_content_length, content_type, filename=None, content_length=None
    ):
        return BytesIO()


app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = MAX_UPLOAD_MIB * 1024 * 1024
app.request_class = InMemoryUploadRequest


@app.after_request
def prevent_report_caching(response):
    if request.method == "POST":
        response.headers["Cache-Control"] = "no-store"
    return response


@app.errorhandler(RequestEntityTooLarge)
def upload_too_large(error):
    message = f"The upload is too large. Choose a CSV or Excel export under {MAX_UPLOAD_MIB} MiB."
    return render_template("index.html", date_value="", errors={"file": message}), error.code


@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "GET":
        return render_template("index.html", date_value="")

    date_value = request.form.get("report_date", "")
    upload = request.files.get("export")
    errors = {}
    try:
        report_date = date.fromisoformat(date_value)
        if report_date.isoformat() != date_value:
            raise ValueError
    except ValueError:
        errors["date"] = "Select a valid report date."

    if upload is None or not upload.filename:
        errors["file"] = "Choose a CSV or Excel (.xlsx) export."

    if errors:
        return render_template("index.html", date_value=date_value, errors=errors), 400

    try:
        rows = read_applications(upload.stream, upload.filename)
    except InputError as error:
        return render_template(
            "index.html", date_value=date_value, errors={"file": str(error)}
        ), 400

    report = build_report(rows, report_date)
    drafts = {
        manager: render_template(
            "email.txt",
            date_value=date_value,
            manager=manager,
            items=report.follow_ups_by_manager.get(manager, ()),
            unknown_waits=report.unknown_waits_by_manager.get(manager, ()),
            reviews=report.reviews_by_manager.get(manager, ()),
        )
        for manager in report.managers
    }
    return render_template(
        "index.html",
        report=report,
        date_value=date_value,
        source_name=upload.filename,
        managers=drafts.keys(),
        drafts=drafts,
    )
