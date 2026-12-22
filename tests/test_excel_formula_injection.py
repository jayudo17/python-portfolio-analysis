import importlib.util
from pathlib import Path
import tempfile
import unittest

import pandas as pd
from openpyxl import load_workbook


MODULE_PATH = Path(__file__).resolve().parents[1] / "portfolio-analysis.py"
SPEC = importlib.util.spec_from_file_location("portfolio_analysis", MODULE_PATH)
portfolio_analysis = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(portfolio_analysis)


class ExcelFormulaInjectionTest(unittest.TestCase):
    def test_formula_like_ticker_is_exported_as_literal_text(self):
        malicious_ticker = '=HYPERLINK("https://example.com","click")'
        results = {
            "summary": pd.DataFrame(
                {
                    "Metric": [
                        "Total Portfolio Value",
                        "Periods Analysed",
                        "Mean Monthly Return",
                        "Annualised Return (CAGR)",
                        "Monthly Volatility",
                        "Annualised Volatility",
                        "Maximum Drawdown",
                    ],
                    "Value": [100.0, 1, 0.01, 0.12, 0.02, 0.07, -0.01],
                }
            ),
            "holdings": pd.DataFrame(
                {
                    "Ticker": [malicious_ticker],
                    "Units": [1.0],
                    "Latest_Price": [100.0],
                    "Market_Value": [100.0],
                    "Weight": [1.0],
                }
            ),
            "performance": pd.DataFrame(
                {
                    "Portfolio_Return": [0.01],
                    "Wealth_Index": [101.0],
                    "Running_Peak": [101.0],
                    "Drawdown": [0.0],
                },
                index=pd.to_datetime(["2026-01-31"]),
            ),
            "asset_returns": pd.DataFrame(
                {"SAFE": [0.01]},
                index=pd.to_datetime(["2026-01-31"]),
            ),
        }

        with tempfile.TemporaryDirectory() as temp_dir:
            output_path = Path(temp_dir) / "report.xlsx"
            portfolio_analysis.print_and_export_report(results, str(output_path))

            workbook = load_workbook(output_path, data_only=False)
            ticker_cell = workbook["Holdings"]["A2"]

        self.assertEqual(ticker_cell.value, malicious_ticker)
        self.assertEqual(ticker_cell.data_type, "s")


if __name__ == "__main__":
    unittest.main()
