"""
Yahoo Finance data adapter for market data.

Tickers:
- CL=F: WTI Crude Oil Futures
- ^TNX: 10-Year Treasury Yield (returned as percentage, e.g., 4.5 = 4.5%)
- ^VIX: CBOE Volatility Index (proxy for MOVE when unavailable)
- ZEC-USD: Zcash
- BTC-USD: Bitcoin
- ETH-USD: Ethereum
"""

import yfinance as yf
import pandas as pd
from datetime import datetime, timedelta
import structlog

logger = structlog.get_logger()

TICKERS = {
    'oil_wti': 'CL=F',
    'yield_10y': '^TNX',
    'vix': '^VIX',
    'zec_usd': 'ZEC-USD',
    'btc_usd': 'BTC-USD',
    'eth_usd': 'ETH-USD',
}


def fetch_current_prices() -> dict:
    """
    Fetch current prices for all tracked tickers.

    Returns:
        dict with keys matching TICKERS keys and float values.
        Returns None for any ticker that fails to fetch.
    """
    results = {}
    ticker_list = list(TICKERS.values())

    try:
        # Fetch 2 days to handle weekends/holidays
        data = yf.download(
            ticker_list,
            period='2d',
            interval='1m',
            progress=False,
            threads=True,
        )

        if data.empty:
            logger.warning("yahoo_empty_response", msg="Market may be closed")
            return None

        # Get most recent close price for each ticker
        for name, ticker in TICKERS.items():
            try:
                if len(ticker_list) > 1:
                    price = data['Close'][ticker].dropna().iloc[-1]
                else:
                    price = data['Close'].dropna().iloc[-1]
                results[name] = float(price)
            except (KeyError, IndexError) as e:
                logger.warning("ticker_fetch_failed", ticker=ticker, error=str(e))
                results[name] = None

    except Exception as e:
        logger.error("yahoo_fetch_error", error=str(e))
        return None

    return results


def fetch_january_baseline(year: int = None) -> dict:
    """
    Fetch average prices for January of the given year.
    Used for the 10% rule calculation.

    Args:
        year: Year to fetch January data for. Defaults to current year.

    Returns:
        dict with average January prices for oil and gas proxies.
    """
    if year is None:
        year = datetime.now().year

    start_date = f"{year}-01-01"
    end_date = f"{year}-01-31"

    try:
        data = yf.download(
            ['CL=F'],  # Oil as gas proxy
            start=start_date,
            end=end_date,
            progress=False,
        )

        if data.empty:
            logger.warning("january_baseline_empty", year=year)
            return None

        return {
            'oil_january_avg': float(data['Close'].mean()),
            'baseline_year': year,
        }

    except Exception as e:
        logger.error("january_baseline_error", error=str(e))
        return None
