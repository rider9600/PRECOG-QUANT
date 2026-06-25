"""patch_all.py — applies all notebook fixes. Run from project root."""
import json, os, sys

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NB_DIR = os.path.join(BASE, "notebooks")


def load_nb(name):
    path = os.path.join(NB_DIR, name)
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f), path


def save_nb(nb, path):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(nb, f, indent=1, ensure_ascii=False)
    print(f"  SAVED: {os.path.basename(path)}")


def find_cell(nb, fragment, ct="code"):
    for i, cell in enumerate(nb["cells"]):
        if cell["cell_type"] == ct:
            src = "".join(cell["source"]) if isinstance(cell["source"], list) else cell["source"]
            if fragment in src:
                return i
    return -1


def get_src(cell):
    return "".join(cell["source"]) if isinstance(cell["source"], list) else cell["source"]


def set_src(cell, src):
    cell["source"] = src


# ── PHASE 1A: NB03 — fix signal loading ──────────────────────────────────────
print("=" * 60)
print("PHASE 1A: NB03 signal loading fix")
print("=" * 60)

nb03, p03 = load_nb("03_backtesting_and_analysis.ipynb")
idx = find_cell(nb03, "advanced_strategy/signals_with_risk_levels.csv")
if idx >= 0:
    NEW_LOAD_CELL = (
        '# Load signals from NB02 output (path corrected)\n'
        'print("Loading pre-computed signals from NB02...\\n")\n'
        '\n'
        'signals_df = pd.read_csv("../data/hybrid_ml_strategy/ml_signals_and_features.csv")\n'
        "signals_df['Date'] = pd.to_datetime(signals_df['Date'])\n"
        '\n'
        'print(f"Signals loaded: {signals_df.shape}")\n'
        'print(f"Signal columns: {signals_df.columns.tolist()[:15]}...")\n'
        '\n'
        '# Filter to test period only\n'
        "signals_df = signals_df[signals_df['Date'] >= test_start_date].copy()\n"
        'print(f"\\nTest period signals: {signals_df.shape}")\n'
        "print(f\"Date range: {signals_df['Date'].min().date()} to {signals_df['Date'].max().date()}\")\n"
        '\n'
        '# Column mapping: NB02 uses ml_signal / ml_confidence\n'
        '# NB03 backtester expects signal / signal_confidence\n'
        "signals_df = signals_df.rename(columns={\n"
        "    'ml_signal': 'signal_final',\n"
        "    'ml_confidence': 'signal_confidence',\n"
        "})\n"
        '\n'
        '# Merge signals with test OHLCV data\n'
        'df_test = df_test.merge(\n'
        "    signals_df[['Date', 'ticker', 'signal_final', 'signal_confidence',\n"
        "                'target_long_80pct', 'target_short_80pct', 'stop_long', 'stop_short',\n"
        "                'profit_potential_long', 'profit_potential_short',\n"
        "                'risk_long', 'risk_short', 'risk_reward_long', 'risk_reward_short']],\n"
        "    on=['Date', 'ticker'],\n"
        "    how='left'\n"
        ")\n"
        '\n'
        '# Rename signal_final -> signal for backtester\n'
        "df_test = df_test.rename(columns={'signal_final': 'signal'})\n"
        '\n'
        '# Fill rows with no prediction with 0 (no trade)\n'
        "df_test['signal'] = df_test['signal'].fillna(0).astype(int)\n"
        "df_test['signal_confidence'] = df_test['signal_confidence'].fillna(0)\n"
        '\n'
        'print(f"\\nSignals merged! Final test set shape: {df_test.shape}")\n'
        'print(f"\\nSignal distribution:")\n'
        "print(df_test['signal'].value_counts().sort_index())\n"
        '\n'
        "display(df_test[['Date', 'ticker', 'Close', 'signal', 'signal_confidence',\n"
        "                 'target_long_80pct', 'stop_long']].head(10))\n"
    )
    set_src(nb03["cells"][idx], NEW_LOAD_CELL)
    print(f"  [Cell {idx}] Signal loading cell replaced OK")
else:
    print("  WARNING: Could not find signal loading cell in NB03")

save_nb(nb03, p03)


# ── PHASE 1B: NB04 — add makedirs ────────────────────────────────────────────
print("=" * 60)
print("PHASE 1B: NB04 makedirs fix")
print("=" * 60)

nb04, p04 = load_nb("04_statistical_arbitrage_overlay.ipynb")
idx4 = find_cell(nb04, "stat_arb_results/chunk_mse_similarity.csv")
if idx4 >= 0:
    cell = nb04["cells"][idx4]
    src = get_src(cell)
    if "makedirs" not in src:
        src = 'import os\nos.makedirs("../data/stat_arb_results/", exist_ok=True)\n\n' + src
        set_src(cell, src)
        print(f"  [Cell {idx4}] makedirs added before stat_arb saves")
    else:
        print(f"  [Cell {idx4}] makedirs already present — skipped")
