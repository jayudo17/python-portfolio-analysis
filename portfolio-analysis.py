from pathlib import Path
import matplotlib.pyplot as plt
import numpy as np
import openpyxl
import pandas as pd
from openpyxl.styles import Alignment, Font
from openpyxl.utils import get_column_letter


def create_sample_data(filepath: str = "outputs/sample_portfolio_prices.csv") -> pd.DataFrame:
    out_file = Path(filepath)
    out_file.parent.mkdir(parents=True, exist_ok=True)

    # Create sample monthly price data (13 dates -> 12 monthly return periods)
    try:
        dates = pd.date_range("2026-01-31", periods=13, freq="ME")
    except ValueError:
        dates = pd.date_range("2026-01-31", periods=13, freq="M")

    raw_data = pd.DataFrame({
        "Date": dates,
        "MTNN": [465.0, 511.0, 565.0, 620.0, 710.0, 845.0, 890.0, 860.0, 820.0, 805.0, 835.0, 850.0, 796.5],
        "DANGCEM": [534.6, 588.0, 650.0, 725.0, 810.0, 891.0, 945.0, 980.0, 1015.0, 1040.0, 1066.7, 1420.0, 1323.0],
        "GTCO": [82.0, 86.4, 96.0, 108.5, 124.0, 142.0, 153.0, 145.0, 138.5, 134.0, 132.0, 120.0, 114.7],
        "NTB_364D": [100.0, 103.28, 104.95, 106.66, 108.39, 110.15, 111.94, 113.76, 115.61, 117.49, 119.40, 121.34, 123.31],
        "FGN_2034": [100.0, 103.02, 104.57, 106.14, 107.73, 109.34, 110.98, 112.65, 114.34, 116.05, 117.79, 119.56, 121.36],
    })

    # Inject a missing value and a duplicate row so we can verify data cleaning
    raw_data.loc[5, "GTCO"] = np.nan
    messy_data = pd.concat([raw_data, raw_data.iloc[[2]]], ignore_index=True)

    messy_data.to_csv(out_file, index=False)
    print(f"Saved {out_file} | Raw rows: {len(messy_data)}")
    return messy_data


def load_holdings(holdings_input, sheet_name: str | int = 0) -> dict[str, float]:
    """Accept either a dict of {Ticker: Units} or a path to a CSV/Excel file with Ticker & Units columns."""
    if isinstance(holdings_input, dict):
        return {str(k).strip(): float(v) for k, v in holdings_input.items()}

    path = Path(holdings_input)
    suffix = path.suffix.lower()
    if suffix == ".csv":
        df = pd.read_csv(path)
    elif suffix in (".xlsx", ".xls"):
        df = pd.read_excel(path, sheet_name=sheet_name)
    else:
        raise ValueError("Holdings file must be a dict, .csv, .xlsx, or .xls file.")

    df.columns = [str(c).strip() for c in df.columns]
    if "Ticker" not in df.columns or "Units" not in df.columns:
        raise ValueError("Holdings file must contain 'Ticker' and 'Units' columns.")

    df["Ticker"] = df["Ticker"].astype(str).str.strip()
    df["Units"] = pd.to_numeric(df["Units"], errors="coerce")
    df = df.dropna(subset=["Ticker", "Units"])
    return dict(zip(df["Ticker"], df["Units"]))


def load_and_clean_prices(filepath: str, sheet_name: str | int = 0) -> pd.DataFrame:
    path = Path(filepath)
    suffix = path.suffix.lower()
    if suffix == ".csv":
        df = pd.read_csv(path)
    elif suffix in (".xlsx", ".xls"):
        df = pd.read_excel(path, sheet_name=sheet_name)
    else:
        raise ValueError("Unsupported file type. Please provide a .csv, .xlsx, or .xls file.")

    # Standardise headers and parse dates
    df.columns = [str(col).strip() for col in df.columns]
    if "Date" not in df.columns:
        raise ValueError("Input file must contain a 'Date' column.")

    df["Date"] = pd.to_datetime(df["Date"], errors="coerce")
    df = df.dropna(subset=["Date"])

    raw_rows = len(df)

    # Remove exact duplicate rows and duplicate dates (keep latest record per date)
    df = df.drop_duplicates()
    df = df.sort_values("Date").drop_duplicates(subset=["Date"], keep="last")
    df = df.set_index("Date").sort_index()

    # Convert price columns to numeric and interpolate/fill missing values
    price_cols = list(df.columns)
    df[price_cols] = df[price_cols].apply(pd.to_numeric, errors="coerce")
    missing_before = int(df[price_cols].isna().sum().sum())

    df[price_cols] = df[price_cols].interpolate(method="time").ffill().bfill()

    print(
        f"Cleaned dataset: {raw_rows} rows -> {len(df)} unique dates | "
        f"Missing values repaired: {missing_before}"
    )
    return df


