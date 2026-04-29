# app/analysis/strategies.py
import pandas as pd
import numpy as np

class BaseStrategy:
    def generate_signals(self, df):
        raise NotImplementedError("Strategies must implement generate_signals method")

class SMACrossoverStrategy(BaseStrategy):
    """Buys when 20 SMA crosses above 50 SMA. Sells when it crosses below."""
    def generate_signals(self, df):
        signals = pd.DataFrame(index=df.index)
        signals['signal'] = 0.0
        
        if 'SMA_20' in df.columns and 'SMA_50' in df.columns:
            # Trend is 1 if short MA is above long MA, else 0
            signals['trend'] = np.where(df['SMA_20'] > df['SMA_50'], 1.0, 0.0)
            # Diff() catches the crossover points (1.0 = Buy, -1.0 = Sell)
            signals['signal'] = signals['trend'].diff()
            signals['strategy_name'] = 'SMA Crossover'
            
        return signals

class RSIReversalStrategy(BaseStrategy):
    """Buys when RSI drops below 30 (Oversold). Sells when above 70 (Overbought)."""
    def generate_signals(self, df):
        signals = pd.DataFrame(index=df.index)
        signals['signal'] = 0.0
        
        if 'RSI_14' in df.columns:
            state = np.where(df['RSI_14'] < 30, 1.0, np.where(df['RSI_14'] > 70, -1.0, 0.0))
            state_series = pd.Series(state)
            
            # Trigger signal only when state changes
            signals['signal'] = np.where((state_series.diff() != 0) & (state == 1.0), 1.0,
                                np.where((state_series.diff() != 0) & (state == -1.0), -1.0, 0.0))
            signals['strategy_name'] = 'RSI Reversal'
            
        return signals

class MAEBounceStrategy(BaseStrategy):
    """Uses Moving Average Envelopes (MAE). Buys if price bounces off lower MAE, Sells at upper MAE."""
    def generate_signals(self, df):
        signals = pd.DataFrame(index=df.index)
        signals['signal'] = 0.0
        
        if 'MAE_Lower' in df.columns and 'MAE_Upper' in df.columns:
            state = np.where(df['Close'] < df['MAE_Lower'], 1.0, 
                    np.where(df['Close'] > df['MAE_Upper'], -1.0, 0.0))
            
            state_series = pd.Series(state)
            signals['signal'] = np.where((state_series.diff() != 0) & (state == 1.0), 1.0,
                                np.where((state_series.diff() != 0) & (state == -1.0), -1.0, 0.0))
            signals['strategy_name'] = 'MAE Bounce'
            
        return signals