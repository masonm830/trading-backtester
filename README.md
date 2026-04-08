# Algorithmic Trading Backtester

A full-stack web application for backtesting algorithmic trading strategies against real historical market data. Configure a strategy, select a ticker and date range, and instantly see performance metrics, a full trade history, and an interactive price chart with buy/sell signals.

## Features

- **SMA Crossover** — signal generation based on short and long simple moving average crossovers
- **RSI Mean Reversion** — trade entries and exits driven by overbought/oversold RSI thresholds
- **Opening Range Breakout (ORB)** — captures momentum breakouts from the opening range
- **Real market data** via the Alpaca Markets API
- **Performance metrics** — total return, win rate, and max drawdown
- **Trade history table** — full log of every buy and sell with date and price
- **Interactive charts** — price line with buy/sell signal overlays powered by Recharts

## Tech Stack

| Layer | Technology |
|---|---|
| Backend | Python, FastAPI |
| Market Data | Alpaca Markets API |
| Data Processing | pandas, numpy |
| Frontend | React |
| Charting | Recharts |
| HTTP Client | axios |

## Setup

### 1. Clone the repository

```bash
git clone https://github.com/your-username/trading-backtester.git
cd trading-backtester
```

### 2. Create and activate a virtual environment

```bash
python -m venv venv

# macOS / Linux
source venv/bin/activate

# Windows
venv\Scripts\activate
```

### 3. Install Python dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file in the project root:

```env
ALPACA_API_KEY=your_alpaca_api_key
ALPACA_SECRET_KEY=your_alpaca_secret_key
ALPACA_BASE_URL=https://paper-api.alpaca.markets
```

> Get free API keys at [alpaca.markets](https://alpaca.markets). Paper trading keys work for historical data.

### 5. Start the backend

```bash
uvicorn main:app --reload
```

The API will be available at `http://localhost:8000`.

### 6. Start the frontend

```bash
cd frontend
npm install
npm start
```

The app will open at `http://localhost:3000`.

## Usage

1. Open `http://localhost:3000` in your browser
2. Enter a **ticker symbol** (e.g. `AAPL`, `TSLA`, `SPY`)
3. Select a **start date** and **end date** for the backtest window
4. Choose a **strategy** from the dropdown
5. Click **Run Backtest**

Results are displayed immediately below the form:

- **Performance Summary** — total return, number of trades, win rate, and max drawdown
- **Price Chart** — full price history with green dots marking buy signals and red dots marking sell signals
- **Trade History** — a sortable table of every executed trade with date, action, and fill price
