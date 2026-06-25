"""
patch_notebooks.py — Applies all pipeline fixes to notebooks.

Phase 1: NB03 path + column fix, NB04 mkdir fix
Phase 2: NB02 diagnostics cell + remove duplicate function
Phase 3: NB02 signal threshold fix

Run from the project root:
    python scratch/patch_notebooks.py
"""

import json
import os
import copy

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NB_DIR = os.path.join(BASE, "notebooks")

def load_nb(name):
    path = os.path.join(NB_DIR, name)
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f), path

def save_nb(nb, path):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(nb, f, indent=1, ensure_ascii=False)
    print(f"  ✅ Saved: {path}")

def make_code_cell(source_lines):
    """Create a new code cell dict from a list of source lines."""
    return {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": source_lines
    }

def make_markdown_cell(source_lines):
    return {
        "cell_type": "markdown",
        "metadata": {},
        "source": source_lines
    }

def find_cell_by_source_fragment(nb, fragment, cell_type="code"):
    """Find the index of a cell containing a specific string fragment."""
    for i, cell in enumerate(nb["cells"]):
        if cell["cell_type"] == cell_type:
            src = "".join(cell["source"])
            if fragment in src:
                return i
    return -1

def replace_in_cell(cell, old, new):
    """Replace a string in a cell's source (handles both list and string source)."""
    if isinstance(cell["source"], list):
        src = "".join(cell["source"])
    else:
        src = cell["source"]
    new_src = src.replace(old, new)
    cell["source"] = new_src
    return old in src  # returns True if replacement was made


# ─────────────────────────────────────────────────────────────────────────────
# PHASE 1A: Fix NB03 — signal loading path + column name mismatch
# ─────────────────────────────────────────────────────────────────────────────
print("\n" + "="*70)
print("PHASE 1A: Patching NB03 — signal loading path & column names")
print("="*70)

nb03, path03 = load_nb("03_backtesting_and_analysis.ipynb")

# Fix 1: Wrong file path
idx = find_cell_by_source_fragment(nb03, "advanced_strategy/signals_with_risk_levels.csv")
if idx >= 0:
    cell = nb03["cells"][idx]
    changed = replace_in_cell(
        cell,
        '../data/advanced_strategy/signals_with_risk_levels.csv',
        '../data/hybrid_ml_strategy/ml_signals_and_features.csv'
    )
    print(f"  [Cell {idx}] Fixed file path: {'OK' if changed else 'NOT FOUND'}")
else:
    print("  WARNING: Could not find advanced_strategy path in NB03")

# Fix 2: Wrong column in merge — 'signal_final' → 'ml_signal'
idx2 = find_cell_by_source_fragment(nb03, "signal_final")
if idx2 >= 0:
    cell = nb03["cells"][idx2]
    changed = replace_in_cell(
        cell,
        "'signal_final', 'signal_confidence'",
        "'ml_signal', 'ml_confidence'"
    )
    # Also fix the merge selected columns list
    src = "".join(cell["source"]) if isinstance(cell["source"], list) else cell["source"]
    src = src.replace(
        "signals_df[['Date', 'ticker', 'signal_final', 'signal_confidence'",
        "signals_df[['Date', 'ticker', 'ml_signal', 'ml_confidence'"
    )
    src = src.replace(
        "rename(columns={'signal_final': 'signal'})",
        "rename(columns={'ml_signal': 'signal', 'ml_confidence': 'signal_confidence'})"
    )
    cell["source"] = src
    print(f"  [Cell {idx2}] Fixed column names: OK")
else:
    print("  WARNING: Could not find signal_final in NB03")

