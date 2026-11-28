"""Placeholder data for the dashboard, shaped exactly like the backend output contract.

Run:  python dashboard/make_dummy_data.py
When the backend delivers real files with the same columns, just overwrite data/dashboard/*.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

OUT = Path(__file__).resolve().parent.parent / "data" / "dashboard"

RATES = [1, 2, 3, 5, 7, 10]
MONTHS = ["2025-10", "2025-11", "2025-12"]
HISTORY_MONTHS = [f"2025-{m:02d}" for m in range(1, 10)]

# category_id -> (name, m_c = bank revenue per 1 ruble of turnover)
CATEGORIES = {
    1: ("Groceries", 0.020), 2: ("Restaurants", 0.035), 3: ("Transport", 0.015),
    4: ("Pharmacy", 0.030), 5: ("Clothing", 0.045), 6: ("Electronics", 0.025),
    7: ("Travel", 0.040), 8: ("Fuel", 0.012), 9: ("Entertainment", 0.050), 10: ("Pets", 0.038),
}
SEGMENTS = ["Daily essentials", "Weekend spenders", "Online shoppers", "Big-ticket travellers", "Low activity"]
CITIES = ["Moscow", "Saint Petersburg", "Nizhny Novgorod", "Kazan", "Novosibirsk", "Yekaterinburg", "Samara"]


def generate(seed: int = 42, n_users: int = 1535) -> None:
    rng = np.random.default_rng(seed)
    OUT.mkdir(parents=True, exist_ok=True)

    users = pd.DataFrame({
        "user_id": np.arange(1001, 1001 + n_users),
        "bank_segment": rng.choice(["mass", "affluent", "premium"], n_users, p=[0.65, 0.28, 0.07]),
        "age": rng.integers(18, 76, n_users),
        "home_city": rng.choice(CITIES, n_users),
        "segment": rng.choice(SEGMENTS, n_users, p=[0.28, 0.22, 0.2, 0.12, 0.18]),
    })
    users["income_rub_year"] = (rng.lognormal(13.1, 0.45, n_users) *
                                users["bank_segment"].map({"mass": 1, "affluent": 1.8, "premium": 3.5})).round(-3)

    cat_ids = np.array(list(CATEGORIES))
    scale = users["bank_segment"].map({"mass": 1.0, "affluent": 1.7, "premium": 2.6}).to_numpy()

    # client x category monthly base (avg monthly spend in 2024) for 4 favourite categories each
    fav = {}
    for i, uid in enumerate(users["user_id"]):
        cats = rng.choice(cat_ids, 4, replace=False)
        fav[uid] = {int(c): float(rng.lognormal(8.2, 0.6) * scale[i]) for c in cats}

    seg_zero_p = {"Low activity": 0.55, "Daily essentials": 0.15, "Weekend spenders": 0.2,
                  "Online shoppers": 0.2, "Big-ticket travellers": 0.3}
    seg_uplift = {"Daily essentials": 0.9, "Weekend spenders": 1.2, "Online shoppers": 1.4,
                  "Big-ticket travellers": 1.0, "Low activity": 0.5}

    rows = []
    for _, u in users.iterrows():
        for month in MONTHS:
            pz = seg_zero_p[u["segment"]]
            n_off = rng.choice([0, 1, 2, 3], p=[pz, (1 - pz) * 0.35, (1 - pz) * 0.4, (1 - pz) * 0.25])
            if n_off == 0:
                continue
            ranked = sorted(fav[u["user_id"]], key=fav[u["user_id"]].get, reverse=True)
            for cat in ranked[:n_off]:
                rate = int(rng.choice(RATES, p=[0.1, 0.2, 0.25, 0.25, 0.12, 0.08]))
                base = fav[u["user_id"]][cat]
                m_c = CATEGORIES[cat][1]
                uplift = base * 0.045 * rate ** 0.8 * seg_uplift[u["segment"]] * rng.lognormal(0, 0.3)
                cost = base * rate / 100
                profit = m_c * (base + uplift) * 0.35 + uplift * 0.02 - cost * 0.55
                rows.append({
                    "user_id": u["user_id"], "month": month, "category_id": cat,
                    "category_name": CATEGORIES[cat][0], "rate_pct": rate, "segment": u["segment"],
                    "base_monthly_rub": round(base, 2), "expected_uplift_rub": round(uplift, 2),
                    "cost_rub": round(cost, 2), "expected_profit_rub": round(profit, 2),
                    "reason": (f"Spends about {base:,.0f} RUB/month in {CATEGORIES[cat][0]}; "
                               f"model expects +{uplift / base:.0%} spend at {rate}%, "
                               f"profit {profit:,.0f} RUB after {cost:,.0f} RUB reward."),
                })
    offers = pd.DataFrame(rows)

    hist = []
    for uid, cats in fav.items():
        for cat in sorted(cats, key=cats.get, reverse=True)[:3]:
            for m in HISTORY_MONTHS:
                hist.append((uid, m, cat, round(cats[cat] * rng.lognormal(0, 0.25), 2)))
    history = pd.DataFrame(hist, columns=["user_id", "month", "category_id", "spend_rub"])
    history["category_name"] = history["category_id"].map(lambda c: CATEGORIES[c][0])

    base_total = float(sum(sum(c.values()) for c in fav.values()) * 3)
    budget = base_total * 0.004
    # rescale so the placeholder plan lands at ~93% of the budget
    k = budget * 0.93 / offers["cost_rub"].sum()
    for col in ["cost_rub", "base_monthly_rub", "expected_uplift_rub", "expected_profit_rub"]:
        offers[col] = (offers[col] * k).round(2)

    x = np.linspace(0, 1, 21)
    qini = pd.DataFrame({"share_targeted": x, "Uplift model": x ** 0.55, "Segment average": x ** 0.8,
                         "Random": x})
    validation = pd.DataFrame({
        "method": ["Flat 5% on top category", "Segment average uplift", "S-learner (LightGBM)",
                   "T-learner (LightGBM)"],
        "simulated_profit_rub": [0.9e6, 1.6e6, 2.4e6, 2.9e6],
        "budget_used_pct": [100.0, 98.0, 95.0, 93.0],
        "roi": [0.18, 0.31, 0.46, 0.57],
        "notes": ["Baseline: ignores uplift", "Baseline: group level", "One model, rate as feature",
                  "Separate model per rate level"],
    })

    users.to_csv(OUT / "users.csv", index=False)
    offers.to_csv(OUT / "offers.csv", index=False)
    history.to_csv(OUT / "history.csv", index=False)
    qini.to_csv(OUT / "qini.csv", index=False)
    validation.to_csv(OUT / "validation.csv", index=False)
    (OUT / "meta.json").write_text(json.dumps({"budget_total_rub": round(budget, 2),
                                               "base_rub": round(base_total, 2)}))
    print(f"Wrote placeholder data to {OUT} ({len(offers):,} offer rows)")


if __name__ == "__main__":
    generate()
