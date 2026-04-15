# Trading Backtester

A full-stack algorithmic trading backtester. Pick a ticker, a date range, and a strategy — get back performance metrics and a full trade-by-trade breakdown, all visualized in a clean dark-mode UI.

**Backend:** FastAPI · Python · pandas · NumPy · Alpaca Markets API  
**Frontend:** React · Recharts · Axios

---

## Features

- **Three production-grade strategies** — SMA Crossover, RSI Mean Reversion, and Opening Range Breakout
- **BUY / SELL signal generation** — every entry and exit is timestamped and price-stamped
- **Key performance metrics** — total return %, win rate %, max drawdown %, and trade count
- **Interactive price chart** — trade signals plotted directly on the price series (green dots = BUY, red dots = SELL)
- **Full trade history table** — chronological log of every trade with date, action badge, and fill price
- **Live market data** — pulls real historical bars from Alpaca's data API (daily and 15-min intraday)

---

## Strategies

### SMA Crossover (daily bars)
Classic trend-following. Computes 50-day and 200-day simple moving averages on closing prices.

- **BUY** — Golden cross: 50 SMA crosses above 200 SMA
- **SELL** — Death cross: 50 SMA crosses below 200 SMA

Requires at least 200 trading days of history in the selected range.

### RSI Mean Reversion (daily bars)
Buys oversold recoveries and exits overbought exhaustion using a 14-period RSI.

- **BUY** — RSI crosses back above 30 (oversold → recovering)
- **SELL** — RSI crosses back below 70 (overbought → fading)

### Opening Range Breakout (15-min intraday bars)
Intraday strategy anchored to the first 9:30 AM ET candle of each session.

- **Opening range** — high and low of the first 15-minute candle define ORH / ORL
- **BUY** — price breaks above ORH, then retests and holds it (within 0.1% tolerance)
- **SELL** — close drops below ORL (stop), or end-of-session forced exit at 4:00 PM ET

---

## Tech Stack

| Layer | Technology |
|---|---|
| REST API | FastAPI + Uvicorn |
| Data manipulation | pandas, NumPy |
| Market data | Alpaca Markets (`alpaca-py`) |
| Config | python-dotenv |
| Frontend | React 18 |
| Charting | Recharts |
| HTTP client | Axios |

---

## Getting Started

### Prerequisites

- Python 3.12+
- Node.js 18+
- An [Alpaca Markets](https://alpaca.markets) account (free paper trading account works)

### 1. Clone the repo

```bash
git clone https://github.com/your-username/trading-backtester.git
cd trading-backtester
```

### 2. Configure environment variables

Create a `.env` file in the project root:

```
ALPACA_API_KEY=your_api_key_here
ALPACA_SECRET_KEY=your_secret_key_here
# Optional — omit to use the default Alpaca data endpoint
# ALPACA_BASE_URL=https://data.alpaca.markets
```

### 3. Start the backend

```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
uvicorn backend.main:app --reload
```

API runs at `http://localhost:8000`.

### 4. Start the frontend

```bash
cd frontend
npm install
npm start
```

UI runs at `http://localhost:3000`.

---

## API Reference

### `GET /api/strategies`
Returns the list of available strategies with id, name, and description.

```json
[
  {
    "id": "sma_crossover",
    "name": "SMA Crossover",
    "description": "Buys on a golden cross (50-day SMA crosses above 200-day SMA) and sells on a death cross."
  }
]
```

### `POST /api/backtest`
Runs a backtest and returns performance metrics and full trade list.

**Request body:**
```json
{
  "ticker": "AAPL",
  "start_date": "2023-01-01",
  "end_date": "2024-01-01",
  "strategy": "sma_crossover"
}
```

**Response:**
```json
{
  "ticker": "AAPL",
  "strategy": "sma_crossover",
  "total_return_pct": 18.43,
  "num_trades": 4,
  "win_rate": 75.0,
  "max_drawdown_pct": 12.61,
  "trades": [
    { "date": "2023-03-14", "action": "BUY",  "price": 152.59 },
    { "date": "2023-09-22", "action": "SELL", "price": 177.97 },
    { "date": "2023-10-05", "action": "BUY",  "price": 174.91 },
    { "date": "2024-01-01", "action": "SELL", "price": 185.64 }
  ]
}
```

### `GET /api/test-data`
Returns raw bar data for a ticker and date range — useful for verifying data feed connectivity before running a backtest.

```
GET /api/test-data?ticker=AAPL&start=2023-01-01&end=2024-01-01
```

---

## Project Structure

```
trading-backtester/
├── backend/
│   └── main.py          # FastAPI app — data fetching, strategies, metrics, endpoints
├── frontend/
│   └── src/
│       ├── App.js        # Main UI — form, chart, metrics, trade table
│       └── index.js      # React entry point
├── requirements.txt
└── .env                  # Not committed — add your Alpaca keys here
```

---

## Notes

- The SMA Crossover strategy requires at least 200 bars of history. Use a date range of 2+ years for reliable results.
- The ORB strategy uses 15-minute bars localized to the US/Eastern timezone. Pre-market and after-hours bars are automatically excluded.
- Alpaca's free data tier provides IEX data. For full SIP-consolidated data, a paid subscription is required.
