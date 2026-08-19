[![Quality checks](https://github.com/Avanthika-2104/Customer360-revenue-analytics/actions/workflows/quality.yml/badge.svg)](https://github.com/Avanthika-2104/Customer360-revenue-analytics/actions/workflows/quality.yml)

# Customer360 Revenue Analytics

An end-to-end customer and revenue analytics project that turns raw customer, product, and order data into growth, retention, and customer-value decisions.

> Dataset note: all data is deterministically generated for portfolio use. The project demonstrates analytical methods without presenting simulated customers as real company records.

## Business questions

1. What drives monthly revenue and month-over-month growth?
2. Which product categories contribute the most revenue?
3. How many customers purchase more than once?
4. Which customers are Champions, Loyal, Promising, New, or At Risk?
5. Which acquisition channels bring the highest-value customers?

## Skills demonstrated

- Relational data modelling across customers, products, and orders
- SQL joins, CTEs, `LAG()`, grouped KPIs, and customer-level aggregation
- Python validation, cleaning, RFM scoring, reporting, and visualization
- Reproducible business metrics with automated unit tests
- A Power BI-ready star-schema plan and DAX measure guide

## Quick start

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python src/generate_data.py
python src/pipeline.py
python -m unittest discover -s tests -v
```

## Outputs

- `reports/executive_summary.json`
- `reports/monthly_revenue.csv`
- `reports/category_performance.csv`
- `reports/customer_segments.csv`
- `reports/channel_value.csv`
- `reports/dashboard.png`

## Power BI pathway

The project is ready to become a genuine Power BI project after the report is built in Power BI Desktop. The data model, dashboard layout, and starter DAX are specified in [powerbi/BUILD_GUIDE.md](powerbi/BUILD_GUIDE.md). The repository does not pretend that a `.pbix` file exists before it has been created and reviewed.

## Resume-ready result

Built a Python and SQL customer analytics pipeline over a reproducible multi-table commerce dataset, calculated revenue growth and repeat-customer KPIs, and created RFM-based customer segments for targeted business action.

## Dashboard preview

![Customer360 Revenue Analytics dashboard](reports/dashboard.png)
