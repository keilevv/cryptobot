import pandas as pd
import ta

def add_indicators(df: pd.DataFrame, ema_period: int, rsi_period: int) -> pd.DataFrame:
    """
    Computes EMA and RSI indicators. Pure calculation, no strategy logic.
    """
    df = df.copy()
    
    # Exponential Moving Average
    df['ema'] = ta.trend.EMAIndicator(close=df['close'], window=ema_period).ema_indicator()
    
    # Relative Strength Index
    df['rsi'] = ta.momentum.RSIIndicator(close=df['close'], window=rsi_period).rsi()
    
    return df
