import time
import sys
import pandas as pd
from config import SYMBOLS, TIMEFRAME, LOOP_INTERVAL, API_KEY, API_SECRET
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
    
    log.info("Fetching symbol filters...")
    filters_map = {}
    try:
        for sym in SYMBOLS:
            filters_map[sym] = exchange.get_symbol_filters(sym)
        log.info(f"Filters established for {len(SYMBOLS)} symbols.")
    except Exception as e:
        log.error(f"Could not fetch symbol filters: {e}. Exiting.")
        sys.exit(1)
        
    log.info("Bot is running. Press Ctrl+C to stop.")
    
    while True:
        try:
            # 1. Evaluate Total Portfolio Value and Daily Loss
            usdt_balance = exchange.get_asset_balance("USDT")
            total_value = usdt_balance
            
            if portfolio.has_open_position:
                base_asset = portfolio.current_symbol.replace("USDT", "")
                base_balance = exchange.get_asset_balance(base_asset)
                current_price = exchange.get_current_price(portfolio.current_symbol)
                total_value += (base_balance * current_price)
                
            if not validate_max_daily_loss(portfolio, total_value):
                log.error("Daily loss limit exceeded. Stopping bot.")
                break
                
            # 2 & 3. Fetch Market Data & Strategy Analysis
            if portfolio.has_open_position:
                # Manage active position only
                active_sym = portfolio.current_symbol
                df_raw = fetch_klines(exchange, active_sym, interval=TIMEFRAME)
                df_analyzed = analyze_data(df_raw)
                
                latest_price = df_analyzed.iloc[-1]['close']
                log.info(f"Heartbeat | ACTIVE: {active_sym} @ {latest_price:.4f} | Realized PnL: ${portfolio.daily_realized_pnl:.2f}")

                if check_sell_signal(latest_price, portfolio.entry_price, portfolio.has_open_position):
                    log.info(f"SELL signal discovered for {active_sym}! Triggering exit.")
                    
                    qty_to_sell = adjust_quantity_precision(portfolio.quantity, filters_map[active_sym]['stepSize'])
                    
                    order = execute_market_sell(exchange, active_sym, qty_to_sell)
                    if order:
                        avg_price = float(order.get('cummulativeQuoteQty', 0)) / float(order.get('executedQty', 1))
                        if avg_price <= 0:
                            avg_price = latest_price
                            
                        pnl = portfolio.close_position(exit_price=avg_price)
                        log.info(f"Exit Successful. Trade Realized PnL: ${pnl:.2f}")
                        
            else:
                # No open position: scan basket and rank by volatility
                analyzed_symbols = []
                for sym in SYMBOLS:
                    try:
                        df_raw = fetch_klines(exchange, sym, interval=TIMEFRAME)
                        df_analyzed = analyze_data(df_raw)
                        latest_atr = df_analyzed.iloc[-1]['normalized_atr']
                        
                        if pd.notna(latest_atr):
                            analyzed_symbols.append({
                                'symbol': sym,
                                'df': df_analyzed,
                                'volatility': latest_atr,
                                'price': df_analyzed.iloc[-1]['close']
                            })
                    except Exception as e:
                        log.error(f"Error analyzing {sym}: {e}")
                
                # Rank descending by volatility
                analyzed_symbols.sort(key=lambda x: x['volatility'], reverse=True)
                
                if analyzed_symbols:
                    top_syms = ", ".join([f"{x['symbol']}({x['volatility']:.5f})" for x in analyzed_symbols[:3]])
                    log.info(f"Heartbeat | Scanning {len(analyzed_symbols)} pairs | Top Volatility: {top_syms} | Realized PnL: ${portfolio.daily_realized_pnl:.2f}")
                
                # Check for buys down the ranked list
                for item in analyzed_symbols:
                    sym = item['symbol']
                    df = item['df']
                    
                    if check_buy_signal(df, portfolio.has_open_position):
                        log.info(f"BUY signal discovered on {sym}! Invoking risk assessment.")
                        
                        qty_to_buy = calculate_buy_quantity(exchange, sym, filters_map[sym])
                        
                        if qty_to_buy > 0:
                            order = execute_market_buy(exchange, sym, qty_to_buy)
                            if order:
                                avg_price = float(order.get('cummulativeQuoteQty', 0)) / float(order.get('executedQty', 1))
                                if avg_price <= 0:
                                    avg_price = item['price']
                                    
                                filled_qty = float(order.get('executedQty', qty_to_buy))
                                portfolio.open_position(symbol=sym, price=avg_price, quantity=filled_qty)
                                log.info(f"Entry Successful: {filled_qty} {sym} at {avg_price:.4f}")
                                
                                # Break out of the loop since we now hold a position and only allow 1 at a time
                                break
                                                
        except KeyboardInterrupt:
            log.info("Shutdown requested via KeyboardInterrupt.")
            break
        except Exception as e:
            log.error(f"Unexpected error in trading loop: {e}")
            
        time.sleep(LOOP_INTERVAL)
        
if __name__ == "__main__":
    main()
