# Notebooks — Execution Guide

Run the notebooks **in order** from top to bottom. Each notebook's output feeds into the next.

> **Prerequisites:** Download the dataset from [Kaggle](https://www.kaggle.com/datasets/iamspace/precog-quant-task-2026) and place the CSVs inside `data/raw/` before starting.

---

## Execution Order

| # | Notebook | Task Part | Description | Inputs | Key Outputs |
|---|---|---|---|---|---|
| 00 | `00_feature_signal_testing` | Exploratory | Early-stage signal quality testing and hypothesis validation before the main pipeline | `data/raw/` | — *(exploratory only)* |
| 01 | `01_data_cleaning_and_features` | **Part 1** | Data quality assessment, outlier handling, technical feature engineering (momentum, volatility, volume patterns), PCA dimensionality reduction | `data/raw/` | `data/processed/`, `data/models/` |
| 02 | `02_hybrid_ml_strategy` | **Part 2** | Hybrid ML model training, signal generation from PCA features, portfolio ranking logic | `data/processed/`, `data/models/` | `data/hybrid_ml_strategy/` |
| 03 | `03_backtesting_and_analysis` | **Part 3** | Portfolio simulation ($1M initial capital, 10 bps transaction costs), Sharpe ratio, max drawdown, turnover, cumulative PnL vs. equal-weight benchmark | `data/hybrid_ml_strategy/` | Performance charts |
| 04 | `04_statistical_arbitrage_overlay` | **Part 4** | Correlation and cointegration analysis across all 100 assets, pair discovery, chunk-similarity ranking, overlay strategy ideas | `data/processed/` | Pair rankings & visuals |

---

## Quick Start

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Launch Jupyter
jupyter notebook

# 3. Run notebooks in order: 00 → 01 → 02 → 03 → 04
```

---

## Notes

- Notebooks `01` through `04` are the **core deliverables** — `00` is purely exploratory.
- All generated data files (processed CSVs, model `.pkl` files) are **gitignored** — they are created locally when you run the notebooks.
- Large intermediate files (`all_assets_processed.csv` ~283 MB, `ml_signals_and_features.csv` ~124 MB) are not tracked in git. Re-run the notebooks to regenerate them.
