# Hayes Macro Monitor

A self-hosted dashboard implementing Arthur Hayes' macro trading framework for monitoring crypto risk-on/risk-off conditions.

Based on the analysis from Hayes' ["Suavemente" thesis](https://cryptohayes.substack.com/) (January 2026), this system tracks the key signals that indicate whether macro conditions support continued money printing (risk-on for crypto) or signal potential credit slowdowns (risk-off).

## Overview

The core thesis: when oil prices stay flat/falling, Treasury yields remain below critical thresholds, and bond market volatility is low, central banks can continue expanding credit—creating favorable conditions for Bitcoin and crypto assets.

This monitor tracks these conditions in real-time and alerts when entering "danger zone" territory.

## Key Signals

| Signal | Threshold | Implication |
|--------|-----------|-------------|
| **10Y Treasury Yield** | >= 4.8% danger, >= 5.0% critical | Fed pressure increasing, credit slowdown |
| **MOVE Index** | >= 140 elevated, >= 172 panic | Bond volatility; panic = policy reversal imminent |
| **Gas 10% Rule** | +10% from January baseline | Election predictor—incumbent party at risk |
| **ZEC/BTC Ratio** | Trend indicator | Privacy narrative beta play |
| **WTI Oil** | Trend indicator | Must stay flat/falling for continued printing |

## Architecture

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│   Yahoo Finance │     │    FRED API     │     │   Data Fetcher  │
│   (Real-time)   │     │    (Daily)      │     │   (Python)      │
└────────┬────────┘     └────────┬────────┘     └────────┬────────┘
         │                       │                       │
         └───────────────────────┼───────────────────────┘
                                 │
                                 ▼
                    ┌────────────────────────┐
                    │       InfluxDB         │
                    │   (Time-series DB)     │
                    └────────────┬───────────┘
                                 │
                                 ▼
                    ┌────────────────────────┐
                    │        Grafana         │
                    │     (Dashboards)       │
                    └────────────────────────┘
```

**Services:**
- **InfluxDB 2.7** — Time-series database for market data storage
- **Grafana 10.2.3** — Visualization and alerting dashboard
- **Python Fetcher** — Data collection service with signal calculations

## Quick Start

### Prerequisites

- Docker and Docker Compose
- (Optional) [FRED API key](https://fred.stlouisfed.org/docs/api/api_key.html) for MOVE Index data

### Installation

```bash
# Clone the repository
git clone https://github.com/seanGSISG/hayes-macro-monitor.git
cd hayes-macro-monitor

# Run setup script (generates secure credentials)
chmod +x scripts/setup.sh
./scripts/setup.sh

# Or manually configure
cp .env.example .env
# Edit .env with your credentials
docker compose up -d --build
```

### Access

- **Grafana Dashboard:** http://localhost:3000
- **InfluxDB UI:** http://localhost:8086

Default credentials are generated during setup or configured in `.env`.

## Configuration

Copy `.env.example` to `.env` and configure:

```bash
# InfluxDB
INFLUXDB_ADMIN_USER=admin
INFLUXDB_ADMIN_PASSWORD=<secure-password>
INFLUXDB_ORG=hayes-monitor
INFLUXDB_BUCKET=macro_signals
INFLUXDB_ADMIN_TOKEN=<secure-token>

# Grafana
GF_SECURITY_ADMIN_USER=admin
GF_SECURITY_ADMIN_PASSWORD=<secure-password>

# FRED API (optional, enables MOVE Index)
FRED_API_KEY=<your-api-key>

# Fetch interval (seconds)
FETCH_INTERVAL_SECONDS=60
LOG_LEVEL=INFO
```

### Generate Secure Credentials

```bash
# Generate password
openssl rand -base64 24 | tr -dc 'a-zA-Z0-9' | head -c 32

# Generate token
openssl rand -hex 32
```

## Data Sources

| Data | Source | Frequency | Notes |
|------|--------|-----------|-------|
| WTI Oil (CL=F) | Yahoo Finance | Real-time | Futures contract |
| 10Y Yield (^TNX) | Yahoo Finance | Real-time | Treasury yield |
| BTC, ETH, ZEC | Yahoo Finance | Real-time | USD pairs |
| VIX (^VIX) | Yahoo Finance | Real-time | Volatility index |
| MOVE Index | FRED API | Daily | Requires API key |
| Gas Prices | FRED API | Weekly | US retail average |

## Signal Logic

The system calculates a composite **Danger Zone** status based on:

```
Danger Zone = (Yield >= 4.8%) OR (MOVE >= 172) OR (Gas +10% from January)
```

### Interpretation

| Condition | Status | Action |
|-----------|--------|--------|
| Low yields + Low MOVE + Flat oil | **All Clear** | Risk-on: favorable for BTC/crypto |
| Yields approaching 5% | **Elevated** | Reduce exposure |
| MOVE >= 140 | **Caution** | Bond volatility elevated |
| MOVE >= 172 | **Panic** | Expect policy reversal, potential bottom |
| Gas +10% YTD | **Political Risk** | Election volatility incoming |

## Operations

### View Logs

```bash
docker compose logs -f fetcher    # Data fetcher logs
docker compose logs -f influxdb   # Database logs
docker compose logs -f grafana    # Dashboard logs
```

### Restart Services

```bash
docker compose restart fetcher    # After config change
docker compose down && docker compose up -d --build  # Full rebuild
```

### Backup Data

```bash
./scripts/backup.sh
```

### Update Images

```bash
docker compose pull
docker compose up -d
```

## Project Structure

```
hayes-macro-monitor/
├── app/
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── main.py              # Entry point
│   ├── signals.py           # Signal calculations
│   ├── sources/
│   │   ├── yahoo.py         # Yahoo Finance adapter
│   │   └── fred.py          # FRED API adapter
│   └── tests/
│       └── test_signals.py  # Unit tests
├── grafana/
│   └── provisioning/        # Auto-provisioned dashboards
├── scripts/
│   ├── setup.sh             # Initial setup
│   └── backup.sh            # Data backup
├── docker-compose.yml
├── .env.example
└── CLAUDE.md
```

## Testing

```bash
cd app
pip install pytest
pytest tests/ -v
```

## Resource Usage

- **CPU:** < 1% (fetches every 60 seconds)
- **RAM:** ~500MB total (InfluxDB + Grafana + Python)
- **Storage:** ~10MB/month for time-series data

## References

- [Arthur Hayes - Suavemente](https://cryptohayes.substack.com/) — Source thesis
- [FRED API Documentation](https://fred.stlouisfed.org/docs/api/fred/)
- [InfluxDB Documentation](https://docs.influxdata.com/influxdb/v2/)
- [Grafana Documentation](https://grafana.com/docs/)

## License

MIT