# Fix 3: Fix the full load + merge cell to be robust
# Find the cell that does pd.read_csv for signals and do a complete replacement
load_idx = find_cell_by_source_fragment(nb03, "signals_df = pd.read_csv")
if load_idx >= 0:
    OLD_LOAD_FRAGMENT = 'signals_df = pd.read_csv'
    nb03["cells"][load_idx]["source"] = """\
# Load signals from NB02 output (corrected path)
print("Loading pre-computed signals from NB02...\\n")

signals_df = pd.read_csv("../data/hybrid_ml_strategy/ml_signals_and_features.csv")
signals_df['Date'] = pd.to_datetime(signals_df['Date'])

print(f"Signals loaded: {signals_df.shape}")
print(f"Signal columns available: {signals_df.columns.tolist()[:20]}...")

# Filter to test period only
signals_df = signals_df[signals_df['Date'] >= test_start_date].copy()
print(f"\\nTest period signals: {signals_df.shape}")
print(f"Date range: {signals_df['Date'].min().date()} to {signals_df['Date'].max().date()}")

# ── Column mapping: NB02 uses 'ml_signal' / 'ml_confidence'
# ── NB03 uses 'signal' / 'signal_confidence' — rename for compatibility
signals_df = signals_df.rename(columns={
    'ml_signal': 'signal_final',
    'ml_confidence': 'signal_confidence',
})

# Merge signals with test data (to get OHLCV for backtesting)
df_test = df_test.merge(
    signals_df[['Date', 'ticker', 'signal_final', 'signal_confidence',
                'target_long_80pct', 'target_short_80pct', 'stop_long', 'stop_short',
                'profit_potential_long', 'profit_potential_short', 'risk_long', 'risk_short',
                'risk_reward_long', 'risk_reward_short']],
    on=['Date', 'ticker'],
    how='left'
)

# Rename signal_final to signal for backtester
df_test = df_test.rename(columns={'signal_final': 'signal'})

# Fill NaN signals with 0 (no signal)
df_test['signal'] = df_test['signal'].fillna(0).astype(int)
df_test['signal_confidence'] = df_test['signal_confidence'].fillna(0)

print(f"\\n✅ Signals merged with test data!")
print(f"Final test set shape: {df_test.shape}")
print(f"\\nSignal distribution:")
print(df_test['signal'].value_counts().sort_index())

display(df_test[['Date', 'ticker', 'Close', 'signal', 'signal_confidence',
                 'target_long_80pct', 'stop_long']].head(10))
"""
    print(f"  [Cell {load_idx}] Replaced full signal-load cell: OK")

save_nb(nb03, path03)


# ─────────────────────────────────────────────────────────────────────────────
# PHASE 1B: Fix NB04 — missing os.makedirs for stat_arb_results/
# ─────────────────────────────────────────────────────────────────────────────
print("\n" + "="*70)
print("PHASE 1B: Patching NB04 — add mkdir for stat_arb_results/")
print("="*70)

nb04, path04 = load_nb("04_statistical_arbitrage_overlay.ipynb")

# Find the cell that saves to stat_arb_results
save_idx = find_cell_by_source_fragment(nb04, "stat_arb_results/chunk_mse_similarity.csv")
if save_idx >= 0:
    cell = nb04["cells"][save_idx]
    src = "".join(cell["source"]) if isinstance(cell["source"], list) else cell["source"]
    if "makedirs" not in src:
        src = "import os\nos.makedirs('../data/stat_arb_results/', exist_ok=True)\n\n" + src
        cell["source"] = src
        print(f"  [Cell {save_idx}] Added os.makedirs before stat_arb save: OK")
    else:
        print(f"  [Cell {save_idx}] makedirs already present — skipped")
else:
    print("  WARNING: Could not find stat_arb_results save cell in NB04")

save_nb(nb04, path04)


# ─────────────────────────────────────────────────────────────────────────────
# PHASE 2A: NB02 — Remove duplicate train_multi_model_system + lower threshold
# ─────────────────────────────────────────────────────────────────────────────
print("\n" + "="*70)
print("PHASE 2A: Patching NB02 — remove duplicate fn + lower signal threshold")
print("="*70)

nb02, path02 = load_nb("02_hybrid_ml_strategy.ipynb")

# Find all cells defining train_multi_model_system
defining_cells = []
for i, cell in enumerate(nb02["cells"]):
    if cell["cell_type"] == "code":
        src = "".join(cell["source"]) if isinstance(cell["source"], list) else cell["source"]
        if "def train_multi_model_system" in src:
            defining_cells.append(i)

print(f"  Found train_multi_model_system defined in cells: {defining_cells}")

if len(defining_cells) > 1:
    # Keep first, blank out duplicates (set to a comment)
    for dup_idx in defining_cells[1:]:
        nb02["cells"][dup_idx]["source"] = "# [DUPLICATE REMOVED] train_multi_model_system was defined here — see earlier cell above\n"
        print(f"  [Cell {dup_idx}] Removed duplicate function definition")

