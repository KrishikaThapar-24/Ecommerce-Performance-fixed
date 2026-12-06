"""Reconcile every Gold table back to raw item prices (same eligibility rules and window)."""
import sys
from pathlib import Path
import pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_pipeline as rp

d = rp.load_data()
orders = d["orders"].copy()
orders["ts"] = pd.to_datetime(orders.order_purchase_timestamp, errors="coerce")
elig = orders[orders.order_status.isin(rp.CFG["eligible_order_statuses"]) & orders.ts.notna()
              & (orders.ts >= rp.WINDOW_START) & (orders.ts < rp.WINDOW_END)]
raw_gms = d["items"].merge(elig[["order_id"]], on="order_id")["price"].sum()
O = rp.OUT
gold = {"Monthly": "gold_monthly_kpis", "Category": "gold_category_kpis", "Category x month": "gold_category_monthly_kpis",
        "Region": "gold_region_kpis", "Region x month": "gold_region_monthly_kpis", "Seller": "gold_seller_scorecard"}
print(f"Raw eligible GMS: {raw_gms:,.2f}")
failed = False
for name, f in gold.items():
    v = pd.read_csv(O / f"{f}.csv").gms_brl.sum()
    ok = abs(raw_gms - v) < 0.01
    failed |= not ok
    print(f"{name:18s} {v:>16,.2f}  {'PASS' if ok else 'FAIL'}")
n_raw = elig.order_id.nunique()
n_rep = int(pd.read_csv(O / "gold_monthly_kpis.csv").orders.sum())
print(f"\nEligible orders: raw {n_raw:,} vs reported {n_rep:,} -> {'PASS' if n_raw == n_rep else 'FAIL'}")
sys.exit(1 if failed or n_raw != n_rep else 0)
