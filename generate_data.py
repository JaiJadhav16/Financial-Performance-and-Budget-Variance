"""Create the synthetic budget vs actual dataset in data/raw.csv.

Each row is one account (Revenue, COGS or Opex) for one business unit in one month of 2025.
The random seed keeps the data the same every time the script runs.
"""
from pathlib import Path

import numpy as np
import pandas as pd

SEED = 202607
UNITS = ["Consumer", "Business", "Enterprise"]
ACCOUNTS = {"Revenue": 150000, "COGS": 80000, "Opex": 42000}  # typical monthly budget per unit

rng = np.random.default_rng(SEED)
rows = []
for month in pd.date_range("2025-01-01", "2025-12-01", freq="MS"):
    for unit in UNITS:
        for account, base in ACCOUNTS.items():
            budget = round(base * rng.uniform(0.85, 1.15), 2)
            actual = round(budget * rng.uniform(0.85, 1.2), 2)
            rows.append([month.date(), unit, account, budget, actual])

df = pd.DataFrame(rows, columns=["date", "business_unit", "account", "budget", "actual"])

if __name__ == "__main__":
    out = Path(__file__).resolve().parent / "data" / "raw.csv"
    df.to_csv(out, index=False)
    print("Generated", len(df), "rows in", out)
