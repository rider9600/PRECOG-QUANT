import pandas as pd
import mplfinance as mpf
import sys
import os

def visualize_stock(csv_path):
    """Visualize stock price data using candlestick chart"""
    
    # Load CSV
    df = pd.read_csv(csv_path)
    
    # Convert Date (auto-detect format) and set as index
    df["Date"] = pd.to_datetime(df["Date"])
    df.set_index("Date", inplace=True)
    
    # Keep only OHLC
    ohlc = df[["Open", "High", "Low", "Close"]]
    
    # Get filename for title
    filename = os.path.basename(csv_path)
    
    # Plot candlesticks
    mpf.plot(
        ohlc,
        type="candle",
        style="classic",
        xlabel="Time (days since first sample)",
        ylabel="Price",
        title=f"Candlestick Chart - {filename}"
    )

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python visualize_stock.py <path_to_csv>")
        print("Example: python visualize_stock.py data/raw/stock_001.csv")
        sys.exit(1)
    
    csv_path = sys.argv[1]
    
    if not os.path.exists(csv_path):
        print(f"Error: File '{csv_path}' not found!")
        sys.exit(1)
    
    visualize_stock(csv_path)
