import pandas as pd
from config import EMA_PERIOD, RSI_PERIOD, RSI_OVERSOLD, TAKE_PROFIT_PCT, STOP_LOSS_PCT, VOLATILITY_PERIOD
from indicators import add_indicators

def analyze_data(df: pd.DataFrame) -> pd.DataFrame:
    """Prepares the DataFrame with necessary indicators."""
    return add_indicators(df, ema_period=EMA_PERIOD, rsi_period=RSI_PERIOD, volatility_period=VOLATILITY_PERIOD)

def check_buy_signal(df: pd.DataFrame, has_position: bool) -> bool:
    """
    Evaluates buy conditions:
    - Close price > EMA(20)
    - RSI < 35
    - No open position
    """
    if has_position:
        return False
        
    last_row = df.iloc[-1]
    
    if pd.isna(last_row['ema']) or pd.isna(last_row['rsi']):
        return False
        
    price_condition = last_row['close'] > last_row['ema']
    rsi_condition = last_row['rsi'] < RSI_OVERSOLD
    
    return price_condition and rsi_condition

def check_sell_signal(current_price: float, position_entry_price: float, has_position: bool) -> bool:
    """
    Evaluates sell conditions based on fixed take profit / stop loss levels.
    """
    if not has_position or position_entry_price <= 0:
        return False
        
    profit_pct = (current_price - position_entry_price) / position_entry_price
    
    if profit_pct >= TAKE_PROFIT_PCT:
        return True
    
    if profit_pct <= -STOP_LOSS_PCT:
        return True
        
    return False
