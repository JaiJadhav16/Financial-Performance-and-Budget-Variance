# Financial Performance and Budget Variance Analysis

Why did operating profit miss the budget, and where should finance look first?

I compared a full year of budget vs actual figures for revenue, cost of goods sold (COGS) and operating expenses (Opex) across three business units: Consumer, Business and Enterprise. I used Python for the analysis, SQL to cross-check the numbers, and built an offline HTML dashboard to present the results.

![Profit bridge from budget to actual](outputs/overview.png)

## Key results

| Metric | Value |
|---|---|
| Budget operating profit | $830,453 |
| Actual operating profit | $794,939 |
| Profit variance | -$35,514 (-4.3%) |
| Operating margin | 14.7% actual vs 15.8% budget |

### Budget vs actual by account

| Account | Budget | Actual | Change vs budget | Effect on profit |
|---|---|---|---|---|
| Revenue | $5,265,007 | $5,394,485 | +2.5% | +$129,479 |
| COGS | $2,917,849 | $3,027,466 | +3.8% | -$109,617 |
| Opex | $1,516,704 | $1,572,081 | +3.7% | -$55,376 |
| **Operating profit** | **$830,453** | **$794,939** | **-4.3%** | **-$35,514** |

### Profit by business unit

| Business unit | Budget profit | Actual profit | Variance | Variance % |
|---|---|---|---|---|
| Business | $282,097 | $247,836 | -$34,260 | -12.1% |
| Enterprise | $262,263 | $251,510 | -$10,752 | -4.1% |
| Consumer | $286,094 | $295,592 | +$9,498 | +3.3% |

## What I found

1. **Profit missed budget by $35,514 (-4.3%).**
2. **Revenue wasn't the problem, costs were.** Revenue beat budget by $129k (+2.5%), but COGS (+3.8%) and Opex (+3.7%) grew faster and added $165k of extra cost.
3. **Margin fell by about 1 percentage point**, from 15.8% planned to 14.7% actual.
4. **The Business unit caused most of the miss.** It came in $34.3k below budget (-12.1%), because its revenue rose only $15k while its costs rose $49k. Consumer was the only unit above budget.
5. **June was the worst month.** Profit was $91.8k below budget, and the company made a small loss that month. In total, 5 of 12 months came in below budget.

![Variance by business unit](outputs/detail.png)

## Recommendation

Focus on cost control rather than sales. Start with the Business unit's COGS and Opex, and review June line by line against the general ledger to find what drove the overspend before changing next year's budget.

![Monthly profit vs budget](outputs/monthly.png)

## How I did it

1. **Checked the data quality:** data types, missing values and duplicates, and confirmed every business unit has all three accounts for all 12 months.
2. **Calculated variances with the right sign.** For revenue, actual above budget is good. For costs, actual below budget is good. With that rule, the account variances add up exactly to the profit variance.
3. **Built a profit bridge** showing how budget profit turns into actual profit, step by step.
4. **Broke the variance down** by business unit and by month to find where the miss came from.
5. **Cross-checked with SQL:** ran the same calculations in SQLite (`analysis.sql`) and confirmed the SQL and Python numbers match.
6. **Built the charts and an offline HTML dashboard** with KPI cards, insights and summary tables.

### Definitions

- **Operating profit** = Revenue - COGS - Opex
- **Favorable variance** = Actual - Budget for revenue, and Budget - Actual for costs. Positive means good for profit.
- **Operating margin** = Operating profit ÷ Revenue

## Dataset

- **File:** [`data/raw.csv`](data/raw.csv), 108 rows (12 months × 3 business units × 3 accounts)
- **Columns:** date, business_unit, account, budget, actual
- **Source:** synthetic data created with [`generate_data.py`](generate_data.py), so the numbers are for practice and don't describe a real company
- Full column details are in [`data/README.md`](data/README.md)

## Project files

| File | What it contains |
|---|---|
| `analysis.ipynb` | Full analysis with code, tables and charts |
| `analysis.py` | The same analysis as a Python script |
| `analysis.sql` | SQL queries for variance by account, profit by business unit and monthly profit |
| `generate_data.py` | Script that creates the dataset |
| `outputs/dashboard.html` | Offline dashboard (download and open in a browser) |
| `outputs/summary.csv` | Budget vs actual by account |
| `outputs/detail.csv` | Variance by business unit |
| `outputs/monthly.csv` | Monthly profit vs budget |
| `outputs/sql_results.csv` | SQL query results |
| `outputs/data_quality.csv` | Data quality check results |
| `outputs/metrics.json` | Overall KPIs |

## How to run

```bash
git clone https://github.com/JaiJadhav16/Financial-Performance-and-Budget-Variance.git
cd Financial-Performance-and-Budget-Variance
pip install -r requirements.txt
python analysis.py
```

This recreates every file in `outputs/`. To open the notebook instead, run `jupyter notebook analysis.ipynb`.

The dashboard is in `outputs/dashboard.html`. GitHub doesn't run HTML files, so download it and open it in your browser.

## Limitations

- This covers **operating profit only**. Tax, interest, accrual timing and currency effects aren't included.
- The data is **monthly totals per account**, so it can't show which specific cost lines (for example, salaries or shipping) drove the overspend.
- The data is synthetic, so the results show the method rather than real-world benchmarks.

## Next steps

- Build a Power BI dashboard using `outputs/analysis_ready.csv`
- Add more detailed cost categories to find the exact cause of the overspend
- Add a rolling forecast to predict the full-year result earlier

## Tools

Python (Pandas, NumPy, Matplotlib), SQL (SQLite), Jupyter Notebook, HTML

---

Created by Jai Jadhav · [GitHub](https://github.com/JaiJadhav16)
