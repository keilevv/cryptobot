import time
from binance.client import Client
from binance.exceptions import BinanceAPIException, BinanceRequestException
from config import API_RETRY_CHALLENGES, API_RETRY_DELAY
from logger import log

class ExchangeManager:
    """Wrapper around the Binance Client handling safely API calls and configuration."""

    def __init__(self, api_key: str, api_secret: str, testnet: bool = False):
        self.client = Client(api_key, api_secret, testnet=testnet)
        
    def safe_api_call(self, func, *args, **kwargs):
        """Executes a Binance API call with retry mechanism."""
        for attempt in range(1, API_RETRY_CHALLENGES + 1):
            try:
                return func(*args, **kwargs)
            except (BinanceAPIException, BinanceRequestException) as e:
                log.error(f"API Error during {func.__name__} attempt {attempt}: {e}")
                if attempt == API_RETRY_CHALLENGES:
                    log.error(f"Max retries reached for {func.__name__}")
                    raise
                time.sleep(API_RETRY_DELAY)
            except Exception as e:
                log.error(f"Unexpected Error in {func.__name__}: {e}")
                raise

    def get_symbol_filters(self, symbol: str) -> dict:
        """Extracts required trading rules for a given symbol."""
        info = self.safe_api_call(self.client.get_symbol_info, symbol)
        if info is None:
            raise ValueError(f"Symbol {symbol} not found on exchange.")
            
        lot_size = None
        min_notional = None
        
        for f in info['filters']:
            if f['filterType'] == 'LOT_SIZE':
                lot_size = f
            elif f['filterType'] == 'NOTIONAL':
                min_notional = f
            elif f['filterType'] == 'MIN_NOTIONAL':
                min_notional = f
        
        if not lot_size or not min_notional:
            raise ValueError(f"Could not extract necessary filters for {symbol}")
            
        return {
            'stepSize': float(lot_size['stepSize']),
            'minNotional': float(min_notional.get('minNotional', min_notional.get('notional', 0)))
        }

    def get_asset_balance(self, asset: str) -> float:
        """Fetch free balance for a specific asset."""
        balance = self.safe_api_call(self.client.get_asset_balance, asset=asset)
        return float(balance['free'])

    def get_current_price(self, symbol: str) -> float:
        """Fetch the current market risk-adjusted price of a symbol."""
        ticker = self.safe_api_call(self.client.get_symbol_ticker, symbol=symbol)
        return float(ticker['price'])
