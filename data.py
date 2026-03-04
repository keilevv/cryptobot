import pandas as pd
from exchange import ExchangeManager
from logger import log

def fetch_klines(exchange: ExchangeManager, symbol: str, interval: str, limit: int = 100) -> pd.DataFrame:
    """
    Fetches kline data from the exchange and converts to a clean pandas DataFrame.
    """
    klines = exchange.safe_api_call(
        exchange.client.get_klines,
        symbol=symbol,
        interval=interval,
        limit=limit
    )
    
    df = pd.DataFrame(klines, columns=[
        'timestamp', 'open', 'high', 'low', 'close', 'volume',
        'close_time', 'quote_asset_volume', 'number_of_trades',
        'taker_buy_base', 'taker_buy_quote', 'ignore'
    ])
    
    for col in ['open', 'high', 'low', 'close', 'volume']:
        df[col] = df[col].astype(float)
        
    df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
    return df
