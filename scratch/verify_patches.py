"""verify_patches.py — verifies all notebook patches are applied."""
import json
import os

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NB_DIR = os.path.join(BASE, "notebooks")

def get_all_src(filename):
    with open(os.path.join(NB_DIR, filename), "r", encoding="utf-8") as f:
        nb = json.load(f)
    return " ".join(
        ["".join(c["source"]) for c in nb["cells"] if c["cell_type"] == "code"]
    )

results = []

def check(nb_file, label, good=None, bad=None):
    src = get_all_src(nb_file)
    has_good = (good in src) if good else True
    has_bad  = (bad in src) if bad else False
    ok = has_good and not has_bad
    results.append((nb_file, label, ok, good, bad, src))
    status = "OK  " if ok else "FAIL"
    print(f"  [{status}] {nb_file}: {label}")
    if not ok:
        if good and good not in src:
            print(f"           Missing  : {good[:90]}")
        if bad and bad in src:
            print(f"           Unwanted : {bad[:90]}")

print("\n=== VERIFYING NOTEBOOK PATCHES ===\n")

# NB03
check("03_backtesting_and_analysis.ipynb",
      "Signal file path corrected",
      good="hybrid_ml_strategy/ml_signals_and_features.csv",
      bad="advanced_strategy/signals_with_risk_levels.csv")

check("03_backtesting_and_analysis.ipynb",
      "ml_signal column renamed",
      good="ml_signal")

check("03_backtesting_and_analysis.ipynb",
      "signal fillna present",
      good="fillna(0).astype(int)")

# NB04
check("04_statistical_arbitrage_overlay.ipynb",
      "makedirs for stat_arb_results",
      good="makedirs")

# NB02
check("02_hybrid_ml_strategy.ipynb",
      "Signal threshold 0.15",
      good="ml_signal_raw'] > 0.15")

check("02_hybrid_ml_strategy.ipynb",
      "Duplicate fn removed",
      good="DUPLICATE REMOVED")

check("02_hybrid_ml_strategy.ipynb",
      "Diagnostics cell injected",
      good="MODEL PERFORMANCE DIAGNOSTICS")

print()
fails = [r for r in results if not r[2]]
if fails:
    print(f"RESULT: {len(fails)} check(s) FAILED")
else:
    print("RESULT: ALL CHECKS PASSED")
print()
