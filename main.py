import time
import sys
import pandas as pd
from config import SYMBOL, TIMEFRAME, LOOP_INTERVAL, API_KEY, API_SECRET
from exchange import ExchangeManager
from portfolio import PortfolioManager
from data import fetch_klines
from strategy import analyze_data, check_buy_signal, check_sell_signal
from risk import calculate_buy_quantity, validate_max_daily_loss, adjust_quantity_precision
from execution import execute_market_buy, execute_market_sell
from logger import log

def main():
    log.info("Starting CryptoBot Engine initialized...")
    
    if not API_KEY or not API_SECRET:
        log.error("API keys not set in environment or config.")
        sys.exit(1)
        
    # Set to False by default for production as requested. 
    # Read the README/instructions provided to learn how to test on Testnet.
    exchange = ExchangeManager(api_key=API_KEY, api_secret=API_SECRET, testnet=False)
    portfolio = PortfolioManager()
    
    log.info(f"Fetching symbol filters for {SYMBOL}...")
    try:
        filters = exchange.get_symbol_filters(SYMBOL)
        log.info(f"Filters established: {filters}")
    except Exception as e:
        log.error(f"Could not fetch symbol filters: {e}. Exiting.")
        sys.exit(1)
        
    log.info("Bot is running. Press Ctrl+C to stop.")
    
    while True:
        try:
            # 1. Evaluate Total Portfolio Value and Daily Loss
            usdt_balance = exchange.get_asset_balance("USDT")
            base_balance = exchange.get_asset_balance(SYMBOL.replace("USDT", ""))
            current_price = exchange.get_current_price(SYMBOL)
            
            total_value = usdt_balance + (base_balance * current_price)
            
            if not validate_max_daily_loss(portfolio, total_value):
                log.error("Daily loss limit exceeded. Stopping bot.")
                break
                
            # 2. Fetch Market Data & Compute Indicators
            df_raw = fetch_klines(exchange, SYMBOL, interval=TIMEFRAME)
            df_analyzed = analyze_data(df_raw)
            
            latest_price = df_analyzed.iloc[-1]['close']
            latest_ema = df_analyzed.iloc[-1]['ema']
            latest_rsi = df_analyzed.iloc[-1]['rsi']
            
            ema_str = f"{latest_ema:.4f}" if pd.notna(latest_ema) else "N/A"
            rsi_str = f"{latest_rsi:.2f}" if pd.notna(latest_rsi) else "N/A"
            
            log.info(
                f"Heartbeat | {SYMBOL} @ {latest_price:.4f} | "
                f"EMA(20): {ema_str} | RSI(14): {rsi_str} | "
                f"Position: {portfolio.has_open_position} | Realized PnL: ${portfolio.daily_realized_pnl:.2f}"
            )

            # 3. Strategy Analysis
            if not portfolio.has_open_position:
                if check_buy_signal(df_analyzed, portfolio.has_open_position):
                    log.info("BUY signal discovered! Invoking risk assessment.")
                    
                    qty_to_buy = calculate_buy_quantity(exchange, SYMBOL, filters)
                    
                    if qty_to_buy > 0:
                        order = execute_market_buy(exchange, SYMBOL, qty_to_buy)
                        if order:
                            avg_price = float(order.get('cummulativeQuoteQty', 0)) / float(order.get('executedQty', 1))
                            if avg_price <= 0:
                                avg_price = latest_price
                                
                            filled_qty = float(order.get('executedQty', qty_to_buy))
                            portfolio.open_position(price=avg_price, quantity=filled_qty)
                            log.info(f"Entry Successful: {filled_qty} at {avg_price:.4f}")
            else:
                if check_sell_signal(latest_price, portfolio.entry_price, portfolio.has_open_position):
                    log.info("SELL signal discovered! Trigerring exit.")
                    
                    # We sell what we hold
                    qty_to_sell = adjust_quantity_precision(portfolio.quantity, filters['stepSize'])
                    
                    order = execute_market_sell(exchange, SYMBOL, qty_to_sell)
                    if order:
                        avg_price = float(order.get('cummulativeQuoteQty', 0)) / float(order.get('executedQty', 1))
                        if avg_price <= 0:
                            avg_price = latest_price
                            
                        pnl = portfolio.close_position(exit_price=avg_price)
                        log.info(f"Exit Successful. Trade Realized PnL: ${pnl:.2f}")
                        
        except KeyboardInterrupt:
            log.info("Shutdown requested via KeyboardInterrupt.")
            break
        except Exception as e:
            log.error(f"Unexpected error in trading loop: {e}")
            
        time.sleep(LOOP_INTERVAL)
        
if __name__ == "__main__":
    main()
