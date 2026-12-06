"""Rolling-origin forecast evaluation on total monthly GMS (run after the CSVs are in data/raw/)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_pipeline as rp
import forecasting as fc

d = rp.load_data()
m = rp.build_marts(d)
total = m["item_enriched"].groupby("month").price.sum().reindex(rp.WINDOW_MONTHS).fillna(0)
print(f"Series: {total.index.min():%b %Y} - {total.index.max():%b %Y} ({len(total)} complete months)")
summary, detail = fc.backtest(total)
print("\n===== ROLLING-ORIGIN BACKTEST (pooled over all origins) =====")
print(summary.round(2).to_string(index=False))
print(f"\nBest method by WAPE: {fc.best_method(summary)}")
summary.to_csv(rp.OUT / "forecast_backtest_summary.csv", index=False)
detail.to_csv(rp.OUT / "forecast_backtest_detail.csv", index=False)
