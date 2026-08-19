"""Build the Customer360 analytical layer, KPIs, RFM segments, and dashboard."""

from __future__ import annotations

import argparse
import json
import sqlite3
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


REQUIRED = {
    "customers": {"customer_id", "signup_date", "city", "acquisition_channel"},
    "products": {"product_id", "product_name", "category", "list_price"},
    "orders": {"order_id", "order_date", "customer_id", "product_id", "quantity", "discount_pct", "status", "net_revenue"},
}


def load_and_validate(data_dir: Path) -> dict[str, pd.DataFrame]:
    tables = {name: pd.read_csv(data_dir / f"{name}.csv") for name in REQUIRED}
    for name, required_columns in REQUIRED.items():
        missing = required_columns - set(tables[name].columns)
        if missing:
            raise ValueError(f"{name} is missing columns: {sorted(missing)}")

    tables["customers"]["signup_date"] = pd.to_datetime(tables["customers"]["signup_date"], errors="coerce")
    tables["orders"]["order_date"] = pd.to_datetime(tables["orders"]["order_date"], errors="coerce")
    tables["orders"]["net_revenue"] = pd.to_numeric(tables["orders"]["net_revenue"], errors="coerce")
    tables["products"]["list_price"] = pd.to_numeric(tables["products"]["list_price"], errors="coerce")

    if tables["customers"]["customer_id"].duplicated().any():
        raise ValueError("customer_id must be unique")
    if tables["products"]["product_id"].duplicated().any():
        raise ValueError("product_id must be unique")
    if tables["orders"]["order_id"].duplicated().any():
        raise ValueError("order_id must be unique")
    if (tables["orders"]["net_revenue"] < 0).any():
        raise ValueError("net_revenue must not be negative")

    unknown_customers = set(tables["orders"]["customer_id"]) - set(tables["customers"]["customer_id"])
    unknown_products = set(tables["orders"]["product_id"]) - set(tables["products"]["product_id"])
    if unknown_customers or unknown_products:
        raise ValueError("Orders contain invalid customer or product references")
    return tables


def build_sqlite(tables: dict[str, pd.DataFrame], database_path: Path, sql_path: Path) -> dict[str, pd.DataFrame]:
    with sqlite3.connect(database_path) as connection:
        for name, frame in tables.items():
            sql_frame = frame.copy()
            for column in sql_frame.select_dtypes(include=["datetime64[ns]"]).columns:
                sql_frame[column] = sql_frame[column].dt.strftime("%Y-%m-%d")
            sql_frame.to_sql(name, connection, if_exists="replace", index=False)
        script = sql_path.read_text(encoding="utf-8")
        results: dict[str, pd.DataFrame] = {}
        for block in [item.strip() for item in script.split("-- QUERY:") if item.strip()]:
            name, statement = block.split("\n", 1)
            results[name.strip()] = pd.read_sql_query(statement, connection)
    return results


def score_customers(metrics: pd.DataFrame) -> pd.DataFrame:
    scored = metrics.copy()
    scored["r_score"] = np.ceil((1.0 - scored["recency_days"].rank(pct=True, method="average")) * 4.0 + 1.0).astype(int).clip(1, 5)
    scored["f_score"] = np.ceil(scored["completed_orders"].rank(pct=True, method="average") * 5.0).astype(int).clip(1, 5)
    scored["m_score"] = np.ceil(scored["lifetime_revenue"].rank(pct=True, method="average") * 5.0).astype(int).clip(1, 5)
    scored["rfm_score"] = scored["r_score"] * 100 + scored["f_score"] * 10 + scored["m_score"]

    conditions = [
        (scored["r_score"] >= 4) & (scored["f_score"] >= 4) & (scored["m_score"] >= 4),
        (scored["r_score"] >= 3) & (scored["f_score"] >= 3),
        (scored["r_score"] <= 2) & (scored["f_score"] >= 3),
        (scored["completed_orders"] == 1) & (scored["r_score"] >= 4),
    ]
    labels = ["Champions", "Loyal", "At Risk", "New"]
    scored["customer_segment"] = np.select(conditions, labels, default="Promising")
    return scored.sort_values(["customer_segment", "lifetime_revenue"], ascending=[True, False]).reset_index(drop=True)


