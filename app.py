"""Flask app: dashboard page + REST API."""
from pathlib import Path

import pandas as pd
from flask import Flask, Response, jsonify, render_template, request

import data_processing as dp
import generate_data

app = Flask(__name__)

if not generate_data.OUT.exists():
    generate_data.main()
DATA, CLEANING_REPORT = dp.load_data(generate_data.OUT)


class BadRequest(Exception):
    pass


@app.errorhandler(BadRequest)
def bad_request(error):
    return jsonify(error=str(error)), 400


def parse_date(name):
    value = request.args.get(name)
    if not value:
        return None
    try:
        return pd.to_datetime(value, format="%Y-%m-%d")
    except ValueError:
        raise BadRequest(f"'{name}' ka format YYYY-MM-DD hona chahiye")


def read_filters():
    start, end = parse_date("start"), parse_date("end")
    if start is not None and end is not None and start > end:
        raise BadRequest("Start date, end date se pehle honi chahiye")
    return {"start": start, "end": end,
            "category": request.args.get("category") or None,
            "region": request.args.get("region") or None}


def previous_period(filters):
    """Utne hi dinon ka pichhla period, growth % ke liye. Data na ho to None."""
    start, end = filters["start"], filters["end"]
    if start is None or end is None:
        return None
    prev_end = start - pd.Timedelta(days=1)
    prev_start = prev_end - (end - start)
    if prev_start < DATA["order_date"].min():
        return None
    return dp.kpis(dp.apply_filters(DATA, **{**filters, "start": prev_start, "end": prev_end}))


@app.get("/")
def index():
    return render_template("index.html")


@app.get("/api/filters")
def filters_api():
    return jsonify(
        categories=sorted(DATA["category"].unique()),
        regions=sorted(DATA["region"].unique()),
        min_date=DATA["order_date"].min().strftime("%Y-%m-%d"),
        max_date=DATA["order_date"].max().strftime("%Y-%m-%d"),
        cleaning=CLEANING_REPORT,
    )


@app.get("/api/dashboard")
def dashboard_api():
    filters = read_filters()
    df = dp.apply_filters(DATA, **filters)
    return jsonify(kpis=dp.kpis(df), previous=previous_period(filters), **dp.summary(df))


@app.get("/api/export")
def export_api():
    df = dp.apply_filters(DATA, **read_filters())
    return Response(df.to_csv(index=False, date_format="%Y-%m-%d"), mimetype="text/csv",
                    headers={"Content-Disposition": "attachment; filename=filtered_sales.csv"})


if __name__ == "__main__":
    app.run(debug=False, port=5000)
