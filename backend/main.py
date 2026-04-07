import logging
import os
from datetime import date, datetime, time
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd
from alpaca.data.historical import StockHistoricalDataClient
from alpaca.data.requests import StockBarsRequest
from alpaca.data.timeframe import TimeFrame, TimeFrameUnit
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Literal

logging.basicConfig(level=logging.DEBUG, format="%(levelname)s | %(name)s | %(message)s")
log = logging.getLogger("backtester")

load_dotenv()

ALPACA_API_KEY = os.getenv("ALPACA_API_KEY")
ALPACA_SECRET_KEY = os.getenv("ALPACA_SECRET_KEY")
ALPACA_BASE_URL = os.getenv("ALPACA_BASE_URL")  # e.g. https://data.alpaca.markets

if not ALPACA_API_KEY or not ALPACA_SECRET_KEY:
    raise RuntimeError("ALPACA_API_KEY and ALPACA_SECRET_KEY must be set in .env")

alpaca_client = StockHistoricalDataClient(
    api_key=ALPACA_API_KEY,
    secret_key=ALPACA_SECRET_KEY,
    url_override=ALPACA_BASE_URL or None,
)

ET = ZoneInfo("America/New_York")

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# Models
# ---------------------------------------------------------------------------

class BacktestRequest(BaseModel):
    ticker: str
    start_date: date
    end_date: date
    strategy: Literal["sma_crossover", "rsi", "orb"]


class Trade(BaseModel):
    date: str
    action: Literal["BUY", "SELL"]
    price: float


class BacktestResult(BaseModel):
    ticker: str
    strategy: str
    total_return_pct: float
    num_trades: int
    win_rate: float
    max_drawdown_pct: float
    trades: list[Trade]


# ---------------------------------------------------------------------------
# Data fetching
# ---------------------------------------------------------------------------

def _normalize_bars(df: pd.DataFrame, ticker: str) -> pd.DataFrame:
    """Drop MultiIndex from alpaca-py response (present when a list was passed)."""
    if isinstance(df.index, pd.MultiIndex):
        df = df.xs(ticker.upper(), level="symbol")
    df.index = pd.to_datetime(df.index, utc=True)
    return df


def fetch_daily_data(ticker: str, start: date, end: date) -> pd.DataFrame:
    request = StockBarsRequest(
        symbol_or_symbols=ticker.upper(),
        timeframe=TimeFrame.Day,
        start=datetime.combine(start, time.min),
        end=datetime.combine(end, time.max),
    )
    log.debug("Fetching daily bars for %s from %s to %s", ticker, start, end)
    bars = alpaca_client.get_stock_bars(request)
    df = bars.df
    if df is None or df.empty:
        raise HTTPException(status_code=404, detail=f"No data found for ticker '{ticker}'")

    log.debug("Raw response — shape: %s, index type: %s", df.shape, type(df.index).__name__)
    df = _normalize_bars(df, ticker)
    df = df[["open", "high", "low", "close", "volume"]]

    log.debug("Normalized — rows: %d, columns: %s", len(df), df.columns.tolist())
    log.debug("Date range: %s → %s", df.index[0], df.index[-1])
    log.debug("First 5 rows:\n%s", df.head().to_string())

    # SMA sanity check
    sma50 = df["close"].rolling(50).mean()
    sma200 = df["close"].rolling(50).mean()
    first_valid_50 = sma50.first_valid_index()
    first_valid_200 = sma200.first_valid_index()
    log.debug(
        "SMA check — rows needed for SMA50: 50, SMA200: 200, total rows: %d | "
        "first valid SMA50: %s, first valid SMA200: %s",
        len(df), first_valid_50, first_valid_200,
    )
    if len(df) < 200:
        log.warning(
            "Only %d rows returned — SMA crossover needs at least 200 rows. "
            "Widen the date range or check the ticker/feed.",
            len(df),
        )

    return df


def fetch_intraday_data(ticker: str, start: date, end: date, minutes: int = 15) -> pd.DataFrame:
    request = StockBarsRequest(
        symbol_or_symbols=ticker.upper(),
        timeframe=TimeFrame(minutes, TimeFrameUnit.Minute),
        start=datetime.combine(start, time.min),
        end=datetime.combine(end, time.max),
    )
    bars = alpaca_client.get_stock_bars(request)
    df = bars.df
    if df is None or df.empty:
        raise HTTPException(status_code=404, detail=f"No intraday data found for ticker '{ticker}'")
    df = _normalize_bars(df, ticker)
    # Convert index to Eastern time for session logic
    df.index = df.index.tz_convert(ET)
    return df[["open", "high", "low", "close", "volume"]]


# ---------------------------------------------------------------------------
# Metrics
# ---------------------------------------------------------------------------

