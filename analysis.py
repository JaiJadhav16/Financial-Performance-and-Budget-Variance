# %% [markdown]
# # Financial Performance and Budget Variance
#
# **Business question:** Why did operating profit miss the budget?
#
# This analysis compares budget vs actual for revenue, cost of goods sold (COGS) and operating
# expenses (Opex) across three business units (Consumer, Business, Enterprise) for every month of 2025.
#
# Run this file from the project folder: `python analysis.py`
# The notebook `analysis.ipynb` contains the same code with saved outputs.

# %%
from pathlib import Path
import base64
import html
import json
import sqlite3

import matplotlib
matplotlib.use("Agg")  # save charts to files without needing a screen
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

BASE = Path(__file__).resolve().parent if "__file__" in globals() else Path.cwd()
DATA = BASE / "data" / "raw.csv"
OUT = BASE / "outputs"
OUT.mkdir(exist_ok=True)
assert DATA.exists(), "Run this from the project folder (data/raw.csv not found)"

pd.set_option("display.width", 120)
pd.set_option("display.max_columns", 20)
plt.rcParams.update({"figure.dpi": 120, "axes.spines.top": False, "axes.spines.right": False})

GOOD, BAD, NEUTRAL = "#3a9d7a", "#c2554b", "#1f6f8b"
ACCOUNT_COLORS = {"Revenue": "#1f6f8b", "COGS": "#e0a23b", "Opex": "#8a6fb0"}

df = pd.read_csv(DATA, parse_dates=["date"])
print("Rows and columns:", df.shape)
print(df.head().to_string(index=False))

# %% [markdown]
# ## 1. Data quality checks
# Check data types, missing values and duplicates, and confirm every business unit has all
# three accounts for all 12 months.

# %%
quality = pd.DataFrame({
    "dtype": df.dtypes.astype(str),
    "missing": df.isna().sum(),
    "unique_values": df.nunique(),
})
print(quality.to_string())
quality.to_csv(OUT / "data_quality.csv")

duplicate_keys = df.duplicated(["date", "business_unit", "account"]).sum()
print("\nExact duplicate rows:", df.duplicated().sum())
print("Duplicate month + unit + account rows:", duplicate_keys)

assert df.isna().sum().sum() == 0, "Unexpected missing values"
assert duplicate_keys == 0, "Each unit should have one row per account per month"
assert set(df.account) == {"Revenue", "COGS", "Opex"}, "Unexpected account names"
assert len(df) == df.date.nunique() * df.business_unit.nunique() * df.account.nunique(), "Missing month/unit/account rows"
assert (df[["budget", "actual"]] > 0).all().all(), "Budget and actual should be positive"
print("All data quality checks passed.")

# %% [markdown]
# ## 2. Variance by account
# - **Operating profit** = Revenue - COGS - Opex
# - **Favorable variance** is positive when the result is good for profit:
#   revenue **above** budget, or a cost **below** budget.
#
# With this sign rule, the favorable variances of all accounts add up exactly to the profit variance.

# %%
df["profit_sign"] = np.where(df.account == "Revenue", 1, -1)
df["favorable_variance"] = (df.actual - df.budget) * df.profit_sign

by_account = df.groupby("account")[["budget", "actual", "favorable_variance"]].sum().loc[["Revenue", "COGS", "Opex"]]
by_account["change_vs_budget_pct"] = 100 * (by_account.actual / by_account.budget - 1)
by_account = by_account.round(2)
print(by_account.to_string())

budget_profit = float((df.budget * df.profit_sign).sum())
actual_profit = float((df.actual * df.profit_sign).sum())
profit_variance = actual_profit - budget_profit
assert np.isclose(profit_variance, df.favorable_variance.sum()), "Bridge does not reconcile"

revenue = by_account.loc["Revenue"]
metrics = {
    "Budget operating profit (USD)": round(budget_profit, 2),
    "Actual operating profit (USD)": round(actual_profit, 2),
    "Profit variance (USD)": round(profit_variance, 2),
    "Profit variance (%)": round(100 * profit_variance / budget_profit, 2),
    "Budget operating margin (%)": round(100 * budget_profit / revenue.budget, 2),
    "Actual operating margin (%)": round(100 * actual_profit / revenue.actual, 2),
}
print()
for name, value in metrics.items():
    print(f"{name}: {value:,.2f}")

by_account.to_csv(OUT / "summary.csv")
(OUT / "metrics.json").write_text(json.dumps(metrics, indent=2))
df.to_csv(OUT / "analysis_ready.csv", index=False)

# %% [markdown]
# ## 3. Variance by business unit