def analyze_portfolio(prices: pd.DataFrame, units_input, periods_per_year: int = 12) -> dict:
    units = load_holdings(units_input)
    tickers = [col for col in prices.columns if col in units]
    if not tickers:
        raise ValueError("None of the holding tickers match the columns in the price table.")

    units_series = pd.Series({t: float(units[t]) for t in tickers}, name="Units")
    latest_prices = prices[tickers].iloc[-1]

    # Current holdings & weights
    market_values = latest_prices * units_series
    total_value = float(market_values.sum())
    weights = market_values / total_value

    holdings_df = pd.DataFrame({
        "Ticker": tickers,
        "Units": units_series.values,
        "Latest_Price": latest_prices.values,
        "Market_Value": market_values.values,
        "Weight": weights.values,
    })

    # Period returns & weighted portfolio return
    asset_returns = prices[tickers].pct_change().dropna()
    portfolio_returns = (asset_returns * weights).sum(axis=1)

    # Wealth index (Base 100), running peak, and drawdown
    wealth_index = 100.0 * (1.0 + portfolio_returns).cumprod()
    running_peak = wealth_index.cummax()
    drawdown = (wealth_index - running_peak) / running_peak

    # Summary risk & return metrics
    n_periods = len(portfolio_returns)
    cagr = (wealth_index.iloc[-1] / 100.0) ** (periods_per_year / n_periods) - 1.0
    mean_period_return = float(portfolio_returns.mean())
    period_volatility = float(portfolio_returns.std(ddof=1))
    annualised_volatility = period_volatility * np.sqrt(periods_per_year)
    max_drawdown = float(drawdown.min())

    performance_df = pd.DataFrame({
        "Portfolio_Return": portfolio_returns,
        "Wealth_Index": wealth_index,
        "Running_Peak": running_peak,
        "Drawdown": drawdown,
    })
    performance_df.index.name = "Date"

    asset_returns_out = asset_returns.copy()
    asset_returns_out.index.name = "Date"

    summary_df = pd.DataFrame({
        "Metric": [
            "Total Portfolio Value",
            "Periods Analysed",
            "Mean Monthly Return",
            "Annualised Return (CAGR)",
            "Monthly Volatility",
            "Annualised Volatility",
            "Maximum Drawdown",
        ],
        "Value": [
            total_value,
            n_periods,
            mean_period_return,
            cagr,
            period_volatility,
            annualised_volatility,
            max_drawdown,
        ],
    })

    return {
        "holdings": holdings_df,
        "asset_returns": asset_returns_out,
        "performance": performance_df,
        "summary": summary_df,
    }


def _style_workbook(xlsx_path: Path):
    wb = openpyxl.load_workbook(xlsx_path)

    for ws in wb.worksheets:
        for row in ws.iter_rows():
            for cell in row:
                if cell.data_type == "f":
                    cell.data_type = "s"

    pct_metrics = {
        "Mean Monthly Return",
        "Annualised Return (CAGR)",
        "Monthly Volatility",
        "Annualised Volatility",
        "Maximum Drawdown",
    }

    for ws in wb.worksheets:
        ws.views.sheetView[0].showGridLines = True
        for cell in ws[1]:
            cell.font = Font(bold=True)
            cell.alignment = Alignment(horizontal="center" if cell.column > 1 else "left")

        if ws.title == "Summary":
            for r in range(2, ws.max_row + 1):
                metric_name = ws.cell(r, 1).value
                val_cell = ws.cell(r, 2)
                if metric_name == "Total Portfolio Value":
                    val_cell.number_format = "#,##0.00"
                elif metric_name == "Periods Analysed":
                    val_cell.number_format = "0"
                elif metric_name in pct_metrics:
                    val_cell.number_format = "0.00%"

        elif ws.title == "Holdings":
            for r in range(2, ws.max_row + 1):
                ws.cell(r, 2).number_format = "#,##0.00"
                ws.cell(r, 3).number_format = "#,##0.00"
                ws.cell(r, 4).number_format = "#,##0.00"
                ws.cell(r, 5).number_format = "0.00%"

        elif ws.title == "Monthly_Performance":
            for r in range(2, ws.max_row + 1):
                ws.cell(r, 1).number_format = "yyyy-mm-dd"
                ws.cell(r, 2).number_format = "0.00%"
                ws.cell(r, 3).number_format = "#,##0.00"
                ws.cell(r, 4).number_format = "#,##0.00"
                ws.cell(r, 5).number_format = "0.00%"

        elif ws.title == "Asset_Returns":
            for r in range(2, ws.max_row + 1):
                ws.cell(r, 1).number_format = "yyyy-mm-dd"
                for c in range(2, ws.max_column + 1):
                    ws.cell(r, c).number_format = "0.00%"

        for col in ws.columns:
            col_letter = get_column_letter(col[0].column)
            max_len = max(len(str(cell.value or "")) for cell in col)
            ws.column_dimensions[col_letter].width = max(max_len + 4, 14)

    wb.save(xlsx_path)