def compute_metrics(trades: list[dict], closes: np.ndarray) -> dict:
    if len(trades) < 2:
        return {"total_return_pct": 0.0, "win_rate": 0.0, "max_drawdown_pct": 0.0}

    pairs = []
    pending_buy = None
    for t in trades:
        if t["action"] == "BUY":
            pending_buy = t
        elif t["action"] == "SELL" and pending_buy:
            pairs.append((pending_buy["price"], t["price"]))
            pending_buy = None

    if not pairs:
        return {"total_return_pct": 0.0, "win_rate": 0.0, "max_drawdown_pct": 0.0}

    cumulative = 1.0
    wins = 0
    for buy_price, sell_price in pairs:
        r = (sell_price - buy_price) / buy_price
        cumulative *= (1 + r)
        if r > 0:
            wins += 1

    total_return_pct = (cumulative - 1) * 100
    win_rate = (wins / len(pairs)) * 100

    peak = closes[0]
    max_dd = 0.0
    for price in closes:
        if price > peak:
            peak = price
        dd = (peak - price) / peak
        if dd > max_dd:
            max_dd = dd

    return {
        "total_return_pct": round(total_return_pct, 2),
        "win_rate": round(win_rate, 2),
        "max_drawdown_pct": round(max_dd * 100, 2),
    }


# ---------------------------------------------------------------------------
# Strategies
# ---------------------------------------------------------------------------

def run_sma_crossover(df: pd.DataFrame) -> list[dict]:
    df = df.copy()
    df["sma50"] = df["close"].rolling(50).mean()
    df["sma200"] = df["close"].rolling(200).mean()
    df.dropna(inplace=True)

    trades = []
    in_position = False

    for i in range(1, len(df)):
        prev = df.iloc[i - 1]
        curr = df.iloc[i]

        golden_cross = prev["sma50"] <= prev["sma200"] and curr["sma50"] > curr["sma200"]
        death_cross = prev["sma50"] >= prev["sma200"] and curr["sma50"] < curr["sma200"]

        if golden_cross and not in_position:
            trades.append({"date": str(curr.name.date()), "action": "BUY", "price": round(float(curr["close"]), 2)})
            in_position = True
        elif death_cross and in_position:
            trades.append({"date": str(curr.name.date()), "action": "SELL", "price": round(float(curr["close"]), 2)})
            in_position = False

    if in_position:
        last = df.iloc[-1]
        trades.append({"date": str(last.name.date()), "action": "SELL", "price": round(float(last["close"]), 2)})

    return trades


def run_rsi(df: pd.DataFrame, period: int = 14, oversold: int = 30, overbought: int = 70) -> list[dict]:
    df = df.copy()
    delta = df["close"].diff()
    gain = delta.clip(lower=0).rolling(period).mean()
    loss = (-delta.clip(upper=0)).rolling(period).mean()
    rs = gain / loss.replace(0, np.nan)
    df["rsi"] = 100 - (100 / (1 + rs))
    df.dropna(inplace=True)

    trades = []
    in_position = False

    for i in range(1, len(df)):
        prev = df.iloc[i - 1]
        curr = df.iloc[i]

        crossed_up = prev["rsi"] < oversold and curr["rsi"] >= oversold
        crossed_down = prev["rsi"] > overbought and curr["rsi"] <= overbought

        if crossed_up and not in_position:
            trades.append({"date": str(curr.name.date()), "action": "BUY", "price": round(float(curr["close"]), 2)})
            in_position = True
        elif crossed_down and in_position:
            trades.append({"date": str(curr.name.date()), "action": "SELL", "price": round(float(curr["close"]), 2)})
            in_position = False

    if in_position:
        last = df.iloc[-1]
        trades.append({"date": str(last.name.date()), "action": "SELL", "price": round(float(last["close"]), 2)})

    return trades


def run_orb(df: pd.DataFrame) -> list[dict]:
    """
    Opening Range Breakout (15-min bars, NY session).

    Entry: price breaks above the opening range high (first 15-min candle of the day),
           then retests the ORH from above (bar low touches ORH and bar closes above it).
    Exit:  bar close drops below the opening range low, OR end of regular session.
    """
    MARKET_OPEN = time(9, 30)
    MARKET_CLOSE = time(16, 0)
    RETEST_TOLERANCE = 0.001  # 0.1% — how close the low must come to ORH to count as a retest

    trades = []

    # Group bars by calendar date in ET
    df["_date"] = df.index.date

    for day, day_df in df.groupby("_date"):
        # Only look at regular session bars (9:30–16:00 ET)
        session = day_df.between_time(MARKET_OPEN, MARKET_CLOSE)
        if len(session) < 2:
            continue

        # First bar defines the opening range (9:30–9:45 candle)
        or_bar = session.iloc[0]
        orh = float(or_bar["high"])
        orl = float(or_bar["low"])

        state = "WATCHING"  # → BROKEN_OUT → IN_POSITION → DONE
        entry_price = None

        for i in range(1, len(session)):
            bar = session.iloc[i]
            ts = bar.name.strftime("%Y-%m-%d %H:%M")
            bar_close = float(bar["close"])
            bar_low = float(bar["low"])
            is_last_bar = i == len(session) - 1

            if state == "WATCHING":
                # Look for a bar that closes above the opening range high
                if bar_close > orh:
                    state = "BROKEN_OUT"

            elif state == "BROKEN_OUT":
                # Look for a retest: bar low comes back to within tolerance of ORH
                # and the bar closes above ORH (level held)
                retested = bar_low <= orh * (1 + RETEST_TOLERANCE)
                held = bar_close > orh
                if retested and held:
                    entry_price = round(bar_close, 2)
                    trades.append({"date": ts, "action": "BUY", "price": entry_price})
                    state = "IN_POSITION"
                elif bar_close < orl:
                    # Failed before retest entry — abandon this day
                    state = "DONE"

            elif state == "IN_POSITION":
                exit_price = None
                if bar_close < orl:
                    # Stop: price closed below the opening range low
                    exit_price = round(bar_close, 2)
                elif is_last_bar:
                    # End-of-day exit
                    exit_price = round(bar_close, 2)

                if exit_price is not None:
                    trades.append({"date": ts, "action": "SELL", "price": exit_price})
                    state = "DONE"

    return trades


