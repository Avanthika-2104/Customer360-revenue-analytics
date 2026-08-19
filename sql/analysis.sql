-- QUERY: monthly_revenue
WITH monthly AS (
    SELECT
        strftime('%Y-%m', order_date) AS month,
        ROUND(SUM(net_revenue), 2) AS revenue,
        COUNT(DISTINCT order_id) AS completed_orders,
        COUNT(DISTINCT customer_id) AS purchasing_customers
    FROM orders
    WHERE status = 'Completed'
    GROUP BY strftime('%Y-%m', order_date)
), compared AS (
    SELECT
        month,
        revenue,
        completed_orders,
        purchasing_customers,
        LAG(revenue) OVER (ORDER BY month) AS prior_month_revenue
    FROM monthly
)
SELECT
    month,
    revenue,
    completed_orders,
    purchasing_customers,
    prior_month_revenue,
    ROUND(100.0 * (revenue - prior_month_revenue) / NULLIF(prior_month_revenue, 0), 2) AS growth_pct
FROM compared
ORDER BY month;

-- QUERY: category_performance
WITH category_sales AS (
    SELECT
        p.category,
        ROUND(SUM(o.net_revenue), 2) AS revenue,
        COUNT(DISTINCT o.order_id) AS completed_orders,
        SUM(o.quantity) AS units_sold
    FROM orders o
    JOIN products p ON p.product_id = o.product_id
    WHERE o.status = 'Completed'
    GROUP BY p.category
)
SELECT
    category,
    revenue,
    completed_orders,
    units_sold,
    ROUND(100.0 * revenue / SUM(revenue) OVER (), 2) AS revenue_share_pct
FROM category_sales
ORDER BY revenue DESC;

-- QUERY: customer_metrics
SELECT
    c.customer_id,
    CAST(julianday('2025-12-31') - julianday(MAX(o.order_date)) AS INTEGER) AS recency_days,
    COUNT(DISTINCT o.order_id) AS completed_orders,
    ROUND(SUM(o.net_revenue), 2) AS lifetime_revenue,
    ROUND(AVG(o.net_revenue), 2) AS average_order_value
FROM customers c
JOIN orders o ON o.customer_id = c.customer_id
WHERE o.status = 'Completed'
GROUP BY c.customer_id
ORDER BY lifetime_revenue DESC;
