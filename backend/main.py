"""LAMBDA-Q public equity analytics API. Educational research, not live execution data."""
from datetime import datetime, timezone
from functools import lru_cache
from threading import Lock
import time
import numpy as np
import pandas as pd
import yfinance as yf
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

import os

app = FastAPI(title="LAMBDA-Q API", version="0.1.0")

origins = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "https://lambda-q-pi.vercel.app",
]

# Allow additional origins through environment variables
extra_origins = os.getenv("CORS_ORIGINS", "")
origins.extend(
    origin.strip()
    for origin in extra_origins.split(",")
    if origin.strip()
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_methods=["GET"],
    allow_headers=["*"],
)
ALLOWED = ("NVDA", "AMD", "MSFT", "GOOGL", "AMZN", "AVGO", "SPY", "META", "TSM", "ORCL")
PERIODS = ("3mo", "6mo", "1y", "2y", "5y")
_cache = {}
_lock = Lock()

@app.get("/api/health")
def health():
    return {"status": "ok", "utc": datetime.now(timezone.utc).isoformat()}

def fetch_prices(tickers, period):
    key = (tuple(tickers), period)
    with _lock:
        cached = _cache.get(key)
        if cached and time.time() - cached[0] < 300:
            return cached[1].copy(), cached[2]
    try:
        raw = yf.download(list(tickers), period=period, interval="1d", auto_adjust=True, progress=False, threads=False, timeout=15)
        if raw.empty:
            raise ValueError("Yahoo Finance returned no observations")
        if isinstance(raw.columns, pd.MultiIndex):
            prices = raw["Close"]
        else:
            prices = raw[["Close"]].rename(columns={"Close": tickers[0]})
        if isinstance(prices, pd.Series):
            prices = prices.to_frame(name=tickers[0])
        prices = prices.reindex(columns=list(tickers)).apply(pd.to_numeric, errors="coerce")
        prices = prices.dropna(how="all").ffill().dropna(how="any")
        if len(prices) < 15:
            raise ValueError("Insufficient aligned trading observations")
        timestamp = datetime.now(timezone.utc).isoformat()
        with _lock:
            _cache[key] = (time.time(), prices.copy(), timestamp)
        return prices, timestamp
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"Market data unavailable: {exc}") from exc

def finite(v):
    return round(float(v), 6) if pd.notna(v) and np.isfinite(v) else None

@app.get("/api/analytics")
def analytics(
    tickers: str = Query("NVDA,AMD,MSFT,GOOGL,AMZN,AVGO"),
    weights: str = Query(""),
    period: str = Query("1y"),
    risk_free: float = Query(0.04, ge=-0.1, le=0.3),
):
    symbols = [t.strip().upper() for t in tickers.split(",") if t.strip()]
    if not symbols or len(symbols) > 8 or len(set(symbols)) != len(symbols) or any(s not in ALLOWED for s in symbols):
        raise HTTPException(400, detail=f"Choose 1–8 unique symbols from {', '.join(ALLOWED)}")
    if period not in PERIODS:
        raise HTTPException(400, detail="Unsupported period")
    try:
        w = np.array([float(x) for x in weights.split(",")], dtype=float) if weights else np.ones(len(symbols))
    except ValueError:
        raise HTTPException(400, detail="Weights must be numeric")
    if len(w) != len(symbols) or not np.all(np.isfinite(w)) or np.any(w < 0) or w.sum() <= 0:
        raise HTTPException(400, detail="Weights must be nonnegative, finite, and sum to more than zero")
    w /= w.sum()
    prices, fetched_at = fetch_prices(symbols, period)
    rets = prices.pct_change().dropna()
    # Daily rebalanced constant-weight portfolio; zero fees and dividends reflected via adjusted prices.
    portfolio_rets = rets.dot(w)
    growth = (1 + portfolio_rets).cumprod()
    wealth = pd.concat([pd.Series([1.0], index=[prices.index[0]]), growth])
    peak = wealth.cummax()
    drawdown = wealth / peak - 1
    annual_ret = (float(wealth.iloc[-1]) ** (252 / len(rets))) - 1
    annual_vol = float(portfolio_rets.std(ddof=1) * np.sqrt(252))
    downside = np.minimum(portfolio_rets.to_numpy() - risk_free / 252, 0)
    downside_dev = float(np.sqrt(np.mean(downside ** 2)) * np.sqrt(252))
    sharpe = (annual_ret - risk_free) / annual_vol if annual_vol else np.nan
    sortino = (annual_ret - risk_free) / downside_dev if downside_dev else np.nan
    asset_growth = prices.div(prices.iloc[0]).mul(100)
    corr = rets.corr()
    points = []
    for date, value in wealth.items():
        i = prices.index.get_loc(date)
        points.append({"date": date.strftime("%Y-%m-%d"), "portfolio": finite(value * 100), "drawdown": finite(drawdown.loc[date] * 100), **{s: finite(asset_growth.iloc[i][s]) for s in symbols}})
    assets = []
    for s in symbols:
        sr = rets[s]
        ar = float((prices[s].iloc[-1] / prices[s].iloc[0]) ** (252 / len(rets)) - 1)
        assets.append({"ticker": s, "weight": finite(w[symbols.index(s)]), "return": finite(ar * 100), "volatility": finite(sr.std(ddof=1) * np.sqrt(252) * 100), "lastPrice": finite(prices[s].iloc[-1])})
    return {
        "tickers": symbols, "period": period, "riskFree": risk_free, "fetchedAt": fetched_at,
        "lastTradingDate": prices.index[-1].strftime("%Y-%m-%d"), "observations": len(rets),
        "metrics": {"totalReturn": finite((wealth.iloc[-1] - 1) * 100), "annualReturn": finite(annual_ret * 100), "volatility": finite(annual_vol * 100), "sharpe": finite(sharpe), "sortino": finite(sortino), "maxDrawdown": finite(drawdown.min() * 100)},
        "history": points, "assets": assets,
        "correlation": [{"x": x, "y": y, "value": finite(corr.loc[x, y])} for x in symbols for y in symbols],
        "methodology": "Adjusted daily close; 252-day annualization; daily constant-weight rebalancing; no fees, slippage or taxes; historical results only."
    }