def create_dashboard(monthly: pd.DataFrame, categories: pd.DataFrame, segments: pd.DataFrame, channels: pd.DataFrame, output: Path) -> None:
    plt.style.use("seaborn-v0_8-whitegrid")
    fig, axes = plt.subplots(2, 2, figsize=(14, 9))
    fig.suptitle("Customer360 - Revenue and Customer Value", fontsize=18, fontweight="bold")

    axes[0, 0].plot(monthly["month"], monthly["revenue"], marker="o", color="#7C3AED")
    axes[0, 0].set_title("Monthly net revenue")
    axes[0, 0].tick_params(axis="x", rotation=35)
    axes[0, 0].set_ylabel("Revenue")

    category_plot = categories.sort_values("revenue")
    axes[0, 1].barh(category_plot["category"], category_plot["revenue"], color="#0891B2")
    axes[0, 1].set_title("Revenue by product category")

    segment_counts = segments["customer_segment"].value_counts().sort_values()
    axes[1, 0].barh(segment_counts.index, segment_counts.values, color="#F59E0B")
    axes[1, 0].set_title("RFM customer segments")
    axes[1, 0].set_xlabel("Customers")

    channel_plot = channels.sort_values("revenue_per_customer", ascending=False)
    axes[1, 1].bar(channel_plot["acquisition_channel"], channel_plot["revenue_per_customer"], color="#16A34A")
    axes[1, 1].set_title("Revenue per customer by acquisition channel")
    axes[1, 1].tick_params(axis="x", rotation=25)

    fig.tight_layout(rect=(0, 0, 1, 0.95))
    output.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output, dpi=160, bbox_inches="tight")
    plt.close(fig)


def run_pipeline(data_dir: Path, report_dir: Path, database_path: Path) -> dict[str, object]:
    tables = load_and_validate(data_dir)
    sql_path = Path(__file__).resolve().parents[1] / "sql" / "analysis.sql"
    results = build_sqlite(tables, database_path, sql_path)
    monthly = results["monthly_revenue"]
    categories = results["category_performance"]
    customer_metrics = results["customer_metrics"]
    segments = score_customers(customer_metrics)

    customers = tables["customers"]
    channel_value = segments.merge(customers[["customer_id", "acquisition_channel"]], on="customer_id")
    channel_value = (
        channel_value.groupby("acquisition_channel", as_index=False)
        .agg(customers=("customer_id", "nunique"), revenue=("lifetime_revenue", "sum"))
    )
    channel_value["revenue_per_customer"] = channel_value["revenue"] / channel_value["customers"]
    channel_value = channel_value.sort_values("revenue_per_customer", ascending=False)

    completed = tables["orders"][tables["orders"]["status"] == "Completed"]
    customer_order_counts = completed.groupby("customer_id")["order_id"].nunique()
    purchasing_customers = int(customer_order_counts.size)
    repeat_customers = int((customer_order_counts > 1).sum())
    total_revenue = float(completed["net_revenue"].sum())
    summary: dict[str, object] = {
        "orders_analyzed": int(len(tables["orders"])),
        "completed_orders": int(len(completed)),
        "total_net_revenue": round(total_revenue, 2),
        "average_order_value": round(float(completed["net_revenue"].mean()), 2),
        "purchasing_customers": purchasing_customers,
        "repeat_customer_rate_pct": round(100.0 * repeat_customers / max(purchasing_customers, 1), 2),
        "top_revenue_category": str(categories.iloc[0]["category"]),
        "highest_value_acquisition_channel": str(channel_value.iloc[0]["acquisition_channel"]),
        "champion_customers": int((segments["customer_segment"] == "Champions").sum()),
        "at_risk_customers": int((segments["customer_segment"] == "At Risk").sum()),
    }

    report_dir.mkdir(parents=True, exist_ok=True)
    monthly.to_csv(report_dir / "monthly_revenue.csv", index=False)
    categories.to_csv(report_dir / "category_performance.csv", index=False)
    segments.to_csv(report_dir / "customer_segments.csv", index=False)
    channel_value.to_csv(report_dir / "channel_value.csv", index=False)
    (report_dir / "executive_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    create_dashboard(monthly, categories, segments, channel_value, report_dir / "dashboard.png")
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=Path("data"))
    parser.add_argument("--reports", type=Path, default=Path("reports"))
    parser.add_argument("--database", type=Path, default=Path("analytics.db"))
    args = parser.parse_args()
    summary = run_pipeline(args.data_dir, args.reports, args.database)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
