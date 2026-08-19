"""Generate deterministic customer, product, and order data for revenue analytics."""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd


CITIES = ("Chennai", "Bengaluru", "Hyderabad", "Mumbai", "Pune", "Delhi")
CHANNELS = ("Organic", "Paid Search", "Referral", "Social", "Marketplace")
CATEGORY_CONFIG = {
    "Electronics": (850.0, 4200.0),
    "Home": (300.0, 1900.0),
    "Beauty": (180.0, 950.0),
    "Fitness": (350.0, 2300.0),
    "Books": (120.0, 650.0),
}


def generate_data(output_dir: Path, seed: int = 73, customers_count: int = 450, orders_count: int = 2600) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    rng = np.random.default_rng(seed)
    output_dir.mkdir(parents=True, exist_ok=True)

    customer_ids = [f"C{index:04d}" for index in range(1, customers_count + 1)]
    signup_offsets = rng.integers(0, 300, size=customers_count)
    customers = pd.DataFrame(
        {
            "customer_id": customer_ids,
            "signup_date": (pd.Timestamp("2025-01-01") + pd.to_timedelta(signup_offsets, unit="D")).strftime("%Y-%m-%d"),
            "city": rng.choice(CITIES, size=customers_count, p=[0.24, 0.20, 0.16, 0.15, 0.13, 0.12]),
            "acquisition_channel": rng.choice(CHANNELS, size=customers_count, p=[0.28, 0.22, 0.18, 0.17, 0.15]),
        }
    )

    product_rows: list[dict[str, object]] = []
    for category_index, (category, (low_price, high_price)) in enumerate(CATEGORY_CONFIG.items(), start=1):
        for item_index in range(1, 9):
            product_rows.append(
                {
                    "product_id": f"P{category_index}{item_index:02d}",
                    "product_name": f"{category} Item {item_index}",
                    "category": category,
                    "list_price": round(float(rng.uniform(low_price, high_price)), 2),
                }
            )
    products = pd.DataFrame(product_rows)

    customer_weights = rng.pareto(2.2, customers_count) + 0.25
    customer_weights = customer_weights / customer_weights.sum()
    chosen_customers = rng.choice(customer_ids, size=orders_count, p=customer_weights)
    signup_lookup = customers.set_index("customer_id")["signup_date"].map(pd.Timestamp)
    product_lookup = products.set_index("product_id")
    product_ids = products["product_id"].to_numpy()
    order_rows: list[dict[str, object]] = []

    for index, customer_id in enumerate(chosen_customers, start=1):
        signup = signup_lookup[customer_id]
        available_days = max((pd.Timestamp("2025-12-31") - signup).days, 1)
        order_date = signup + pd.Timedelta(days=int(rng.integers(0, available_days + 1)))
        product_id = str(rng.choice(product_ids))
        product = product_lookup.loc[product_id]
        quantity = int(rng.choice([1, 1, 1, 2, 2, 3]))
        discount_pct = float(rng.choice([0.0, 0.0, 0.05, 0.10, 0.15]))
        status = str(rng.choice(["Completed", "Returned", "Cancelled"], p=[0.91, 0.055, 0.035]))
        gross = float(product["list_price"]) * quantity
        net_revenue = gross * (1.0 - discount_pct) if status == "Completed" else 0.0
        order_rows.append(
            {
                "order_id": f"O{index:05d}",
                "order_date": order_date.date().isoformat(),
                "customer_id": customer_id,
                "product_id": product_id,
                "quantity": quantity,
                "discount_pct": discount_pct,
                "status": status,
                "net_revenue": round(net_revenue, 2),
            }
        )

    orders = pd.DataFrame(order_rows).sort_values("order_date").reset_index(drop=True)
    customers.to_csv(output_dir / "customers.csv", index=False)
    products.to_csv(output_dir / "products.csv", index=False)
    orders.to_csv(output_dir / "orders.csv", index=False)
    return customers, products, orders


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=Path("data"))
    parser.add_argument("--seed", type=int, default=73)
    args = parser.parse_args()
    customers, products, orders = generate_data(args.output_dir, seed=args.seed)
    print(f"Generated {len(customers):,} customers, {len(products):,} products, and {len(orders):,} orders")


if __name__ == "__main__":
    main()
