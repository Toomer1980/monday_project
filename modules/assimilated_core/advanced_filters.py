import pandas as pd
import numpy as np

class MarketPhysicsEngine:
    def __init__(self, window=20):
        self.window = window

    def analyze_regime(self, df):
        """
        Analyzes market data using statistical variance to determine the trading regime.
        """
        # Calculate log returns to normalize price changes
        df['log_returns'] = np.log(df['close'] / df['close'].shift(1))
        
        # Calculate rolling volatility (Standard Deviation of returns)
        df['rolling_vol'] = df['log_returns'].rolling(window=self.window).std()
        
        # Determine the historical baseline volatility
        vol_mean = df['rolling_vol'].mean()
        vol_std = df['rolling_vol'].std()
        
        # Define thresholds for different market regimes
        high_vol_threshold = vol_mean + vol_std
        
        # Get the most recent volatility value
        current_vol = df['rolling_vol'].iloc[-1]
        
        if current_vol > high_vol_threshold:
            return "CHAOTIC_HIGH_VOL"
        elif current_vol < (vol_mean - vol_std):
            return "COMPRESSED_LOW_VOL"
        else:
            return "NORMAL_TRENDING"

# Example usage with simulated data for validation
if __name__ == "__main__":
    # Create fake price data to test the math locally
    np.random.seed(42)
    fake_prices = 100 + np.cumsum(np.random.normal(0, 1, 100))
    df = pd.DataFrame({'close': fake_prices})
    
    engine = MarketPhysicsEngine()
    regime = engine.analyze_regime(df)
    print(f"[PHYSICS ENGINE] Current Detected Market Regime: {regime}")