"""Deterministic Sample Superstore dataset generator for InsightFlow AI.

Generates:
1. data/superstore_historical.csv (2022-01-01 to 2024-12-31, ~2,400 orders)
2. data/superstore_new_batch.csv (2025-01-01 to 2025-06-30, ~600 orders with
   shifted category mix, Furniture discount margin compression, and anomalies)
3. data/superstore_sample.db (SQLite database with historical_orders & new_orders_2025)
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
import numpy as np
import pandas as pd

CATALOG = {
    "Technology": {
        "Phones": ("Cisco Smart IP Phone", "Samsung Galaxy Enterprise", "Polycom Conference Unit"),
        "Accessories": ("Logitech MX Master Dock", "Belkin USB-C Hub Pro", "SanDisk Extreme SSD 2TB"),
        "Machines": ("HP LaserJet Pro MFP", "Brother Enterprise Scanner", "Epson EcoTank Commercial"),
        "Copiers": ("Canon imageRUNNER Advance", "Xerox WorkCentre 6515"),
    },
    "Furniture": {
        "Chairs": ("Herman Miller Sayl Chair", "HON Ignition Ergonomic Chair", "Steelcase Series 1"),
        "Tables": ("Safco Conference Table 8ft", "Bretford Training Desk", "Bush Business L-Desk"),
        "Bookcases": ("Sauder Heritage Bookcase", "O'Sullivan 5-Shelf Unit"),
        "Furnishings": ("Eldon Executive Desk Pad", "Deflect-O Chair Mat Pro"),
    },
    "Office Supplies": {
        "Binders": ("Fellowes Heavy-Duty Binder", "Wilson Jones View Binder"),
        "Storage": ("Fellowes Bankers Box Pack", "Sterilite Modular File Crate"),
        "Paper": ("Xerox Multipurpose Paper Case", "Hammermill Laser Print Ream"),
        "Appliances": ("Keurig Commercial Brewer", "Fellowes Powershred 99Ci"),
    },
}

REGIONS = {
    "West": [("San Francisco", "California"), ("Seattle", "Washington"), ("Los Angeles", "California"), ("Denver", "Colorado")],
    "East": [("New York City", "New York"), ("Boston", "Massachusetts"), ("Philadelphia", "Pennsylvania"), ("Newark", "New Jersey")],
    "Central": [("Chicago", "Illinois"), ("Dallas", "Texas"), ("Houston", "Texas"), ("Minneapolis", "Minnesota")],
    "South": [("Atlanta", "Georgia"), ("Miami", "Florida"), ("Charlotte", "North Carolina"), ("Nashville", "Tennessee")],
}

SEGMENTS = ["Consumer", "Corporate", "Home Office"]
SHIP_MODES = ["Standard Class", "Second Class", "First Class", "Same Day"]

BASE_PRICE = {
    "Technology": (180.0, 950.0),
    "Furniture": (140.0, 780.0),
    "Office Supplies": (25.0, 210.0),
}

BASE_MARGIN = {
    "Technology": 0.21,
    "Furniture": 0.11,
    "Office Supplies": 0.18,
}


def _generate_orders(
    rng: np.random.Generator,
    n_rows: int,
    start_date: str,
    end_date: str,
    id_prefix: str,
    is_new_batch: bool = False,
) -> pd.DataFrame:
    start_ts = pd.Timestamp(start_date)
    end_ts = pd.Timestamp(end_date)
    total_days = (end_ts - start_ts).days

    categories = list(CATALOG.keys())
    cat_weights = [0.38, 0.27, 0.35] if is_new_batch else [0.30, 0.30, 0.40]
    regions = list(REGIONS.keys())
    reg_weights = [0.33, 0.30, 0.21, 0.16] if is_new_batch else [0.29, 0.28, 0.24, 0.19]

    customer_pool = [
        (f"CUST-{1000 + i}", f"Customer {1000 + i}")
        for i in range(1, 220)
    ]

    rows = []
    for idx in range(n_rows):
        day_offset = int(rng.integers(0, total_days + 1))
        order_date = start_ts + pd.Timedelta(days=day_offset)

        # Seasonal Q4 boost in Nov/Dec
        seasonal_mult = 1.22 if order_date.month in (11, 12) else (1.12 if is_new_batch else 1.0)

        ship_mode = rng.choice(SHIP_MODES, p=[0.55, 0.22, 0.16, 0.07])
        ship_days = {"Same Day": 0, "First Class": 2, "Second Class": 3, "Standard Class": 5}[ship_mode]
        ship_date = order_date + pd.Timedelta(days=int(ship_days))

        cust_id, cust_name = customer_pool[int(rng.integers(0, len(customer_pool)))]
        segment = rng.choice(SEGMENTS, p=[0.48, 0.33, 0.19])
        region = rng.choice(regions, p=reg_weights)
        city, state = REGIONS[region][int(rng.integers(0, len(REGIONS[region])))]

        category = rng.choice(categories, p=cat_weights)
        sub_cats = list(CATALOG[category].keys())
        sub_cat = rng.choice(sub_cats)
        product_name = rng.choice(CATALOG[category][sub_cat])

        qty = int(rng.integers(1, 9))
        low_p, high_p = BASE_PRICE[category]
        unit_price = float(rng.uniform(low_p, high_p))

        # New batch shows Furniture promo pressure & Tech premiumization
        if is_new_batch and category == "Furniture":
            discount = float(rng.choice([0.10, 0.20, 0.30, 0.40], p=[0.20, 0.30, 0.30, 0.20]))
        else:
            discount = float(rng.choice([0.0, 0.0, 0.10, 0.15, 0.20, 0.30], p=[0.42, 0.18, 0.15, 0.10, 0.10, 0.05]))

        tech_growth = 1.18 if (is_new_batch and category == "Technology") else 1.0
        gross_sales = unit_price * qty * seasonal_mult * tech_growth
        sales = round(gross_sales * (1.0 - discount), 2)

        # Profit erodes sharply above 20% discount
        base_m = BASE_MARGIN[category]
        effective_margin = base_m - (discount * 0.85) + float(rng.normal(0.0, 0.035))
        profit = round(sales * effective_margin, 2)

        rows.append(
            {
                "Order ID": f"{id_prefix}-{order_date.year}-{10000 + idx}",
                "Order Date": order_date.strftime("%Y-%m-%d"),
                "Ship Date": ship_date.strftime("%Y-%m-%d"),
                "Ship Mode": ship_mode,
                "Customer ID": cust_id,
                "Customer Name": cust_name,
                "Segment": segment,
                "City": city,
                "State": state,
                "Region": region,
                "Category": category,
                "Sub-Category": sub_cat,
                "Product Name": product_name,
                "Sales": sales,
                "Quantity": qty,
                "Discount": discount,
                "Profit": profit,
            }
        )

    df = pd.DataFrame(rows)

    # Inject realistic anomalies in new batch so Agent 5 & 6 clearly detect them
    if is_new_batch and len(df) >= 20:
        anomaly_indices = [12, 85, 190, 340, 480]
        # 2 high-value enterprise Tech spikes
        for a_idx in anomaly_indices[:2]:
            df.loc[a_idx, "Category"] = "Technology"
            df.loc[a_idx, "Sub-Category"] = "Copiers"
            df.loc[a_idx, "Sales"] = round(float(df.loc[a_idx, "Sales"]) * 5.8, 2)
            df.loc[a_idx, "Profit"] = round(float(df.loc[a_idx, "Sales"]) * 0.28, 2)
        # 3 heavy-discount Furniture loss outliers
        for a_idx in anomaly_indices[2:]:
            df.loc[a_idx, "Category"] = "Furniture"
            df.loc[a_idx, "Sub-Category"] = "Tables"
            df.loc[a_idx, "Discount"] = 0.50
            df.loc[a_idx, "Sales"] = 3650.00
            df.loc[a_idx, "Profit"] = -1480.00

    # Inject minor realistic data issues (duplicates & missing values) for Agent 2 cleaning demo
    dup_rows = df.iloc[:5].copy()
    df = pd.concat([df, dup_rows], ignore_index=True)
    if len(df) > 30:
        df.loc[7, "Region"] = None
        df.loc[19, "Discount"] = np.nan

    return df.sort_values("Order Date").reset_index(drop=True)


def generate_all(output_dir: Path | None = None) -> tuple[Path, Path, Path]:
    """Create historical CSV, new batch CSV, and SQLite sample DB."""
    data_dir = output_dir or Path(__file__).resolve().parent
    data_dir.mkdir(parents=True, exist_ok=True)

    rng = np.random.default_rng(42)
    historical_df = _generate_orders(
        rng=rng,
        n_rows=2400,
        start_date="2022-01-01",
        end_date="2024-12-31",
        id_prefix="US-HIST",
        is_new_batch=False,
    )
    new_batch_df = _generate_orders(
        rng=rng,
        n_rows=600,
        start_date="2025-01-01",
        end_date="2025-06-30",
        id_prefix="US-NEW",
        is_new_batch=True,
    )

    hist_path = data_dir / "superstore_historical.csv"
    new_path = data_dir / "superstore_new_batch.csv"
    db_path = data_dir / "superstore_sample.db"

    historical_df.to_csv(hist_path, index=False)
    new_batch_df.to_csv(new_path, index=False)

    with sqlite3.connect(db_path) as conn:
        historical_df.to_sql("historical_orders", conn, if_exists="replace", index=False)
        new_batch_df.to_sql("new_orders_2025", conn, if_exists="replace", index=False)

    return hist_path, new_path, db_path


if __name__ == "__main__":
    h, n, d = generate_all()
    print(f"Generated:\n- {h}\n- {n}\n- {d}")
