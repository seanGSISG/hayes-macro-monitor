"""
FRED (Federal Reserve Economic Data) adapter.

Key Series:
- MOVE: ICE BofA MOVE Index (bond market volatility)
- DGS10: 10-Year Treasury Constant Maturity Rate
- GASREGW: US Regular All Formulations Retail Gasoline Prices (Weekly)
"""

import os
from datetime import datetime, timedelta
import structlog

logger = structlog.get_logger()

# Optional dependency - gracefully handle missing API key
try:
    from fredapi import Fred
    FRED_AVAILABLE = True
except ImportError:
    FRED_AVAILABLE = False
    logger.warning("fredapi_not_installed", msg="FRED data source unavailable")


SERIES = {
    'move_index': 'MOVE',          # ICE BofA MOVE Index
    'yield_10y_fred': 'DGS10',     # 10-Year Treasury Rate
    'gas_price_retail': 'GASREGW', # Weekly retail gas price
}


def get_fred_client():
    """Initialize FRED client with API key from environment."""
    api_key = os.getenv('FRED_API_KEY')
    if not api_key:
        logger.warning("fred_api_key_missing")
        return None
    if not FRED_AVAILABLE:
        return None
    return Fred(api_key=api_key)


def fetch_move_index() -> float:
    """
    Fetch the latest MOVE Index value.

    The MOVE Index measures US Treasury bond market volatility.
    Hayes identifies 140+ as elevated, 172 as panic level.

    Returns:
        float: Latest MOVE Index value, or None if unavailable.
    """
    client = get_fred_client()
    if not client:
        return None

    try:
        # MOVE Index updates daily, fetch last 7 days to ensure we get data
        end_date = datetime.now()
        start_date = end_date - timedelta(days=7)

        data = client.get_series(
            'MOVE',
            observation_start=start_date,
            observation_end=end_date,
        )

        if data.empty:
            logger.warning("move_index_empty")
            return None

        return float(data.dropna().iloc[-1])

    except Exception as e:
        logger.error("move_index_error", error=str(e))
        return None


def fetch_gas_price() -> float:
    """
    Fetch the latest US retail gasoline price.

    Used for the 10% rule: if gas rises 10%+ from January baseline
    in the three months preceding an election, incumbents lose.

    Returns:
        float: Latest gas price in USD/gallon, or None if unavailable.
    """
    client = get_fred_client()
    if not client:
        return None

    try:
        end_date = datetime.now()
        start_date = end_date - timedelta(days=14)  # Weekly data

        data = client.get_series(
            'GASREGW',
            observation_start=start_date,
            observation_end=end_date,
        )

        if data.empty:
            logger.warning("gas_price_empty")
            return None

        return float(data.dropna().iloc[-1])

    except Exception as e:
        logger.error("gas_price_error", error=str(e))
        return None


def fetch_january_gas_baseline(year: int = None) -> float:
    """
    Fetch average January gas price for baseline comparison.

    Args:
        year: Year to fetch. Defaults to current year.

    Returns:
        float: Average January gas price, or None if unavailable.
    """
    client = get_fred_client()
    if not client:
        return None

    if year is None:
        year = datetime.now().year

    try:
        start_date = f"{year}-01-01"
        end_date = f"{year}-01-31"

        data = client.get_series(
            'GASREGW',
            observation_start=start_date,
            observation_end=end_date,
        )

        if data.empty:
            logger.warning("january_gas_empty", year=year)
            return None

        return float(data.mean())

    except Exception as e:
        logger.error("january_gas_error", error=str(e))
        return None
