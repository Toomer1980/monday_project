import ccxt
import pandas as pd
import numpy as np
import itertools

def optimize_bollinger(symbol='BTC/USDT', timeframe='1h', limit=720):
    print(f"[SYSTEM] Fetching physics data for {symbol} to initiate Grid Search...")
    exchange = ccxt.kraken()
    
    try:
        data = exchange.fetch_ohlcv(symbol, timeframe, limit=limit)
        df = pd.DataFrame(data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
        
        print("[SYSTEM] Engaging Hyper-Parameter Brute Force Matrix...")
        
        # Define arrays of parameters to stress-test
        windows = [10, 15, 18, 20, 25, 30, 40, 50]
        stds = [1.5, 1.8, 2.0, 2.2, 2.5, 3.0]
        
        best_return = -np.inf
        best_params = None
        best_sharpe = 0
        
        # Grid Search execution loop
        for window, std in itertools.product(windows, stds):
            temp_df = df.copy()
            
            temp_df['sma'] = temp_df['close'].rolling(window=window).mean()
            temp_df['std_dev'] = temp_df['close'].rolling(window=window).std()
            temp_df['lower_band'] = temp_df['sma'] - (temp_df['std_dev'] * std)
            
            temp_df['signal'] = np.nan
            temp_df.loc[temp_df['close'] < temp_df['lower_band'], 'signal'] = 1
            temp_df.loc[temp_df['close'] > temp_df['sma'], 'signal'] = 0
            
            temp_df['position'] = temp_df['signal'].ffill().fillna(0)
            
            temp_df['returns'] = temp_df['close'].pct_change()
            temp_df['strategy_returns'] = temp_df['position'].shift(1) * temp_df['returns']
            
            cumulative_returns = (1 + temp_df['strategy_returns']).cumprod()
            total_return = (cumulative_returns.iloc[-1] - 1) * 100
            
            daily_returns = temp_df['strategy_returns'].dropna()
            if daily_returns.std() != 0:
                sharpe = (daily_returns.mean() / daily_returns.std()) * np.sqrt(24 * 365)
            else:
                sharpe = 0
                
            if total_return > best_return:
                best_return = total_return
                best_params = (window, std)
                best_sharpe = sharpe

        print("\n=== OPTIMIZATION COMPLETE ===")
        print(f"Optimal Window:       {best_params[0]}")
        print(f"Optimal Std Dev:      {best_params[1]}")
        print(f"Projected Return:     {best_return:.2f}%")
        print(f"Optimized Sharpe:     {best_sharpe:.2f}")
        print("=============================\n")
        
    except Exception as e:
        print(f"[FAIL] Optimization Error: {e}")

if __name__ == "__main__":
    optimize_bollinger()
