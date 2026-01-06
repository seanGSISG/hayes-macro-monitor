"""
Hayes Macro Monitor - Data Fetcher Service

Fetches market data from multiple sources and writes to InfluxDB
for visualization in Grafana.

Data Sources:
- Yahoo Finance: Oil, yields, crypto prices
- FRED: MOVE Index, gas prices (requires API key)

Update Frequency:
- Market data: Every 60 seconds (configurable)
- January baselines: Once per day at midnight
"""

import os
import sys
import time
from datetime import datetime, timezone
import structlog
from influxdb_client import InfluxDBClient, Point
from influxdb_client.client.write_api import SYNCHRONOUS

from sources.yahoo import fetch_current_prices, fetch_january_baseline
from sources.fred import fetch_move_index, fetch_gas_price, fetch_january_gas_baseline
from signals import calculate_all_signals

# Configure structured logging
structlog.configure(
    processors=[
        structlog.stdlib.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.JSONRenderer(),
    ],
    wrapper_class=structlog.BoundLogger,
    context_class=dict,
    logger_factory=structlog.PrintLoggerFactory(),
)
logger = structlog.get_logger()


# Configuration from environment
INFLUXDB_URL = os.getenv('INFLUXDB_URL', 'http://localhost:8086')
INFLUXDB_TOKEN = os.getenv('INFLUXDB_TOKEN')
INFLUXDB_ORG = os.getenv('INFLUXDB_ORG', 'hayes-monitor')
INFLUXDB_BUCKET = os.getenv('INFLUXDB_BUCKET', 'macro_signals')
FETCH_INTERVAL = int(os.getenv('FETCH_INTERVAL_SECONDS', '60'))


class MacroMonitor:
    """Main monitoring service."""

    def __init__(self):
        self.client = None
        self.write_api = None
        self.baselines = {}
        self.last_baseline_date = None

    def connect_influxdb(self) -> bool:
        """Establish connection to InfluxDB."""
        try:
            self.client = InfluxDBClient(
                url=INFLUXDB_URL,
                token=INFLUXDB_TOKEN,
                org=INFLUXDB_ORG,
            )
            self.write_api = self.client.write_api(write_options=SYNCHRONOUS)

            # Verify connection
            health = self.client.health()
            if health.status == "pass":
                logger.info("influxdb_connected", url=INFLUXDB_URL)
                return True
            else:
                logger.error("influxdb_unhealthy", status=health.status)
                return False

        except Exception as e:
            logger.error("influxdb_connection_failed", error=str(e))
            return False

    def update_baselines(self, force: bool = False):
        """
        Update January baseline values.
        Called once per day or on startup.
        """
        today = datetime.now().date()

        if not force and self.last_baseline_date == today:
            return  # Already updated today

        logger.info("updating_baselines", year=today.year)

        # Yahoo Finance oil baseline
        yahoo_baseline = fetch_january_baseline(today.year)
        if yahoo_baseline:
            self.baselines.update(yahoo_baseline)

        # FRED gas baseline
        gas_baseline = fetch_january_gas_baseline(today.year)
        if gas_baseline:
            self.baselines['gas_january_baseline'] = gas_baseline

        self.last_baseline_date = today
        logger.info("baselines_updated", baselines=self.baselines)

    def fetch_all_data(self) -> dict:
        """Fetch data from all sources."""
        data = {}

        # Yahoo Finance data
        yahoo_data = fetch_current_prices()
        if yahoo_data:
            data.update(yahoo_data)

        # FRED data (optional, requires API key)
        move = fetch_move_index()
        if move is not None:
            data['move_index'] = move

        gas = fetch_gas_price()
        if gas is not None:
            data['gas_price'] = gas

        return data

    def write_signals(self, signals: dict):
        """Write calculated signals to InfluxDB."""
        if not signals:
            logger.warning("no_signals_to_write")
            return

        try:
            point = Point("market_signals")

            for key, value in signals.items():
                if value is not None:
                    point = point.field(key, float(value))

            point = point.time(datetime.now(timezone.utc))

            self.write_api.write(bucket=INFLUXDB_BUCKET, org=INFLUXDB_ORG, record=point)
            logger.info("signals_written", count=len(signals))

        except Exception as e:
            logger.error("write_failed", error=str(e))

    def run_once(self):
        """Execute one fetch-calculate-write cycle."""
        # Update baselines if needed (daily)
        self.update_baselines()

        # Fetch raw market data
        market_data = self.fetch_all_data()
        if not market_data:
            logger.warning("no_market_data", msg="Markets may be closed")
            return

        # Calculate signals
        signals = calculate_all_signals(market_data, self.baselines)

        # Write to InfluxDB
        self.write_signals(signals)

        # Log summary
        logger.info(
            "cycle_complete",
            oil=market_data.get('oil_wti'),
            yield_10y=market_data.get('yield_10y'),
            move=market_data.get('move_index'),
            zec_btc=signals.get('zec_btc_ratio'),
            danger_zone=signals.get('danger_zone'),
        )

    def run(self):
        """Main run loop."""
        logger.info(
            "starting_monitor",
            influxdb_url=INFLUXDB_URL,
            fetch_interval=FETCH_INTERVAL,
        )

        # Wait for InfluxDB to be ready
        retries = 0
        while not self.connect_influxdb():
            retries += 1
            if retries > 10:
                logger.error("influxdb_connection_exhausted")
                sys.exit(1)
            logger.info("waiting_for_influxdb", retry=retries)
            time.sleep(5)

        # Initial baseline fetch
        self.update_baselines(force=True)

        # Main loop
        while True:
            try:
                self.run_once()
            except Exception as e:
                logger.error("run_cycle_error", error=str(e))

            time.sleep(FETCH_INTERVAL)


if __name__ == "__main__":
    monitor = MacroMonitor()
    monitor.run()
