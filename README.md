# Crypto Trading Bot

A production-grade, synchronous Binance Spot trading bot designed in Python. Built for low-risk, capital-preservation strategies suitable for small accounts.

## Overview

This project implements a single-threaded, highly structured trading engine. It continuously monitors the spot market, evaluates technical indicators, enforces strict risk rules, and executes market orders safely through the Binance API. It avoids websockets and asynchronous operations in favor of a simpler, deterministic loop.

## Architecture & Project Structure

The bot is strictly divided into specialized modules to enforce separation of concerns:

- `config.py`: Centralized configuration (API keys, strategy thresholds, risk limits). Uses `python-dotenv` for safe key management.
- `logger.py`: Provides structured, timestamped logging to both the console and a file (`trades.log`).
- `exchange.py`: A robust wrapper around the `python-binance` library. Handles safe API calls, retries, and extracts strict exchange rules (e.g., `LOT_SIZE`, `MIN_NOTIONAL`).
- `data.py`: Fetches recent klines/candlestick data and formats it into clean Pandas DataFrames.
- `indicators.py`: Uses the `ta` library to compute raw technical indicators (EMA, RSI) without internal strategy bias.
- `strategy.py`: Contains the pure, stateless numerical logic that triggers Buy and Sell signals according to our defined rules.
- `portfolio.py`: Local state management that tracks the current open position, entry prices, and aggregate daily PnL without needing a database.
- `risk.py`: The final gatekeeper. Applies dynamic position sizing, adjusts order precision to Binance's specific step sizes, validates minimum notional limits, and halts trading if the daily loss threshold is breached.
- `execution.py`: Handles the actual triggering of Market Buy/Sell orders via the API.
- `main.py`: The main control loop that orchestrates the flow of data every 30 seconds.

## Strategy Logic Explained

The bot operates on a **1-minute timeframe** by default, tracking a predefined basket of assets. It continuously calculates the **Normalized Average True Range (ATR)** of every symbol to rank them dynamically by volatility. It then evaluates two primary technical indicators to identify low-risk mean-reversion opportunities, checking the most volatile pairs first.

The two indicators are:

- **EMA(20)** (Exponential Moving Average): Analyzes the short-term trend direction over the last 20 closing periods. By placing more weight on recent price data, it quickly reacts to price movements.
- **RSI(14)** (Relative Strength Index): A momentum oscillator that measures the speed and change of price movements on a scale of 0 to 100 over the past 14 periods. A value below 35 indicates that the asset may be temporarily oversold.

### 1. Market Context Validation (Trend Filtering)

Before checking any buy triggers, the bot establishes the overarching market direction. It ensures the most recent closing price is strictly **above** the EMA(20). This step filters out bearish, downward trends. The bot refuses to attempt to "catch a falling knife"—it only buys into assets that are already proving upward momentum.

### 2. The Buy Trigger (Entering Undervalued Assets)

If the asset satisfies the upward trend rule, the bot then looks for a temporary dip or pullback in the price. It does this by checking the RSI(14).

Because the bot monitors multiple symbols simultaneously, it searches for entries in **descending order of volatility**. The bot enters a position on the first symbol where _all_ the following are true:

1. There is **no currently open position** (strictly no averaging down or pyramiding).
2. The current close price is strictly **above** the EMA(20).
3. The RSI(14) drops strictly **below 35** (Indicating the asset has experienced a sharp, short-term sell-off within its broader uptrend, making it mathematically undervalued and ripe for a bounce).

### 3. Execution and The Sell Trigger (Static Exits)

Once a position is opened, the bot enters a strict defensive mode. It caches the exact entry price and mathematically calculates static exits based on percentage change. It completely ignores EMA and RSI once a trade is active.

- **Take Profit (The Target)**: The bot issues a Market Sell if the price increases by **+0.6%** from the exact entry execution price. This is deliberately small—we aim for high probability, rapid scalping of capital rather than waiting for a full trend reversal.
- **Stop Loss (The Safety Net)**: The bot issues a Market Sell if the price decreases by **-0.8%** from the exact entry execution price. This ensures any bad trade pattern is instantly cut off before significant damage is done to the account balance.

## Risk Management

Capital preservation is the absolute priority:

- **Position Sizing**: The bot allocates a maximum of **80%** of your available USDT balance per trade.
- **Precision Correction**: Binance strictly enforces decimal precision for order sizes (`stepSize`). The bot automatically rounds down your order quantity to remain safe and valid.
- **Min Notional Guard**: It verifies that your allocated transaction amount meets Binance's minimum order value (e.g., usually 5 USDT for most Spot pairs). If it doesn't, the trade is safely rejected.
- **Max Daily Loss**: The bot tracks your cumulative Realized PnL. If your daily loss exceeds **2%** of your total estimated account value, it automatically shuts down the system to prevent further losses.

## How to Use

### 1. Prerequisites

You need Python 3 installed on your system.

Navigate to the project directory:

```bash
cd /home/keilevv/projects/cryptobot
```

_(Optional but recommended)_ Create and activate a virtual environment:

```bash
python3 -m venv venv
source venv/bin/activate
```

### 2. Install Dependencies

Install the required packages. Note that we've included `python-dotenv` as per the configuration setup.

```bash
pip install python-binance pandas ta python-dotenv
```

### 3. Configuration Setup

The bot relies on environment variables for API keys to ensure your keys are never hardcoded. Create a `.env` file in the root of the directory:

```bash
touch .env
```

Add your Binance API keys to the `.env` file:

```env
API_KEY=your_binance_api_key_here
API_SECRET=your_binance_api_secret_here
```

_(Tip: Make sure to add `.env` to your `.gitignore` to prevent leaking your keys if you push to GitHub!)_

### 4. Running the Bot

Execute the main script to start the bot. It will log its heartbeat to the console every 30 seconds and write all trade actions to `trades.log`.

```bash
python main.py
```

To stop the bot at any time, press `Ctrl+C` in your terminal. It will catch the termination signal and exit cleanly.

### 5. Running on Binance Testnet

Before trading with real money, it is highly recommended to test the bot using the Binance Spot Testnet.

1. Generate Testnet API keys at the [Binance Spot Testnet](https://testnet.binance.vision/).
2. Replace the keys in your `.env` file with these testnet keys.
3. Open `main.py` and change the initialization of the `ExchangeManager` on line `21` to set `testnet=True`:
   ```python
   exchange = ExchangeManager(api_key=API_KEY, api_secret=API_SECRET, testnet=True)
   ```
