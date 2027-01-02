import ccxt
import pandas as pd
import numpy as np

def run_advanced_backtest(symbol='BTC/USDT', timeframe='1h', limit=721):
    print(f"[SYSTEM] Downloading historical physics data for {symbol}...")
    exchange = ccxt.kraken()
    
    try:
        data = exchange.fetch_ohlcv(symbol, timeframe, limit=limit)
        df = pd.DataFrame(data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
        
        print("[SYSTEM] Compiling Mean Reversion Matrix...")
        # Bollinger Bands Logic (20-period SMA, 2 Standard Deviations)
        df['sma20'] = df['close'].rolling(window=20).mean()
        df['std'] = df['close'].rolling(window=20).std()
        df['lower_band'] = df['sma20'] - (df['std'] * 2)
        
        # MODERN PANDAS LOGIC: Use NaN for neutral states
        df['signal'] = np.nan
        df.loc[df['close'] < df['lower_band'], 'signal'] = 1  # Enter Long Position
        df.loc[df['close'] > df['sma20'], 'signal'] = 0       # Exit Position at Mean
        
        # Forward fill the state to simulate holding the asset
        df['position'] = df['signal'].ffill().fillna(0)
        
        # Calculate Returns
        df['returns'] = df['close'].pct_change()
        df['strategy_returns'] = df['position'].shift(1) * df['returns']
        
        # Metrics
        cumulative_returns = (1 + df['strategy_returns']).cumprod()
        max_drawdown = (cumulative_returns.cummax() - cumulative_returns).max()
        
        daily_returns = df['strategy_returns'].dropna()
        if daily_returns.std() != 0:
            sharpe = (daily_returns.mean() / daily_returns.std()) * np.sqrt(24 * 365)
        else:
            sharpe = 0
            
        print("\n=== ADVANCED PHYSICS BACKTEST RESULTS ===")
        print(f"Asset: {symbol} | Model: Bollinger Mean Reversion")
        print(f"Total Strategy Return:  {(cumulative_returns.iloc[-1]-1)*100:.2f}%")
        print(f"Maximum Drawdown:       {max_drawdown*100:.2f}%")
        print(f"Sharpe Ratio:           {sharpe:.2f}")
        print("=========================================")
        
    except Exception as e:
        print(f"[FAIL] Engine Error: {e}")

if __name__ == "__main__":
    run_advanced_backtest()
