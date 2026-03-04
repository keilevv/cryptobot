import os
from dotenv import load_dotenv, dotenv_values 

# loading variables from .env file
load_dotenv()

# API Keys
API_KEY = os.getenv("API_KEY", "")
API_SECRET = os.getenv("API_SECRET", "")

# Strategy Configuration
SYMBOLS = ["DOGEUSDT", "BTCUSDT", "ETHUSDT", "SOLUSDT", "XRPUSDT"]
TIMEFRAME = "1m"
EMA_PERIOD = 20
RSI_PERIOD = 14
RSI_OVERSOLD = 35
VOLATILITY_PERIOD = 14

# Trade execution parameters
TAKE_PROFIT_PCT = 0.006  # +0.6%
STOP_LOSS_PCT = 0.008    # -0.8%

# Risk Management
TRADE_ALLOCATION_PCT = 0.80  # 80% of available USDT per trade
MAX_DAILY_LOSS_PCT = 0.02    # 2% max daily loss relative to account value

# Application configuration
API_RETRY_CHALLENGES = 3
API_RETRY_DELAY = 1  # Seconds
LOOP_INTERVAL = 30   # Seconds

LOG_FILE = "trades.log"