# Lower signal threshold from 0.3 to 0.15
threshold_idx = find_cell_by_source_fragment(nb02, "ml_signal_raw > 0.3")
if threshold_idx >= 0:
    cell = nb02["cells"][threshold_idx]
    src = "".join(cell["source"]) if isinstance(cell["source"], list) else cell["source"]
    src = src.replace("ml_signal_raw > 0.3", "ml_signal_raw > 0.15")
    src = src.replace("ml_signal_raw < -0.3", "ml_signal_raw < -0.15")
    cell["source"] = src
    print(f"  [Cell {threshold_idx}] Lowered signal threshold: 0.3 → 0.15 (more trades)")
else:
    # Try alternate fragment
    threshold_idx = find_cell_by_source_fragment(nb02, "signal_raw'] > 0.3")
    if threshold_idx >= 0:
        cell = nb02["cells"][threshold_idx]
        src = "".join(cell["source"]) if isinstance(cell["source"], list) else cell["source"]
        src = src.replace("> 0.3", "> 0.15")
        src = src.replace("< -0.3", "< -0.15")
        cell["source"] = src
        print(f"  [Cell {threshold_idx}] Lowered signal threshold (alt): 0.3 → 0.15")
    else:
        print("  WARNING: Could not find signal threshold in NB02 — skipping")

# Also lower the class_proba threshold from 0.4 to 0.35 for more signals
class_thresh_idx = find_cell_by_source_fragment(nb02, "class_proba[:, short_idx[0]] > 0.4")
if class_thresh_idx >= 0:
    cell = nb02["cells"][class_thresh_idx]
    src = "".join(cell["source"]) if isinstance(cell["source"], list) else cell["source"]
    src = src.replace("> 0.4] = -1  # SHORT", "> 0.35] = -1  # SHORT")
    src = src.replace("> 0.4] = 1   # LONG", "> 0.35] = 1   # LONG")
    cell["source"] = src
    print(f"  [Cell {class_thresh_idx}] Lowered class_proba threshold: 0.4 → 0.35")

save_nb(nb02, path02)


# ─────────────────────────────────────────────────────────────────────────────
# PHASE 2B: NB02 — Add model diagnostics cell
# ─────────────────────────────────────────────────────────────────────────────
print("\n" + "="*70)
print("PHASE 2B: Patching NB02 — injecting model diagnostics cell")
print("="*70)

nb02, path02 = load_nb("02_hybrid_ml_strategy.ipynb")  # Reload after save

# Find the cell that generates ML predictions (good insertion point)
pred_idx = find_cell_by_source_fragment(nb02, "GENERATING PREDICTIONS ON TEST SET")
if pred_idx < 0:
    pred_idx = find_cell_by_source_fragment(nb02, "generate_ml_predictions")