# ---------------------------------------------------------------------------
# Strategy registry
# ---------------------------------------------------------------------------

STRATEGIES = {
    "sma_crossover": {
        "id": "sma_crossover",
        "name": "SMA Crossover",
        "description": "Buys on a golden cross (50-day SMA crosses above 200-day SMA) and sells on a death cross.",
    },
    "rsi": {
        "id": "rsi",
        "name": "RSI",
        "description": "Buys when RSI crosses above 30 (oversold recovery) and sells when RSI crosses below 70 (overbought exit).",
    },
    "orb": {
        "id": "orb",
        "name": "Opening Range Breakout",
        "description": (
            "Uses 15-min bars. Defines the opening range from the first 9:30 AM ET candle. "
            "Buys when price breaks above the ORH and retests it from above. "
            "Sells on a close below the ORL or at end of session."
        ),
    },
}


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@app.get("/api/test-data")
def test_data(
    ticker: str = Query(..., description="Ticker symbol, e.g. AAPL"),
    start: date = Query(default=date(2023, 1, 1)),
    end: date = Query(default=date(2023, 12, 31)),
):
    """
    Returns raw daily bar data from Alpaca for a given ticker and date range.
    Useful for verifying that data is coming through before running a backtest.
    """
    df = fetch_daily_data(ticker.upper(), start, end)
    sma50 = df["close"].rolling(50).mean()
    sma200 = df["close"].rolling(200).mean()

    return {
        "ticker": ticker.upper(),
        "start": str(start),
        "end": str(end),
        "row_count": len(df),
        "columns": df.columns.tolist(),
        "date_range": {"first": str(df.index[0]), "last": str(df.index[-1])},
        "first_5_rows": df.head().reset_index().rename(columns={"index": "timestamp"}).to_dict(orient="records"),
        "last_5_rows": df.tail().reset_index().rename(columns={"index": "timestamp"}).to_dict(orient="records"),
        "sma_check": {
            "rows_needed_for_sma50": 50,
            "rows_needed_for_sma200": 200,
            "total_rows": len(df),
            "sufficient_for_sma_crossover": len(df) >= 200,
            "first_valid_sma50": str(sma50.first_valid_index()),
            "first_valid_sma200": str(sma200.first_valid_index()),
            "latest_sma50": round(float(sma50.iloc[-1]), 4) if not pd.isna(sma50.iloc[-1]) else None,
            "latest_sma200": round(float(sma200.iloc[-1]), 4) if not pd.isna(sma200.iloc[-1]) else None,
        },
    }


@app.get("/api/strategies")
def get_strategies():
    return list(STRATEGIES.values())


@app.post("/api/backtest", response_model=BacktestResult)
def run_backtest(req: BacktestRequest):
    if req.start_date >= req.end_date:
        raise HTTPException(status_code=422, detail="start_date must be before end_date")

    ticker = req.ticker.upper()

    if req.strategy == "orb":
        df = fetch_intraday_data(ticker, req.start_date, req.end_date, minutes=15)
        trades = run_orb(df)
        closes = df["close"].values
    else:
        df = fetch_daily_data(ticker, req.start_date, req.end_date)
        if req.strategy == "sma_crossover":
            trades = run_sma_crossover(df)
        else:  # rsi
            trades = run_rsi(df)
        closes = df["close"].values

    metrics = compute_metrics(trades, closes)

    return BacktestResult(
        ticker=ticker,
        strategy=req.strategy,
        total_return_pct=metrics["total_return_pct"],
        num_trades=len(trades),
        win_rate=metrics["win_rate"],
        max_drawdown_pct=metrics["max_drawdown_pct"],
        trades=[Trade(**t) for t in trades],
    )
