# Dataset dictionary

**Source:** Synthetic dataset created by `generate_data.py` (random seed 202607). It contains no real company or personal data.

**Rows:** 108, one row per month, business unit and account (12 months × 3 business units × 3 accounts). All money is in USD.

| Column | Type | Description | Example |
|---|---|---|---|
| `date` | date | First day of the month | `2025-01-01` |
| `business_unit` | text | Consumer, Business or Enterprise | `Consumer` |
| `account` | text | Revenue, COGS (cost of goods sold) or Opex (operating expenses) | `Revenue` |
| `budget` | decimal | Planned amount for the month | `135474.89` |
| `actual` | decimal | Actual amount for the month | `143447.18` |

## Data quality

- No missing values
- No duplicate rows, and each business unit has exactly one row per account per month
- All budget and actual amounts are positive

These checks run automatically at the start of `analysis.py`, and the results are saved in `outputs/data_quality.csv`.

## Note

The figures in this data were simulated for practice and shouldn't be treated as facts about any real business.
