from binance.enums import SIDE_BUY, SIDE_SELL, ORDER_TYPE_MARKET
from exchange import ExchangeManager
from logger import log

def execute_market_buy(exchange: ExchangeManager, symbol: str, quantity: float) -> dict:
    """Executes a market buy order safely."""
    log.info(f"Executing MARKET BUY for {quantity} {symbol}")
    try:
        order = exchange.safe_api_call(
            exchange.client.create_order,
            symbol=symbol,
            side=SIDE_BUY,
            type=ORDER_TYPE_MARKET,
            quantity=quantity
        )
        return order
    except Exception as e:
        log.error(f"Failed to execute MARKET BUY: {e}")
        return None

def execute_market_sell(exchange: ExchangeManager, symbol: str, quantity: float) -> dict:
    """Executes a market sell order safely."""
    log.info(f"Executing MARKET SELL for {quantity} {symbol}")
    try:
        order = exchange.safe_api_call(
            exchange.client.create_order,
            symbol=symbol,
            side=SIDE_SELL,
            type=ORDER_TYPE_MARKET,
            quantity=quantity
        )
        return order
    except Exception as e:
        log.error(f"Failed to execute MARKET SELL: {e}")
        return None
