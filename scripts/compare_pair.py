"""
Compare Two Assets - Overlay Chart Visualization
Based on results from 04_statistical_arbitrage_overlay.ipynb

Usage: 
    python compare_pair.py                    # Show all similar pairs
    python compare_pair.py Asset_001 Asset_002  # Compare specific pair
"""

import pandas as pd
import matplotlib.pyplot as plt
import sys
import os

# ════════════════════════════════════════════════════════════════════════════════
# HARDCODED RESULTS FROM NOTEBOOK ANALYSIS
# ════════════════════════════════════════════════════════════════════════════════

# Very Highly Similar Pairs (≥80% chunk similarity)
VERY_HIGH_SIMILAR = [
    ("Asset_010", "Asset_016", 90.4),  # Similarity: 90.4%
    ("Asset_067", "Asset_068", 81.9),  # Similarity: 81.9%
    ("Asset_014", "Asset_028", 80.7),  # Similarity: 80.7%
]

# Highly Similar Pairs (60-80% chunk similarity)
HIGH_SIMILAR = [
    ("Asset_028", "Asset_078", 79.5),
    ("Asset_043", "Asset_074", 75.9),
    ("Asset_014", "Asset_078", 73.5),
    ("Asset_014", "Asset_068", 73.5),
    ("Asset_013", "Asset_021", 71.1),
    ("Asset_028", "Asset_068", 71.1),
    ("Asset_020", "Asset_052", 68.7),
    ("Asset_028", "Asset_042", 67.5),
    ("Asset_028", "Asset_067", 67.5),
    ("Asset_014", "Asset_067", 65.1),
    ("Asset_067", "Asset_078", 63.9),
    ("Asset_068", "Asset_078", 63.9),
    ("Asset_014", "Asset_042", 62.7),
]

# All similar pairs combined
ALL_SIMILAR = VERY_HIGH_SIMILAR + HIGH_SIMILAR

# ════════════════════════════════════════════════════════════════════════════════

def load_asset(asset_name, use_raw=False):
    """Load asset data from processed or raw folder"""
    base_path = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    
    if use_raw:
        file_path = os.path.join(base_path, "data", "raw", f"{asset_name}.csv")
    else:
        file_path = os.path.join(base_path, "data", "processed", f"{asset_name}_processed.csv")
    
    if not os.path.exists(file_path):
        # Try without _processed suffix
        file_path = os.path.join(base_path, "data", "processed", f"{asset_name}.csv")
    
    if not os.path.exists(file_path):
        print(f"Error: File not found for {asset_name}")
        print(f"Looked in: {file_path}")
        return None
    
    df = pd.read_csv(file_path)
    df['Date'] = pd.to_datetime(df['Date'])
    df.set_index('Date', inplace=True)
    return df

