"""Pure display aggregation for supplied customer history; never invents months."""
from __future__ import annotations

import pandas as pd

MONTHLY_COLUMNS = ["month", "spend_rub"]
CATEGORY_COLUMNS = ["category_id", "category_name", "spend_rub"]
SERIES_COLUMNS = ["month", "category_id", "category_name", "spend_rub"]


def history_summary(rows: list[dict]) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return observed-month totals and category totals ordered by spending."""
    if not rows:
        return pd.DataFrame(columns=MONTHLY_COLUMNS), pd.DataFrame(columns=CATEGORY_COLUMNS)
    frame = pd.DataFrame(rows)[SERIES_COLUMNS].copy()
    monthly = frame.groupby("month", as_index=False)["spend_rub"].sum().sort_values("month").reset_index(drop=True)
    categories = (frame.groupby(["category_id", "category_name"], as_index=False)["spend_rub"].sum()
                  .sort_values(["spend_rub", "category_id"], ascending=[False, True]).reset_index(drop=True))
    return monthly, categories


def category_history(rows: list[dict], selected_ids: list[int]) -> pd.DataFrame:
    """Limit comparison to three distinct requested categories without filling gaps."""
    if not rows or not selected_ids:
        return pd.DataFrame(columns=SERIES_COLUMNS)
    selected = list(dict.fromkeys(selected_ids))[:3]
    frame = pd.DataFrame(rows)[SERIES_COLUMNS].copy()
    frame = frame.loc[frame["category_id"].isin(selected)]
    return (frame.groupby(["month", "category_id", "category_name"], as_index=False)["spend_rub"].sum()
            .sort_values(["month", "category_id"]).reset_index(drop=True))
