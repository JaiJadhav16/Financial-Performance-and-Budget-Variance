-- Financial Performance and Budget Variance: SQL analysis (SQLite)
-- The table `facts` is created by analysis.py / analysis.ipynb from data/raw.csv
-- after the data quality checks pass. It adds two columns:
--   favorable_variance : positive = good for profit (revenue above plan, or cost below plan)
--   profit_sign        : +1 for Revenue, -1 for COGS and Opex (used to build operating profit)

-- Query 1: Budget vs actual by account (used to cross-check the Python results)
SELECT
    account,
    ROUND(SUM(budget), 2)                                  AS budget,
    ROUND(SUM(actual), 2)                                  AS actual,
    ROUND(SUM(favorable_variance), 2)                      AS favorable_variance,
    ROUND(100.0 * (SUM(actual) - SUM(budget)) / SUM(budget), 2) AS change_vs_budget_pct
FROM facts
GROUP BY account
ORDER BY account;

-- Query 2: Operating profit by business unit, actual vs budget
SELECT
    business_unit,
    ROUND(SUM(budget * profit_sign), 2)                    AS budget_profit,
    ROUND(SUM(actual * profit_sign), 2)                    AS actual_profit,
    ROUND(SUM(favorable_variance), 2)                      AS profit_variance,
    ROUND(100.0 * SUM(favorable_variance) / SUM(budget * profit_sign), 1) AS variance_pct
FROM facts
GROUP BY business_unit
ORDER BY profit_variance;

-- Query 3: Monthly operating profit, actual vs budget
SELECT
    substr(date, 1, 7)                                     AS month,
    ROUND(SUM(budget * profit_sign), 2)                    AS budget_profit,
    ROUND(SUM(actual * profit_sign), 2)                    AS actual_profit,
    ROUND(SUM(favorable_variance), 2)                      AS profit_variance
FROM facts
GROUP BY month
ORDER BY month;