# %%
by_unit = df.pivot_table(index="business_unit", columns="account", values="favorable_variance", aggfunc="sum")[["Revenue", "COGS", "Opex"]]
by_unit.columns.name = None
by_unit["profit_variance"] = by_unit.sum(axis=1)
unit_profit = df.assign(bp=df.budget * df.profit_sign, ap=df.actual * df.profit_sign).groupby("business_unit")[["bp", "ap"]].sum()
by_unit["budget_profit"] = unit_profit.bp
by_unit["actual_profit"] = unit_profit.ap
by_unit["variance_pct"] = 100 * by_unit.profit_variance / by_unit.budget_profit
by_unit = by_unit.sort_values("profit_variance").round(2)
assert np.isclose(by_unit.profit_variance.sum(), profit_variance)
print(by_unit.to_string())
by_unit.to_csv(OUT / "detail.csv")

# %% [markdown]
# ## 4. Monthly profit, budget vs actual

# %%
monthly = df.assign(bp=df.budget * df.profit_sign, ap=df.actual * df.profit_sign)
monthly = monthly.groupby(monthly.date.dt.strftime("%Y-%m"))[["bp", "ap"]].sum()
monthly.columns = ["budget_profit", "actual_profit"]
monthly["profit_variance"] = monthly.actual_profit - monthly.budget_profit
monthly.index.name = "month"
monthly = monthly.round(2)
print(monthly.to_string())
monthly.to_csv(OUT / "monthly.csv")
months_below = int((monthly.profit_variance < 0).sum())
worst_month = monthly.profit_variance.idxmin()
print(f"\nMonths below budget: {months_below} of {len(monthly)}. Worst month: {worst_month}.")

# %% [markdown]
# ## 5. SQL cross-check
# Load the clean data into SQLite, run `analysis.sql`, and confirm SQL and Python give the same numbers.

# %%
queries = [q.strip() for q in (BASE / "analysis.sql").read_text().split(";") if "SELECT" in q.upper()]
with sqlite3.connect(":memory:") as conn:
    df.assign(date=df.date.dt.strftime("%Y-%m-%d")).to_sql("facts", conn, index=False)
    sql_account, sql_unit, sql_month = [pd.read_sql_query(q, conn) for q in queries]

print("Query 1: Budget vs actual by account\n", sql_account.to_string(index=False), sep="")
print("\nQuery 2: Profit by business unit\n", sql_unit.to_string(index=False), sep="")
print("\nQuery 3: Monthly profit\n", sql_month.to_string(index=False), sep="")
sql_account.to_csv(OUT / "sql_results.csv", index=False)

chk = sql_account.set_index("account").join(by_account, lsuffix="_sql", rsuffix="_python")
for col in ["budget", "actual", "favorable_variance", "change_vs_budget_pct"]:
    assert np.allclose(chk[col + "_sql"], chk[col + "_python"], atol=0.01), f"Mismatch in {col}"
chk = sql_unit.set_index("business_unit").join(by_unit, lsuffix="_sql", rsuffix="_python")
for col in ["budget_profit", "actual_profit", "profit_variance"]:
    assert np.allclose(chk[col + "_sql"], chk[col + "_python"], atol=0.01), f"Mismatch in {col}"
assert np.allclose(sql_month.set_index("month").profit_variance, monthly.profit_variance, atol=0.01)
print("\nSQL and Python results match for accounts, business units and months.")

# %% [markdown]
# ## 6. Charts

# %%
def k(v):
    return f"{'+' if v > 0 else '-'}${abs(v) / 1000:,.1f}k"

# Chart 1: profit bridge (waterfall) from budget to actual
steps = [("Budget profit", budget_profit, "total")] + \
        [(f"{acc}\nvariance", by_account.loc[acc, "favorable_variance"], "step") for acc in ["Revenue", "COGS", "Opex"]] + \
        [("Actual profit", actual_profit, "total")]
fig, ax = plt.subplots(figsize=(9, 4.8))
running = 0
for i, (label, value, kind) in enumerate(steps):
    if kind == "total":
        ax.bar(i, value, color=NEUTRAL)
        ax.text(i, value + 8000, f"${value / 1000:,.0f}k", ha="center", fontsize=9)
        running = value
    else:
        bottom = running if value >= 0 else running + value
        ax.bar(i, abs(value), bottom=bottom, color=GOOD if value >= 0 else BAD)
        ax.text(i, running + max(value, 0) + 8000, k(value), ha="center", fontsize=9)
        running += value