def print_and_export_report(results: dict, output_xlsx: str = "outputs/Portfolio_Analysis_Report.xlsx"):
    out_path = Path(output_xlsx)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    metrics = results["summary"].set_index("Metric")["Value"]

    print("\n=== PORTFOLIO SUMMARY REPORT ===")
    print(f"Total Portfolio Value : {metrics['Total Portfolio Value']:,.2f}")
    print(f"Mean Monthly Return   : {metrics['Mean Monthly Return']:.2%}")
    print(f"Annualised Return     : {metrics['Annualised Return (CAGR)']:.2%}")
    print(f"Annualised Volatility : {metrics['Annualised Volatility']:.2%}")
    print(f"Maximum Drawdown      : {metrics['Maximum Drawdown']:.2%}")

    print("\n--- Current Holdings & Weights ---")
    print(
        results["holdings"].set_index("Ticker").to_string(
            formatters={
                "Units": "{:,.2f}".format,
                "Latest_Price": "{:,.2f}".format,
                "Market_Value": "{:,.2f}".format,
                "Weight": "{:.2%}".format,
            }
        )
    )

    with pd.ExcelWriter(out_path, engine="openpyxl") as writer:
        results["summary"].to_excel(writer, sheet_name="Summary", index=False)
        results["holdings"].to_excel(writer, sheet_name="Holdings", index=False)
        results["performance"].to_excel(writer, sheet_name="Monthly_Performance", index=True)
        results["asset_returns"].to_excel(writer, sheet_name="Asset_Returns", index=True)

    _style_workbook(out_path)
    print(f"\nExcel report exported and formatted at: {out_path}")


def plot_portfolio_charts(results: dict, output_dir: str = "outputs", prefix: str = "portfolio"):
    out_dir_path = Path(output_dir)
    out_dir_path.mkdir(parents=True, exist_ok=True)

    perf = results["performance"]
    holdings = results["holdings"].set_index("Ticker")

    # 1. Cumulative Returns / Portfolio Backtest Performance
    cumulative_returns = perf["Wealth_Index"] / 100.0
    plt.figure(figsize=(10, 6))
    plt.plot(cumulative_returns.index, cumulative_returns.values, label="Portfolio Cumulative Returns")
    plt.title("Portfolio Backtest Performance")
    plt.xlabel("Date")
    plt.ylabel("Cumulative Returns")
    plt.legend()
    plt.grid(True)
    plt.tight_layout()
    cum_path = out_dir_path / f"{prefix}_cumulative_returns.png"
    plt.savefig(cum_path, dpi=150)
    plt.show()

    # 2. Drawdown Chart
    plt.figure(figsize=(10, 4))
    plt.fill_between(perf.index, perf["Drawdown"].values * 100.0, 0, alpha=0.35, label="Drawdown (%)")
    plt.plot(perf.index, perf["Drawdown"].values * 100.0, linewidth=1.2)
    plt.title("Portfolio Drawdown (%)")
    plt.xlabel("Date")
    plt.ylabel("Drawdown (%)")
    plt.legend()
    plt.grid(True)
    plt.tight_layout()
    dd_path = out_dir_path / f"{prefix}_drawdown.png"
    plt.savefig(dd_path, dpi=150)
    plt.show()

    # 3. Portfolio Weights Bar Chart
    weights_pct = holdings["Weight"].sort_values(ascending=True) * 100.0
    plt.figure(figsize=(8, 4.5))
    plt.barh(weights_pct.index, weights_pct.values)
    plt.title("Portfolio Weights (%)")
    plt.xlabel("Weight (%)")
    plt.ylabel("Asset")
    plt.grid(True, axis="x")
    plt.tight_layout()
    w_path = out_dir_path / f"{prefix}_weights.png"
    plt.savefig(w_path, dpi=150)
    plt.show()

    print(f"Saved charts to {out_dir_path}/: {cum_path.name}, {dd_path.name}, {w_path.name}")


def main():
    output_dir = Path("outputs")
    sample_csv = output_dir / "sample_portfolio_prices.csv"

    create_sample_data(str(sample_csv))
    prices_df = load_and_clean_prices(str(sample_csv))

    # Pass a dict OR a CSV/Excel path with 'Ticker' and 'Units' columns (e.g., "holdings.csv")
    portfolio_units = {
        "MTNN": 3200,
        "DANGCEM": 2500,
        "GTCO": 8000,
        "NTB_364D": 25000,
        "FGN_2034": 18000,
    }

    results = analyze_portfolio(
        prices_df,
        portfolio_units,
        periods_per_year=12,
    )

    print_and_export_report(results, output_xlsx=str(output_dir / "Portfolio_Analysis_Report.xlsx"))
    plot_portfolio_charts(results, output_dir=str(output_dir), prefix="portfolio")


if __name__ == "__main__":
    main()