else:
    print("  WARNING: Could not find stat_arb_results save cell in NB04")

save_nb(nb04, p04)


# ── PHASE 2A: NB02 — remove duplicate + lower threshold ─────────────────────
print("=" * 60)
print("PHASE 2A: NB02 — remove duplicate fn + lower thresholds")
print("=" * 60)

nb02, p02 = load_nb("02_hybrid_ml_strategy.ipynb")

# Find all cells defining train_multi_model_system
defs = [i for i, c in enumerate(nb02["cells"])
        if c["cell_type"] == "code"
        and "def train_multi_model_system" in get_src(c)]
print(f"  train_multi_model_system defined in cells: {defs}")

if len(defs) > 1:
    for dup in defs[1:]:
        set_src(nb02["cells"][dup],
                "# [DUPLICATE REMOVED] train_multi_model_system was defined here\n"
                "# See the earlier cell above for the definition.\n")
        print(f"  [Cell {dup}] Duplicate removed")

# Lower ml_signal final threshold 0.3 -> 0.15
t_idx = find_cell(nb02, "ml_signal_raw'] > 0.3")
if t_idx < 0:
    t_idx = find_cell(nb02, "ml_signal_raw > 0.3")
if t_idx >= 0:
    src = get_src(nb02["cells"][t_idx])
    src = src.replace("ml_signal_raw'] > 0.3", "ml_signal_raw'] > 0.15")
    src = src.replace("ml_signal_raw'] < -0.3", "ml_signal_raw'] < -0.15")
    src = src.replace("ml_signal_raw > 0.3", "ml_signal_raw > 0.15")
    src = src.replace("ml_signal_raw < -0.3", "ml_signal_raw < -0.15")
    set_src(nb02["cells"][t_idx], src)
    print(f"  [Cell {t_idx}] Signal threshold: 0.3 -> 0.15")
else:
    print("  WARNING: ml_signal_raw threshold not found in NB02")

# Lower class_proba threshold 0.4 -> 0.35
cp_idx = find_cell(nb02, "class_proba[:, short_idx")
if cp_idx >= 0:
    src = get_src(nb02["cells"][cp_idx])
    src = src.replace("> 0.4] = -1", "> 0.35] = -1")
    src = src.replace("> 0.4] = 1", "> 0.35] = 1")
    set_src(nb02["cells"][cp_idx], src)
    print(f"  [Cell {cp_idx}] class_proba threshold: 0.4 -> 0.35")

save_nb(nb02, p02)


# ── PHASE 2B: NB02 — inject diagnostics cell ─────────────────────────────────
print("=" * 60)
print("PHASE 2B: NB02 — inject model diagnostics cell")
print("=" * 60)

nb02, p02 = load_nb("02_hybrid_ml_strategy.ipynb")  # Reload after save

pred_idx = find_cell(nb02, "GENERATING PREDICTIONS ON TEST SET")
if pred_idx < 0:
    pred_idx = find_cell(nb02, "generate_ml_predictions(df_test")
if pred_idx < 0:
    pred_idx = find_cell(nb02, "generate_ml_predictions")