def compare_pair(asset1_name, asset2_name, use_raw=False):
    """Plot two assets on the same chart - actual prices (no normalization)"""
    
    # Load data
    df1 = load_asset(asset1_name, use_raw)
    df2 = load_asset(asset2_name, use_raw)
    
    if df1 is None or df2 is None:
        return
    
    # Find common dates
    common_dates = df1.index.intersection(df2.index)
    df1 = df1.loc[common_dates]
    df2 = df2.loc[common_dates]
    
    print(f"\n{'='*60}")
    print(f"  Comparing: {asset1_name} vs {asset2_name}")
    print(f"{'='*60}")
    print(f"  Date Range: {common_dates.min().date()} to {common_dates.max().date()}")
    print(f"  Trading Days: {len(common_dates)}")
    print(f"\n  {asset1_name}: {df1['Close'].iloc[0]:.2f} → {df1['Close'].iloc[-1]:.2f}")
    print(f"  {asset2_name}: {df2['Close'].iloc[0]:.2f} → {df2['Close'].iloc[-1]:.2f}")
    
    # Calculate correlation
    corr = df1['Close'].corr(df2['Close'])
    print(f"\n  Price Correlation: {corr:.4f}")
    print(f"{'='*60}\n")
    
    # Create figure with two y-axes if prices are on different scales
    fig, ax1 = plt.subplots(figsize=(14, 7))
    
    # Check if prices are on similar scale
    price_ratio = df1['Close'].mean() / df2['Close'].mean()
    
    if 0.5 <= price_ratio <= 2.0:
        # Similar scale - use single y-axis
        ax1.plot(df1.index, df1['Close'], label=asset1_name, linewidth=2, color='#3498db')
        ax1.plot(df2.index, df2['Close'], label=asset2_name, linewidth=2, color='#e74c3c')
        ax1.set_ylabel('Price', fontsize=12)
        ax1.legend(loc='upper left', fontsize=11)
    else:
        # Different scales - use dual y-axes
        color1 = '#3498db'
        ax1.plot(df1.index, df1['Close'], label=asset1_name, linewidth=2, color=color1)
        ax1.set_ylabel(f'{asset1_name} Price', color=color1, fontsize=12)
        ax1.tick_params(axis='y', labelcolor=color1)
        
        ax2 = ax1.twinx()
        color2 = '#e74c3c'
        ax2.plot(df2.index, df2['Close'], label=asset2_name, linewidth=2, color=color2)
        ax2.set_ylabel(f'{asset2_name} Price', color=color2, fontsize=12)
        ax2.tick_params(axis='y', labelcolor=color2)
        
        # Combined legend
        lines1, labels1 = ax1.get_legend_handles_labels()
        lines2, labels2 = ax2.get_legend_handles_labels()
        ax1.legend(lines1 + lines2, labels1 + labels2, loc='upper left', fontsize=11)
    
    ax1.set_xlabel('Date', fontsize=12)
    ax1.set_title(f'{asset1_name} vs {asset2_name}\nCorrelation: {corr:.4f}', 
                  fontsize=14, fontweight='bold')
    ax1.grid(alpha=0.3)
    
    plt.tight_layout()
    plt.show()

def list_available_assets():
    """List all available assets"""
    base_path = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    processed_path = os.path.join(base_path, "data", "processed")
    
    if os.path.exists(processed_path):
        files = [f.replace('_processed.csv', '') for f in os.listdir(processed_path) 
                 if f.endswith('_processed.csv') and f.startswith('Asset_')]
        return sorted(files)
    return []

def show_all_similar_pairs():
    """Show all similar pairs from notebook analysis in a grid"""
    print("\n" + "="*70)
    print("  SIMILAR PAIRS FROM NOTEBOOK ANALYSIS")
    print("  (Chunk-based MSE Similarity Method)")
    print("="*70)
    
    # Show Very Highly Similar first
    print(f"\n{'─'*70}")
    print("  VERY HIGHLY SIMILAR PAIRS (≥80% chunk similarity)")
    print(f"{'─'*70}")
    
    n_cols = 2
    n_very_high = len(VERY_HIGH_SIMILAR)
    n_rows_vh = (n_very_high + 1) // 2
    
    fig, axes = plt.subplots(n_rows_vh, n_cols, figsize=(16, 5*n_rows_vh))
    if n_very_high == 1:
        axes = [[axes]]
    elif n_rows_vh == 1:
        axes = [axes]
    axes = [ax for row in axes for ax in row]
    
    for idx, (asset1, asset2, similarity) in enumerate(VERY_HIGH_SIMILAR):
        print(f"  [{idx+1}] {asset1} vs {asset2}: {similarity:.1f}% similarity")
        plot_single_pair(axes[idx], asset1, asset2, similarity)
    
    for idx in range(n_very_high, len(axes)):
        axes[idx].set_visible(False)
    
    plt.suptitle('VERY HIGHLY SIMILAR PAIRS (≥80%)', fontsize=14, fontweight='bold', y=1.02)
    plt.tight_layout()
    plt.show()
    
    # Show Highly Similar
    print(f"\n{'─'*70}")
    print("  HIGHLY SIMILAR PAIRS (60-80% chunk similarity)")
    print(f"{'─'*70}")
    
    n_high = len(HIGH_SIMILAR)
    n_rows_h = (n_high + 1) // 2
    
    fig, axes = plt.subplots(n_rows_h, n_cols, figsize=(16, 5*n_rows_h))
    axes = [ax for row in axes for ax in row]
    
    for idx, (asset1, asset2, similarity) in enumerate(HIGH_SIMILAR):
        print(f"  [{idx+1}] {asset1} vs {asset2}: {similarity:.1f}% similarity")
        plot_single_pair(axes[idx], asset1, asset2, similarity)
    
    for idx in range(n_high, len(axes)):
        axes[idx].set_visible(False)
    
    plt.suptitle('HIGHLY SIMILAR PAIRS (60-80%)', fontsize=14, fontweight='bold', y=1.02)
    plt.tight_layout()
    plt.show()
    
    print(f"\n{'='*70}")
    print(f"  Total: {len(VERY_HIGH_SIMILAR)} very high + {len(HIGH_SIMILAR)} high = {len(ALL_SIMILAR)} similar pairs")
    print("="*70 + "\n")

