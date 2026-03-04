import math
from config import TRADE_ALLOCATION_PCT, MAX_DAILY_LOSS_PCT
from portfolio import PortfolioManager
from exchange import ExchangeManager
from logger import log

def adjust_quantity_precision(quantity: float, step_size: float) -> float:
    """
    Adjusts the trade quantity to adhere to the exchange stepSize.
    Always rounds down to ensure we do not exceed available funds.
    """
    precision = int(round(-math.log(step_size, 10), 0))
    if precision < 0:
        precision = 0
    factor = 10 ** precision
    return math.floor(quantity * factor) / factor

def validate_max_daily_loss(portfolio: PortfolioManager, account_value: float) -> bool:
    """
    If daily realized loss exceeds configured % of total account value, return False.
    """
    if portfolio.daily_realized_pnl < 0:
        loss_pct = abs(portfolio.daily_realized_pnl) / account_value
        if loss_pct >= MAX_DAILY_LOSS_PCT:
            log.warning(f"Max daily loss exceeded: {loss_pct*100:.2f}%. Trading stopped.")
            return False
    return True

def calculate_buy_quantity(exchange: ExchangeManager, symbol: str, filters: dict) -> float:
    """
    Determines order quantity dynamically based on risk parameters:
    1. Check available USDT
    2. Apply trade allocation percentage
    3. Adjust precision based on stepSize
    4. Guard against min notional violation
    """
    usdt_balance = exchange.get_asset_balance('USDT')
    if usdt_balance <= 0.0:
        log.warning("Insufficient USDT balance.")
        return 0.0
        
    current_price = exchange.get_current_price(symbol)
    if current_price <= 0.0:
        return 0.0
        
    allocated_usdt = usdt_balance * TRADE_ALLOCATION_PCT
    notional = allocated_usdt
    
    if notional < filters['minNotional']:
        log.warning(f"Allocated value {notional:.2f} is less than MIN_NOTIONAL {filters['minNotional']:.2f}")
        return 0.0
        
    raw_qty = allocated_usdt / current_price
    adjusted_qty = adjust_quantity_precision(raw_qty, filters['stepSize'])
    
    # Final check post-rounding for MIN_NOTIONAL
    if (adjusted_qty * current_price) < filters['minNotional']:
        log.warning("Quantity after rounding falls below MIN_NOTIONAL.")
        return 0.0
        
    return adjusted_qty