ax.set_xticks(range(len(steps)), [s[0] for s in steps])
low = min(budget_profit, actual_profit) * 0.85
ax.set_ylim(low, budget_profit + by_account.loc["Revenue", "favorable_variance"] + 60000)
ax.set_ylabel("Operating profit (axis does not start at $0)", fontsize=8, color="#555")
ax.yaxis.set_major_formatter(lambda v, _: f"${v / 1000:,.0f}k")
ax.set_title("Profit bridge: budget to actual, 2025", loc="left", fontweight="bold")
fig.tight_layout()
fig.savefig(OUT / "overview.png", bbox_inches="tight")
plt.close(fig)

# Chart 2: variance by business unit and account
fig, ax = plt.subplots(figsize=(9, 4.6))
units = list(by_unit.index)
x = np.arange(len(units))
for j, acc in enumerate(["Revenue", "COGS", "Opex"]):
    ax.bar(x + (j - 1) * 0.26, by_unit[acc], 0.26, label=f"{acc} variance", color=ACCOUNT_COLORS[acc])
ax.scatter(x, by_unit.profit_variance, color="black", zorder=3, label="Total profit variance", marker="D", s=28)
for xi, v in zip(x, by_unit.profit_variance):
    ax.annotate(k(v), (xi, v), textcoords="offset points", xytext=(0, -16 if v < 0 else 9), ha="center", fontsize=8,
                fontweight="bold", bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none", alpha=0.85))
ax.axhline(0, color="#555", linewidth=0.8)
ax.set_xticks(x, units)
ax.yaxis.set_major_formatter(lambda v, _: f"${v / 1000:,.0f}k")
ax.set_ylabel("Favorable variance")
ax.set_title("Variance by business unit (positive = good for profit)", loc="left", fontweight="bold")
ax.legend(frameon=False, fontsize=8, ncol=2)
fig.tight_layout()
fig.savefig(OUT / "detail.png", bbox_inches="tight")
plt.close(fig)

# Chart 3: monthly profit vs budget
fig, ax = plt.subplots(figsize=(9, 4.6))
months = [pd.Timestamp(m + "-01").strftime("%b") for m in monthly.index]
ax.bar(months, monthly.actual_profit, color=[GOOD if v >= 0 else BAD for v in monthly.profit_variance], label="Actual profit")
ax.plot(months, monthly.budget_profit, color="#172c3b", marker="o", markersize=4, label="Budget profit")
ax.axhline(0, color="#555", linewidth=0.8)
ax.yaxis.set_major_formatter(lambda v, _: f"${v / 1000:,.0f}k")
ax.set_title("Monthly operating profit vs budget", loc="left", fontweight="bold")
from matplotlib.patches import Patch
from matplotlib.lines import Line2D
ax.legend(handles=[Patch(color=GOOD, label="Actual profit (above budget)"), Patch(color=BAD, label="Actual profit (below budget)"),
                   Line2D([], [], color="#172c3b", marker="o", markersize=4, label="Budget profit")], frameon=False, fontsize=8)
fig.tight_layout()
fig.savefig(OUT / "monthly.png", bbox_inches="tight")
plt.close(fig)
print("Saved charts: overview.png, detail.png, monthly.png")

# %% [markdown]
# ## 7. Key insights and recommendation

# %%
rev, cogs, opex = (by_account.loc[a] for a in ["Revenue", "COGS", "Opex"])
worst_unit, best_unit = by_unit.index[0], by_unit.index[-1]
w = by_unit.loc[worst_unit]
insights = [
    f"Operating profit missed budget by ${abs(profit_variance):,.0f} ({metrics['Profit variance (%)']:.1f}%): "
    f"${actual_profit:,.0f} actual vs ${budget_profit:,.0f} planned.",
    f"Revenue was not the problem. It beat budget by ${rev.favorable_variance:,.0f} ({100 * (rev.actual / rev.budget - 1):+.1f}%), "
    f"but COGS ({100 * (cogs.actual / cogs.budget - 1):+.1f}%) and Opex ({100 * (opex.actual / opex.budget - 1):+.1f}%) grew faster, "
    f"adding ${-(cogs.favorable_variance + opex.favorable_variance):,.0f} of extra cost.",
    f"Operating margin fell from {metrics['Budget operating margin (%)']:.1f}% planned to {metrics['Actual operating margin (%)']:.1f}% actual.",
    f"The {worst_unit} unit caused most of the miss ({k(w.profit_variance)}, {w.variance_pct:.1f}% vs its budget): "
    f"its revenue rose only {k(w.Revenue)} while its costs rose {k(-(w.COGS + w.Opex))}. "
    f"{best_unit} was the only unit above budget ({k(by_unit.loc[best_unit, 'profit_variance'])}).",
    f"Profit was below budget in {months_below} of 12 months. The worst month was "
    f"{pd.Timestamp(worst_month + '-01').strftime('%B')} ({k(monthly.loc[worst_month, 'profit_variance'])}), "
    f"when actual profit was {k(monthly.loc[worst_month, 'actual_profit'])}"
    + (" (a small loss)." if monthly.loc[worst_month, "actual_profit"] < 0 else "."),
]
recommendation = (
    f"Focus on cost control rather than sales. Start with the {worst_unit} unit's COGS and Opex, and review "
    f"{pd.Timestamp(worst_month + '-01').strftime('%B')} line by line against the general ledger to find what drove the overspend "
    "before changing next year's budget."
)
for i, t in enumerate(insights, 1):
    print(f"{i}. {t}")
print("\nRecommendation:", recommendation)
(OUT / "recommendation.txt").write_text("\n".join(insights) + "\n\nRecommendation: " + recommendation + "\n")

# %% [markdown]
# ## 8. Offline HTML dashboard
# A single file that opens in any browser, with no internet connection needed.

# %%
def img(name):
    return base64.b64encode((OUT / name).read_bytes()).decode()

cards_data = [
    ("Budget profit", f"${budget_profit:,.0f}"),
    ("Actual profit", f"${actual_profit:,.0f}"),
    ("Profit variance", f"-${abs(profit_variance):,.0f}" if profit_variance < 0 else f"+${profit_variance:,.0f}"),
    ("Operating margin", f"{metrics['Actual operating margin (%)']:.1f}% <small>vs {metrics['Budget operating margin (%)']:.1f}% plan</small>"),
]
cards = "".join(f"<article><span>{a}</span><strong>{b}</strong></article>" for a, b in cards_data)
acc_table = by_account.rename(columns={"budget": "Budget ($)", "actual": "Actual ($)", "favorable_variance": "Favorable variance ($)",
                                       "change_vs_budget_pct": "Change vs budget (%)"}).rename_axis("Account").reset_index()
unit_table = by_unit[["budget_profit", "actual_profit", "profit_variance", "variance_pct"]].rename(
    columns={"budget_profit": "Budget profit ($)", "actual_profit": "Actual profit ($)", "profit_variance": "Variance ($)",
             "variance_pct": "Variance (%)"}).rename_axis("Business unit").reset_index()
fmt = lambda v: f"{v:,.2f}"
insight_items = "".join(f"<li>{html.escape(t)}</li>" for t in insights)

page = f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>Financial Performance and Budget Variance</title>
<style>
body{{font:16px/1.5 system-ui,sans-serif;margin:0;background:#f3f5f7;color:#172c3b}}
main{{max-width:1100px;margin:auto;padding:32px 16px}}
header{{border-bottom:3px solid #1f6f8b;margin-bottom:24px}}
.cards{{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:14px}}
article{{background:#fff;padding:16px;border:1px solid #d7e0e5;border-radius:8px}}
article span{{color:#51616c;font-size:14px}} strong{{display:block;font-size:26px;margin-top:6px}}
strong small{{font-size:13px;color:#51616c;font-weight:400}}
section{{background:#fff;border:1px solid #d7e0e5;border-radius:8px;padding:20px;margin-top:20px}}
img{{max-width:100%;height:auto}}
table{{border-collapse:collapse;width:100%;font-size:14px}} td,th{{padding:10px;text-align:right;border-bottom:1px solid #d7e0e5}}
th:first-child,td:first-child{{text-align:left}} .scroll{{overflow-x:auto}}
.note{{color:#51616c;font-size:14px}}
</style></head><body><main>
<header><h1>Financial Performance and Budget Variance</h1>
<p>Why did operating profit miss the budget? &middot; Synthetic dataset, 2025</p></header>
<div class="cards">{cards}</div>
<section><h2>Key insights</h2><ol>{insight_items}</ol>
<p><b>Recommendation:</b> {html.escape(recommendation)}</p></section>
<section><img alt="Profit bridge from budget to actual" src="data:image/png;base64,{img('overview.png')}"></section>
<section><img alt="Variance by business unit" src="data:image/png;base64,{img('detail.png')}"></section>
<section><img alt="Monthly profit vs budget" src="data:image/png;base64,{img('monthly.png')}"></section>
<section><h2>Budget vs actual by account</h2><div class="scroll">{acc_table.to_html(index=False, border=0, float_format=fmt)}</div></section>
<section><h2>Profit by business unit</h2><div class="scroll">{unit_table.to_html(index=False, border=0, float_format=fmt)}</div></section>
<p class="note">Limitations: this is a management-accounting view of operating profit only. It excludes tax, interest,
accrual timing and currency effects, and the data is synthetic.</p>
<p class="note">Created by Jai Jadhav &middot; github.com/JaiJadhav16</p>
</main></body></html>"""
(OUT / "dashboard.html").write_text(page)
print("Saved outputs/dashboard.html")