def plot_single_pair(ax, asset1, asset2, similarity=None):
    """Plot a single pair on given axes - actual prices (no normalization)"""
    df1 = load_asset(asset1)
    df2 = load_asset(asset2)
    
    if df1 is None or df2 is None:
        ax.text(0.5, 0.5, f"Data not found", ha='center', va='center', transform=ax.transAxes)
        return
    
    common_dates = df1.index.intersection(df2.index)
    df1 = df1.loc[common_dates]
    df2 = df2.loc[common_dates]
    
    corr = df1['Close'].corr(df2['Close'])
    price_ratio = df1['Close'].mean() / df2['Close'].mean()
    
    if 0.5 <= price_ratio <= 2.0:
        # Similar scale - single y-axis
        ax.plot(df1.index, df1['Close'], label=asset1, linewidth=2, color='#3498db')
        ax.plot(df2.index, df2['Close'], label=asset2, linewidth=2, color='#e74c3c')
        ax.set_ylabel('Price')
        ax.legend(loc='upper left')
    else:
        # Different scales - dual y-axes
        color1 = '#3498db'
        ax.plot(df1.index, df1['Close'], label=asset1, linewidth=2, color=color1)
        ax.set_ylabel(f'{asset1}', color=color1)
        ax.tick_params(axis='y', labelcolor=color1)
        
        ax2 = ax.twinx()
        color2 = '#e74c3c'
        ax2.plot(df2.index, df2['Close'], label=asset2, linewidth=2, color=color2)
        ax2.set_ylabel(f'{asset2}', color=color2)
        ax2.tick_params(axis='y', labelcolor=color2)
        
        lines1, labels1 = ax.get_legend_handles_labels()
        lines2, labels2 = ax2.get_legend_handles_labels()
        ax.legend(lines1 + lines2, labels1 + labels2, loc='upper left')
    
    title = f'{asset1} vs {asset2}'
    if similarity:
        title += f'\nSimilarity: {similarity:.1f}% | Corr: {corr:.3f}'
    else:
        title += f'\nCorr: {corr:.3f}'
    ax.set_title(title, fontweight='bold')
    ax.grid(alpha=0.3)

if __name__ == "__main__":
    if len(sys.argv) < 2:
        # No arguments - show all similar pairs from notebook results
        show_all_similar_pairs()
    elif len(sys.argv) == 2:
        print("\nUsage: python compare_pair.py              # Show all similar pairs")
        print("       python compare_pair.py <Asset1> <Asset2>  # Compare specific pair")
        sys.exit(1)
    else:
        asset1 = sys.argv[1]
        asset2 = sys.argv[2]
        use_raw = '--raw' in sys.argv
        compare_pair(asset1, asset2, use_raw)
