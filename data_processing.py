"""Pandas: data load, cleaning, filtering aur saari calculations."""
import pandas as pd

from generate_data import CATALOG

CATEGORY_NAMES = {name.lower(): name for name in CATALOG}


def load_data(path):
    """CSV padho aur clean karo. Returns (clean_df, cleaning_report)."""
    df = pd.read_csv(path, parse_dates=["order_date"])
    report = {"raw_rows": len(df)}

    before = len(df)
    df = df.drop_duplicates()
    report["duplicates_removed"] = before - len(df)

    before = len(df)
    df = df[df["quantity"] > 0].copy()
    report["invalid_quantity_removed"] = before - len(df)

    report["missing_region_filled"] = int(df["region"].isna().sum())
    df["region"] = df["region"].fillna("Unknown")

    fixed = df["category"].str.strip().str.lower().map(CATEGORY_NAMES)
    report["category_names_fixed"] = int((fixed != df["category"]).sum())
    df["category"] = fixed

    df["revenue"] = df["quantity"] * df["unit_price"] * (1 - df["discount"])
    df["profit"] = df["revenue"] - df["quantity"] * df["unit_cost"]
    report["clean_rows"] = len(df)
    return df.reset_index(drop=True), report


def apply_filters(df, start=None, end=None, category=None, region=None):
    mask = pd.Series(True, index=df.index)
    if start is not None:
        mask &= df["order_date"] >= start
    if end is not None:
        mask &= df["order_date"] <= end
    if category:
        mask &= df["category"] == category
    if region:
        mask &= df["region"] == region
    return df[mask]


def delivered(df):
    """Revenue/profit sirf delivered orders se (returned/cancelled ko sale nahi ginte)."""
    return df[df["status"] == "Delivered"]


def kpis(df):
    sold = delivered(df)
    revenue = float(sold["revenue"].sum())
    profit = float(sold["profit"].sum())
    orders = int(sold["order_id"].nunique())
    total_orders = int(df["order_id"].nunique())
    returned = int(df.loc[df["status"] == "Returned", "order_id"].nunique())
    return {
        "revenue": round(revenue, 2),
        "profit": round(profit, 2),
        "orders": orders,
        "avg_order_value": round(revenue / orders, 2) if orders else 0,
        "profit_margin": round(profit / revenue * 100, 2) if revenue else 0,
        "return_rate": round(returned / total_orders * 100, 2) if total_orders else 0,
    }


def _records(frame):
    return frame.round(2).to_dict(orient="records")


def _group(sold, column):
    return (sold.groupby(column)
            .agg(revenue=("revenue", "sum"), profit=("profit", "sum"),
                 units=("quantity", "sum"), orders=("order_id", "nunique"))
            .reset_index()
            .sort_values("revenue", ascending=False))


def monthly_trend(df):
    sold = delivered(df)
    if sold.empty:
        return []
    month = sold["order_date"].dt.to_period("M")
    table = sold.groupby(month)[["revenue", "profit"]].sum()
    # beech ke khaali months ko 0 dikhao, warna trend line galat lagegi
    table = table.reindex(pd.period_range(month.min(), month.max(), freq="M"), fill_value=0)
    table.insert(0, "month", table.index.strftime("%b %y"))
    return _records(table)


def summary(df):
    sold = delivered(df)
    status = df.groupby("status")["order_id"].nunique().reset_index(name="orders")
    return {
        "monthly": monthly_trend(df),
        "categories": _records(_group(sold, "category")),
        "regions": _records(_group(sold, "region")),
        "payments": _records(_group(sold, "payment_method")),
        "top_products": _records(_group(sold, "product").head(8)),
        "status": _records(status.sort_values("orders", ascending=False)),
    }
