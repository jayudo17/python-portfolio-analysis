# Python Portfolio Analysis Tool

An automated Python financial data analysis and portfolio reporting pipeline built with `pandas`, `numpy`, `matplotlib`, and `openpyxl`. Designed to ingest raw multi-asset price files (`.csv` or `.xlsx`), clean missing and duplicated records, compute portfolio weights, returns, volatility, and maximum drawdown, and export styled Excel workbooks alongside publication-ready charts.

---

## Project Overview

This tool automates end-to-end portfolio analytics—eliminating manual spreadsheet data cleaning and repetitive risk calculations. Using a 5-asset Nigerian multi-asset sample portfolio (`MTNN`, `DANGCEM`, `GTCO`, `NTB_364D`, and `FGN_2034`) across 13 monthly pricing dates, the script demonstrates automated anomaly repair, time-series return modeling, and formatted multi-tab Excel report generation.

---

## Key Features & Pipeline Architecture

The script (`portfolio_analysis.py`) is modularized into six core functions:

1. **Sample Data Generation (`create_sample_data`)**
   * Generates a 13-period monthly price series (`2026-01-31` to `2027-01-31`) across 5 multi-asset securities and intentionally injects a missing price (`NaN`) and a duplicate row to validate automated data-cleaning routines.
2. **Flexible Holdings Ingestion (`load_holdings`)**
   * Accepts either a Python dictionary (`{Ticker: Units}`) or an external `.csv`, `.xlsx`, or `.xls` file containing `Ticker` and `Units` columns.
3. **Data Cleaning & Validation (`load_and_clean_prices`)**
   * Standardizes column headers, parses and sorts timestamps, removes exact duplicate rows and duplicate dates, converts price columns to numeric types, and repairs missing values using time-based interpolation (`interpolate(method="time")`) with forward/backward fill fallbacks.
4. **Portfolio & Risk Analytics (`analyze_portfolio`)**
   * Computes current position market values, portfolio weights, monthly asset returns (`pct_change()`), weighted portfolio returns, a Base-100 Cumulative Wealth Index, running peaks, periodic drawdowns, Compound Annual Growth Rate (`CAGR`), annualized volatility ($\sigma \times \sqrt{12}$), and maximum drawdown.
5. **Styled Excel Report Automation (`print_and_export_report` & `_style_workbook`)**
   * Prints a formatted console summary and exports a 4-sheet Excel report (`Portfolio_Analysis_Report.xlsx`) with custom number formatting (`#,##0.00`, `0.00%`, `yyyy-mm-dd`), bold headers, gridlines, and auto-fitted column widths across:
     * `Summary`
     * `Holdings`
     * `Monthly_Performance`
     * `Asset_Returns`
6. **Automated Data Visualization (`plot_portfolio_charts`)**
   * Generates and saves three high-resolution PNG charts (`150 DPI`):
     * Portfolio Backtest Performance
     * Historical Drawdown (%)
     * Asset Allocation Bar Chart (%)

### Generated Visualizations
<img width="1500" height="900" alt="portfolio_cumulative_returns" src="https://github.com/user-attachments/assets/029a89f3-350d-473a-a925-2537658dc611" />
<img width="1500" height="600" alt="portfolio_drawdown" src="https://github.com/user-attachments/assets/94d5ba20-c7b7-47a3-b5dc-c024291d970f" />
<img width="1200" height="675" alt="portfolio_weights" src="https://github.com/user-attachments/assets/375c1b8f-5a6c-4588-984e-1faf3e398bc6" />

---

## Sample Output & Portfolio Metrics

Running `python portfolio_analysis.py` produces the following portfolio summary on the built-in multi-asset dataset:

### Performance & Risk Summary

| Metric | Value | Notes |
| :--- | :--- | :--- |
| **Total Portfolio Value** | `12,041,130.00` | Valued at latest closing prices across 5 holdings |
| **Periods Analysed** | `12` | Monthly return intervals from 13 unique dates |
| **Mean Monthly Return** | `4.27%` | Arithmetic mean of monthly weighted returns |
| **Annualised Return (CAGR)** | `63.87%` | Compound annual growth rate (`Base 100` to `163.87`) |
| **Monthly Volatility** | `3.97%` | Sample standard deviation (`ddof=1`) of monthly returns |
| **Annualised Volatility** | `13.76%` | Scaled from monthly standard deviation (Volatility * sqrt(12) |
| **Maximum Drawdown** | `-2.86%` | Peak-to-trough decline recorded in the final period |

### Current Holdings & Portfolio Weights

| Ticker | Units | Latest Price | Market Value | Portfolio Weight |
| :--- | :--- | :--- | :--- | :--- |
| **`DANGCEM`** | `2,500.00` | `1,323.00` | `3,307,500.00` | `27.47%` |
| **`NTB_364D`** | `25,000.00` | `123.31` | `3,082,750.00` | `25.60%` |
| **`MTNN`** | `3,200.00` | `796.50` | `2,548,800.00` | `21.17%` |
| **`FGN_2034`** | `18,000.00` | `121.36` | `2,184,480.00` | `18.14%` |
| **`GTCO`** | `8,000.00` | `114.70` | `917,600.00` | `7.62%` |
| **Total** | — | — | **`12,041,130.00`** | **`100.00%`** |

---

## Repository Structure

```text
python-portfolio-analysis/
├── portfolio_analysis.py                  # Main data cleaning, analytics, Excel export & plotting script
├── README.md                              # Project documentation
└── outputs/                               # Generated artifacts (created automatically on run)
    ├── sample_portfolio_prices.csv        # Sample messy dataset used to test cleaning pipeline
    ├── Portfolio_Analysis_Report.xlsx     # Styled 4-tab Excel performance & risk report
    ├── portfolio_cumulative_returns.png   # Cumulative wealth performance chart
    ├── portfolio_drawdown.png             # Underwater drawdown chart (%)
    └── portfolio_weights.png              # Horizontal bar chart of portfolio weights (%)
```

---

## Getting Started

### Prerequisites
* Python 3.10+
* Required libraries: `pandas`, `numpy`, `matplotlib`, `openpyxl`

```bash
pip install pandas numpy matplotlib openpyxl
```

### Usage
Run the analysis script from the root directory:

```bash
python portfolio_analysis.py
```

To analyze your own portfolio data, pass your price file (`.csv` or `.xlsx` with a `Date` column) to `load_and_clean_prices()` and supply either a dictionary of `{Ticker: Units}` or a holdings file path to `analyze_portfolio()`.

---

## Skills Demonstrated

* **Python & Data Engineering:** Automated ingestion of `.csv`/`.xlsx` files, deduplication, date standardization, and time-series interpolation with `pandas` and `numpy`.
* **Quantitative Financial Analysis:** Portfolio weighting, periodic return calculation, geometric compounding (CAGR), annualized volatility scaling, and running-peak drawdown modeling.
* **Report & Visualization Automation:** Programmatic Excel workbook styling (`openpyxl`) and multi-chart generation (`matplotlib`).