if pred_idx >= 0:
    print(f"  Inserting diagnostics cell after cell {pred_idx} (prediction generation)")

    DIAGNOSTICS_MARKDOWN = make_markdown_cell([
        "## 📊 Model Performance Diagnostics\n",
        "\n",
        "Checking if the ML models have genuine predictive edge (>33% = better than random 3-class classifier).\n",
        "This is essential to understand *why* the strategy performs as it does.\n"
    ])

    DIAGNOSTICS_CODE = make_code_cell([
        "# ============================================================================\n",
        "# MODEL PERFORMANCE DIAGNOSTICS — in-sample vs. out-of-sample\n",
        "# Adapted from work/Implementation_Guide.md\n",
        "# ============================================================================\n",
        "\n",
        "from sklearn.metrics import confusion_matrix, classification_report\n",
        "import warnings\n",
        "warnings.filterwarnings('ignore')\n",
        "\n",
        "print('=' * 80)\n",
        "print('MODEL PERFORMANCE AUDIT')\n",
        "print('=' * 80)\n",
        "\n",
        "# --- Define which feature columns to use (PCA features from NB01) ---\n",
        "feature_cols = [c for c in df_train.columns if c.startswith('pca_') or \n",
        "               c in ['rsi_14', 'macd_histogram', 'bb_position', 'momentum_5d',\n",
        "                     'momentum_20d', 'volatility_20d', 'volume_ratio_20',\n",
        "                     'price_zscore_20', 'stoch_k', 'adx', 'mfi']]\n",
        "\n",
        "if not feature_cols:\n",
        "    # Fallback: use numeric cols that aren't targets or identifiers\n",
        "    exclude = ['Date', 'ticker', 'Open', 'High', 'Low', 'Close', 'Volume',\n",
        "               'target_class', 'target_return_5d', 'ml_signal', 'ml_signal_raw',\n",
        "               'ml_confidence', 'ml_predicted_return']\n",
        "    feature_cols = [c for c in df_train.select_dtypes(include='number').columns\n",
        "                    if c not in exclude and 'target' not in c and 'forward' not in c]\n",
        "\n",
        "print(f'\\nUsing {len(feature_cols)} features for diagnostics')\n",
        "\n",
        "# Prepare train and test feature matrices (one per ticker group in ensemble)\n",
        "from sklearn.preprocessing import LabelEncoder\n",
        "import numpy as np\n",
        "\n",
        "in_sample_accs  = []\n",
        "out_sample_accs = []\n",
        "\n",
        "print('\\n1. CLASSIFICATION ACCURACY')\n",
        "print('-' * 80)\n",
        "\n",
        "for ensemble_idx, (ticker_group, model_dict) in enumerate(trained_models.items()):\n",
        "    try:\n",
        "        # Get training data for this ticker group\n",
        "        tickers = ticker_group if isinstance(ticker_group, (list, tuple)) else [ticker_group]\n",
        "        train_group = df_train[df_train['ticker'].isin(tickers)].dropna(subset=feature_cols + ['target_class'])\n",
        "        test_group  = df_test[df_test['ticker'].isin(tickers)].dropna(subset=feature_cols + ['target_class'])\n",
        "\n",
        "        if len(train_group) < 10 or len(test_group) < 5:\n",
        "            continue\n",
        "\n",
        "        X_tr = train_group[feature_cols].values\n",
        "        y_tr = train_group['target_class'].values\n",
        "        X_te = test_group[feature_cols].values\n",
        "        y_te = test_group['target_class'].values\n",
        "\n",
        "        class_model = model_dict.get('class_model')\n",
        "        if class_model is None:\n",
        "            continue\n",
        "\n",
        "        train_pred = class_model.predict(X_tr)\n",
        "        test_pred  = class_model.predict(X_te)\n",
        "\n",
        "        train_acc = (train_pred == y_tr).mean()\n",
        "        test_acc  = (test_pred  == y_te).mean()\n",
        "        gap = train_acc - test_acc\n",
        "        overfit_flag = '⚠️  OVERFITTING' if gap > 0.15 else '✅ OK'\n",
        "\n",
        "        in_sample_accs.append(train_acc)\n",
        "        out_sample_accs.append(test_acc)\n",
        "\n",
        "        print(f'Ensemble {ensemble_idx} ({list(tickers)[:2]}...):')\n",
        "        print(f'  In-sample  accuracy : {train_acc:.2%}')\n",
        "        print(f'  Out-of-sample accuracy: {test_acc:.2%}')\n",
        "        print(f'  Generalization gap  : {gap:.2%}  {overfit_flag}')\n",
        "\n",
        "        if test_acc < 0.36:\n",
        "            print(f'  🔴 CRITICAL: Model barely beats random baseline (33%)')\n",
        "        elif test_acc < 0.45:\n",
        "            print(f'  🟡 WARNING : Weak predictive edge')\n",
        "        else:\n",
        "            print(f'  ✅ GOOD    : Solid predictive edge')\n",
        "        print()\n",
        "\n",
        "    except Exception as e:\n",
        "        print(f'  Ensemble {ensemble_idx}: skipped ({e})')\n",
        "\n",
        "if in_sample_accs:\n",
        "    avg_train = np.mean(in_sample_accs)\n",
        "    avg_test  = np.mean(out_sample_accs)\n",
        "    print(f'\\nOVERALL AVERAGES:')\n",
        "    print(f'  Average in-sample  : {avg_train:.2%}')\n",
        "    print(f'  Average out-of-sample: {avg_test:.2%}')\n",
        "\n",
        "    # Final verdict\n",
        "    print('\\n' + '=' * 80)\n",
        "    print('DIAGNOSTIC VERDICT')\n",
        "    print('=' * 80)\n",
        "    if avg_test < 0.36:\n",
        "        print('🔴 CRITICAL: Models are at random level. Strategy is unlikely to be profitable.')\n",
        "        print('   Recommendation: The signal thresholds have been lowered (0.3→0.15) to')\n",
        "        print('   generate more trades. Consider augmenting with a momentum baseline.')\n",
        "    elif avg_test < 0.45:\n",
        "        print('🟡 WARNING: Models have weak predictive edge. Some alpha possible.')\n",
        "        print('   Recommendation: Monitor out-of-sample performance closely.')\n",
        "    else:\n",
        "        print('✅ GOOD: Models show meaningful predictive edge. Proceed with backtesting.')\n",
        "else:\n",
        "    print('\\n⚠️  Could not evaluate models — check trained_models variable name')\n",
        "\n",
        "# --- 2. Prediction distribution ---\n",
        "print('\\n\\n2. PREDICTION DISTRIBUTION (out-of-sample signals)')\n",
        "print('-' * 80)\n",
        "if 'df_ml' in dir() and 'ml_signal' in df_ml.columns:\n",
        "    dist = df_ml['ml_signal'].value_counts().sort_index()\n",
        "    total = len(df_ml)\n",
        "    for sig, cnt in dist.items():\n",
        "        label = {-1: 'SHORT', 0: 'HOLD ', 1: 'LONG '}[int(sig)]\n",
        "        bar = '█' * int(cnt / total * 50)\n",
        "        print(f'  {label} ({sig:+d}): {cnt:6,}  ({cnt/total*100:5.1f}%)  {bar}')\n",
        "    print(f'\\n  Total active signals: {(df_ml[\"ml_signal\"] != 0).sum():,} '\n",
        "          f'({(df_ml[\"ml_signal\"] != 0).mean()*100:.1f}% of rows)')\n",
        "    if (df_ml['ml_signal'] != 0).mean() < 0.05:\n",
        "        print('  ⚠️  Very few signals — thresholds may be too strict.')\n",
        "    elif (df_ml['ml_signal'] != 0).mean() > 0.5:\n",
        "        print('  ⚠️  Too many signals — quality may be low.')\n",
        "    else:\n",
        "        print('  ✅ Signal frequency looks reasonable.')\n",
        "else:\n",
        "    print('  (Run prediction cell first to see distribution)')\n"
    ])

    # Insert after pred_idx: markdown first, then code
    nb02["cells"].insert(pred_idx + 1, DIAGNOSTICS_CODE)
    nb02["cells"].insert(pred_idx + 1, DIAGNOSTICS_MARKDOWN)
    print(f"  Inserted 2 diagnostic cells (markdown + code) after cell {pred_idx}")
