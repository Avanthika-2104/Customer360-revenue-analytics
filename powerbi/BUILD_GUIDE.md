# Power BI build guide

Use this guide to turn the completed Python/SQL project into a real Power BI dashboard. Do not add Power BI to a resume until the `.pbix` file is built and you can explain the model and measures.

## Data model

- `customers[customer_id]` 1 -> many `orders[customer_id]`
- `products[product_id]` 1 -> many `orders[product_id]`
- Create a Date table and relate `Date[Date]` 1 -> many `orders[order_date]`

Mark the Date table as the model's date table. Keep filters single-directional from dimensions to the order fact.

## Starter DAX measures

```DAX
Net Revenue =
CALCULATE(SUM(orders[net_revenue]), orders[status] = "Completed")

Completed Orders =
CALCULATE(DISTINCTCOUNT(orders[order_id]), orders[status] = "Completed")

Average Order Value =
DIVIDE([Net Revenue], [Completed Orders])

Purchasing Customers =
CALCULATE(DISTINCTCOUNT(orders[customer_id]), orders[status] = "Completed")

Previous Month Revenue =
CALCULATE([Net Revenue], DATEADD('Date'[Date], -1, MONTH))

Month-over-Month Growth % =
DIVIDE([Net Revenue] - [Previous Month Revenue], [Previous Month Revenue])
```

## One-page dashboard layout

1. KPI cards: Net Revenue, Completed Orders, Average Order Value, Purchasing Customers.
2. Line chart: Net Revenue by month.
3. Bar chart: Net Revenue by category.
4. Column chart: Revenue per customer by acquisition channel.
5. Matrix: customer segment, customers, revenue, average order value.
6. Slicers: date, city, category, acquisition channel.

## Completion checks

- Totals agree with `reports/executive_summary.json`.
- Every visual has a business-facing title.
- Tooltips show context, not duplicate labels.
- Screenshots and the `.pbix` file are added only after manual review.