if pred_idx >= 0:
    DIAG_MD = {
        "cell_type": "markdown",
        "metadata": {},
        "source": (
            "## Model Performance Diagnostics\n\n"
            "Checking ML model accuracy against the 33% random baseline (3-class: UP/FLAT/DOWN).\n"
            "This is needed to explain *why* the strategy performs as it does.\n"
        )
    }

    DIAG_CODE = {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": (
            "# ============================================================\n"
            "# MODEL PERFORMANCE DIAGNOSTICS\n"
            "# Checks in-sample vs out-of-sample accuracy per ensemble.\n"
            "# Adapted from work/Implementation_Guide.md\n"
            "# ============================================================\n"
            "import numpy as np\n"
            "import warnings\n"
            "warnings.filterwarnings('ignore')\n"
            "\n"
            "print('=' * 70)\n"
            "print('MODEL PERFORMANCE AUDIT')\n"
            "print('=' * 70)\n"
            "\n"
            "# Build feature list from available columns\n"
            "_exclude = {'Date', 'ticker', 'Open', 'High', 'Low', 'Close', 'Volume',\n"
            "            'target_class', 'target_return_5d', 'ml_signal', 'ml_signal_raw',\n"
            "            'ml_confidence', 'ml_predicted_return'}\n"
            "feature_cols = [c for c in df_train.select_dtypes(include='number').columns\n"
            "                if c not in _exclude and 'target' not in c and 'forward' not in c]\n"
            "print(f'Using {len(feature_cols)} features for diagnostics')\n"
            "\n"
            "in_accs, out_accs = [], []\n"
            "\n"
            "print('\\n1. CLASSIFICATION ACCURACY')\n"
            "print('-' * 70)\n"
            "\n"
            "for ensemble_idx, (ticker_group, model_dict) in enumerate(trained_models.items()):\n"
            "    try:\n"
            "        tickers_in_group = ticker_group if isinstance(ticker_group, (list, tuple)) else [ticker_group]\n"
            "        train_g = df_train[df_train['ticker'].isin(tickers_in_group)].dropna(subset=feature_cols + ['target_class'])\n"
            "        test_g  = df_test[df_test['ticker'].isin(tickers_in_group)].dropna(subset=feature_cols + ['target_class'])\n"
            "        if len(train_g) < 20 or len(test_g) < 5:\n"
            "            continue\n"
            "        X_tr = train_g[feature_cols].values\n"
            "        y_tr = train_g['target_class'].values\n"
            "        X_te = test_g[feature_cols].values\n"
            "        y_te = test_g['target_class'].values\n"
            "        cm = model_dict.get('class_model')\n"
            "        if cm is None:\n"
            "            continue\n"
            "        tr_acc = (cm.predict(X_tr) == y_tr).mean()\n"
            "        te_acc = (cm.predict(X_te) == y_te).mean()\n"
            "        gap = tr_acc - te_acc\n"
            "        flag = 'OVERFIT' if gap > 0.15 else 'OK'\n"
            "        in_accs.append(tr_acc)\n"
            "        out_accs.append(te_acc)\n"
            "        print(f'Ensemble {ensemble_idx}: train={tr_acc:.2%}  test={te_acc:.2%}  gap={gap:.2%}  [{flag}]')\n"
            "    except Exception as ex:\n"
            "        print(f'Ensemble {ensemble_idx}: skipped ({ex})')\n"
            "\n"
            "if in_accs:\n"
            "    avg_tr = np.mean(in_accs)\n"
            "    avg_te = np.mean(out_accs)\n"
            "    print(f'\\nAVERAGE: train={avg_tr:.2%}  test={avg_te:.2%}')\n"
            "    print('\\n' + '=' * 70)\n"
            "    print('VERDICT')\n"
            "    print('=' * 70)\n"
            "    if avg_te < 0.36:\n"
            "        print('CRITICAL: Model accuracy ~= random (33%). No predictive edge.')\n"
            "        print('Signal thresholds have been lowered (0.3->0.15) to generate more trades.')\n"
            "        print('Consider augmenting with a momentum-based signal.')\n"
            "    elif avg_te < 0.45:\n"
            "        print('WARNING: Weak predictive edge. Some alpha possible but risky.')\n"
            "    else:\n"
            "        print('GOOD: Solid predictive edge. Proceed with backtesting.')\n"
            "else:\n"
            "    print('Could not evaluate models — check trained_models variable structure')\n"
            "\n"
            "# --- Prediction distribution ---\n"
            "print('\\n2. SIGNAL DISTRIBUTION (out-of-sample)')\n"
            "print('-' * 70)\n"
            "if 'df_ml' in dir() and 'ml_signal' in df_ml.columns:\n"
            "    dist = df_ml['ml_signal'].value_counts().sort_index()\n"
            "    total = len(df_ml)\n"
            "    labels = {-1: 'SHORT', 0: 'HOLD', 1: 'LONG'}\n"
            "    for sig, cnt in dist.items():\n"
            "        label = labels.get(int(sig), str(sig))\n"
            "        print(f'  {label:5s} ({sig:+.0f}): {cnt:7,}  ({cnt/total*100:5.1f}%)')\n"
            "    active = (df_ml['ml_signal'] != 0).mean() * 100\n"
            "    print(f'\\nActive signal rate: {active:.1f}% of test rows')\n"
            "    if active < 3:\n"
            "        print('WARNING: Very few signals. Thresholds may still be too strict.')\n"
            "    else:\n"
            "        print('Signal frequency looks OK.')\n"
            "else:\n"
            "    print('Run the prediction cell first to see signal distribution.')\n"
        )
    }

    nb02["cells"].insert(pred_idx + 1, DIAG_CODE)
    nb02["cells"].insert(pred_idx + 1, DIAG_MD)
    print(f"  Inserted diagnostics (markdown + code) after cell {pred_idx}")
    save_nb(nb02, p02)
else:
    print("  WARNING: Could not find prediction cell in NB02 — diagnostics not injected")

print("=" * 60)
print("ALL PATCHES COMPLETE")
print("=" * 60)