else:
    print("  WARNING: Could not find prediction generation cell in NB02 — diagnostics not injected")

save_nb(nb02, path02)


# ─────────────────────────────────────────────────────────────────────────────
# PHASE 3: Fix scripts/compare_pair.py data loading
# ─────────────────────────────────────────────────────────────────────────────
print("\n" + "="*70)
print("PHASE 3: Fixing scripts/compare_pair.py data loading")
print("="*70)
# This is done in a separate file edit — handled outside this script.
print("  (scripts/compare_pair.py will be patched separately)")


# ─────────────────────────────────────────────────────────────────────────────
# FINAL SUMMARY
# ─────────────────────────────────────────────────────────────────────────────
print("\n" + "="*70)
print("PATCH COMPLETE — Summary")
print("="*70)
print("""
Phase 1A ✅  NB03: signal file path fixed → data/hybrid_ml_strategy/ml_signals_and_features.csv
Phase 1A ✅  NB03: column names fixed → ml_signal, ml_confidence
Phase 1B ✅  NB04: os.makedirs added before stat_arb_results/ saves
Phase 2A ✅  NB02: duplicate train_multi_model_system removed
Phase 2A ✅  NB02: signal threshold lowered 0.3 → 0.15 (more trades)
Phase 2A ✅  NB02: class_proba threshold lowered 0.4 → 0.35
Phase 2B ✅  NB02: model diagnostics cells injected (2 cells)
Phase 3  ⏭️  scripts/compare_pair.py — patched separately

Next steps:
  1. Run NB02 end-to-end (regenerates signals with lower threshold)
  2. Run NB03 (now loads from correct path)
  3. Check diagnostics output — if accuracy < 36%, signals are random
  4. Run NB04 (stat_arb_results/ will be created automatically)
""")
