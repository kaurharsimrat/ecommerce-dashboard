"""Sample (synthetic) e-commerce data banata hai, jaan-boojh kar thoda 'ganda' data ke saath."""
import random
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

OUT = Path(__file__).parent / "data" / "sales.csv"

# category: [(product, selling price, cost as fraction of price)]
CATALOG = {
    "Electronics": [("Wireless Earbuds", 2499, .68), ("Smart Watch", 3999, .70), ("Bluetooth Speaker", 1799, .66), ("Power Bank", 1299, .72)],
    "Fashion": [("Men's Sneakers", 2199, .55), ("Women's Kurti", 899, .48), ("Denim Jacket", 1899, .52), ("Cotton T-Shirt", 499, .45)],
    "Home & Kitchen": [("Mixer Grinder", 3299, .72), ("Non-stick Cookware Set", 2199, .62), ("LED Desk Lamp", 799, .55), ("Bedsheet Set", 999, .50)],
    "Beauty": [("Face Serum", 599, .38), ("Hair Dryer", 1499, .64), ("Perfume", 1199, .42)],
    "Books": [("Python Programming Book", 649, .60), ("Self-Help Bestseller", 399, .58), ("Exam Prep Guide", 549, .62)],
    "Sports": [("Yoga Mat", 699, .46), ("Cricket Bat", 1999, .65), ("Dumbbell Set", 2499, .70)],
}
CATEGORY_WEIGHT = [28, 25, 18, 12, 8, 9]
REGIONS = ["North", "South", "East", "West", "Central"]
PAYMENTS = ["UPI", "Credit Card", "Debit Card", "Cash on Delivery", "Net Banking"]


def main(orders: int = 6000, seed: int = 42) -> None:
    rng = random.Random(seed)
    start, end = date(2024, 1, 1), date(2025, 12, 31)
    days = [start + timedelta(i) for i in range((end - start).days + 1)]
    # festive season (Oct-Nov) aur year-on-year growth
    month_boost = {1: 1.0, 2: .9, 3: .95, 4: .95, 5: 1.0, 6: .9, 7: 1.05, 8: 1.15, 9: 1.1, 10: 1.6, 11: 1.5, 12: 1.25}
    weights = [month_boost[d.month] * (1.25 if d.year == 2025 else 1.0) for d in days]
    order_days = sorted(rng.choices(days, weights=weights, k=orders))

    rows = []
    for n, day in enumerate(order_days, start=1):
        region = rng.choices(REGIONS, weights=[28, 25, 14, 24, 9])[0]
        payment = rng.choices(PAYMENTS, weights=[45, 18, 14, 18, 5])[0]
        status = rng.choices(["Delivered", "Returned", "Cancelled"], weights=[88, 7, 5])[0]
        used = set()
        for _ in range(rng.choices([1, 2, 3], weights=[72, 21, 7])[0]):
            category = rng.choices(list(CATALOG), weights=CATEGORY_WEIGHT)[0]
            product, price, cost = rng.choice(CATALOG[category])
            if product in used:
                continue
            used.add(product)
            discount = rng.choices([0, .05, .10, .15, .25], weights=[35, 20, 25, 13, 7])[0]
            rows.append({
                "order_id": f"ORD{n:05d}", "order_date": day.isoformat(), "region": region,
                "payment_method": payment, "status": status, "category": category, "product": product,
                "quantity": rng.choices([1, 2, 3, 4], weights=[70, 19, 8, 3])[0],
                "unit_price": price, "unit_cost": round(price * cost, 2), "discount": discount,
            })

    df = pd.DataFrame(rows)
    # Real data jaisi problems, taaki cleaning step ka kaam dikhe
    df.loc[df.sample(60, random_state=1).index, "region"] = None
    idx = df.sample(80, random_state=2).index
    df.loc[idx, "category"] = df.loc[idx, "category"].str.upper() + "  "
    df.loc[df.sample(25, random_state=3).index, "quantity"] = -1
    df = pd.concat([df, df.sample(90, random_state=4)])  # duplicate rows

    OUT.parent.mkdir(exist_ok=True)
    df.to_csv(OUT, index=False)
    print(f"{len(df)} rows -> {OUT}")


if __name__ == "__main__":
    main()
