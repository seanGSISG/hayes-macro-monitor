"""
Hayes Macro Signal Calculations

Signal Framework (from "Suavemente" - January 2026):

1. DANGER ZONE SIGNALS:
   - 10Y Yield >= 4.8% (approaching 5% = Fed must act)
   - MOVE Index >= 140 (elevated volatility)
   - MOVE Index >= 172 (panic - policy reversal imminent)
   - Gas price 10%+ above January baseline (election risk)

2. OPPORTUNITY SIGNALS:
   - ZEC/BTC ratio (privacy narrative beta)
   - Low MOVE + expanding liquidity = risk-on

3. NEUTRAL/MONITORING:
   - Oil prices (must stay flat/falling for continued printing)
   - VIX as MOVE proxy when MOVE unavailable
"""

from dataclasses import dataclass
from typing import Optional
import structlog

logger = structlog.get_logger()


@dataclass
class DangerZoneStatus:
    """Encapsulates danger zone signal status."""
    is_danger: bool
    yield_danger: bool
    move_danger: bool
    move_panic: bool
    gas_10pct_rule: bool
    message: str


# Thresholds from Hayes' analysis
THRESHOLDS = {
    'yield_10y_danger': 4.8,      # Approaching 5% = danger
    'yield_10y_critical': 5.0,    # 5% = Fed must act
    'move_elevated': 140,          # Elevated bond volatility
    'move_panic': 172,             # Panic level (Liberation Day spike)
    'gas_10pct_rule': 0.10,       # 10% increase triggers political risk
}


def calculate_zec_btc_ratio(zec_price: Optional[float], btc_price: Optional[float]) -> Optional[float]:
    """
    Calculate ZEC/BTC ratio.

    Hayes: "ZEC will become the privacy beta"
    Rising ratio = privacy narrative strengthening

    Args:
        zec_price: ZEC price in USD
        btc_price: BTC price in USD

    Returns:
        ZEC/BTC ratio as float, or None if inputs invalid.
    """
    if not zec_price or not btc_price or btc_price == 0:
        return None
    return zec_price / btc_price


def calculate_gas_10pct_rule(
    current_gas: Optional[float],
    january_baseline: Optional[float],
) -> tuple[float, bool]:
    """
    Calculate the 10% rule for gas prices.

    Hayes: "When national average price of gasoline rises 10% or more
    in the three months preceding an election versus the average price
    in January of the same calendar year, control switches teams."

    Args:
        current_gas: Current gas price
        january_baseline: Average January gas price

    Returns:
        Tuple of (percent_change, is_triggered)
    """
    if not current_gas or not january_baseline or january_baseline == 0:
        return (None, False)

    pct_change = (current_gas - january_baseline) / january_baseline
    is_triggered = pct_change >= THRESHOLDS['gas_10pct_rule']

    return (pct_change, is_triggered)


def evaluate_danger_zone(
    yield_10y: Optional[float],
    move_index: Optional[float],
    gas_pct_change: Optional[float],
) -> DangerZoneStatus:
    """
    Evaluate overall danger zone status.

    Danger zone = credit creation likely to slow = risk-off for crypto

    Args:
        yield_10y: 10-year Treasury yield as percentage (e.g., 4.5 = 4.5%)
        move_index: MOVE Index value
        gas_pct_change: Gas price percent change from January

    Returns:
        DangerZoneStatus with detailed breakdown
    """
    warnings = []

    # Yield check
    yield_danger = False
    if yield_10y is not None:
        if yield_10y >= THRESHOLDS['yield_10y_critical']:
            yield_danger = True
            warnings.append(f"10Y YIELD CRITICAL: {yield_10y:.2f}% (>= 5%)")
        elif yield_10y >= THRESHOLDS['yield_10y_danger']:
            yield_danger = True
            warnings.append(f"10Y yield elevated: {yield_10y:.2f}% (approaching 5%)")

    # MOVE check
    move_danger = False
    move_panic = False
    if move_index is not None:
        if move_index >= THRESHOLDS['move_panic']:
            move_danger = True
            move_panic = True
            warnings.append(f"MOVE PANIC: {move_index:.1f} (>= 172 = policy reversal imminent)")
        elif move_index >= THRESHOLDS['move_elevated']:
            move_danger = True
            warnings.append(f"MOVE elevated: {move_index:.1f} (>= 140)")

    # Gas 10% rule check
    gas_10pct = False
    if gas_pct_change is not None:
        if gas_pct_change >= THRESHOLDS['gas_10pct_rule']:
            gas_10pct = True
            warnings.append(f"GAS 10% RULE TRIGGERED: +{gas_pct_change*100:.1f}% from January")

    # Overall danger assessment
    is_danger = yield_danger or move_panic or gas_10pct

    if not warnings:
        message = "All clear - conditions support continued money printing"
    else:
        message = " | ".join(warnings)

    return DangerZoneStatus(
        is_danger=is_danger,
        yield_danger=yield_danger,
        move_danger=move_danger,
        move_panic=move_panic,
        gas_10pct_rule=gas_10pct,
        message=message,
    )


def calculate_all_signals(market_data: dict, baselines: dict) -> dict:
    """
    Calculate all signals from raw market data.

    Args:
        market_data: Dict with keys: oil_wti, yield_10y, move_index,
                     zec_usd, btc_usd, eth_usd, gas_price, vix
        baselines: Dict with keys: gas_january_baseline, oil_january_avg

    Returns:
        Dict with all calculated signals ready for InfluxDB
    """
    signals = {}

    # Pass through raw values
    for key in ['oil_wti', 'yield_10y', 'move_index', 'zec_usd',
                'btc_usd', 'eth_usd', 'gas_price', 'vix']:
        if key in market_data and market_data[key] is not None:
            signals[key] = market_data[key]

    # ZEC/BTC ratio
    zec_btc = calculate_zec_btc_ratio(
        market_data.get('zec_usd'),
        market_data.get('btc_usd'),
    )
    if zec_btc is not None:
        signals['zec_btc_ratio'] = zec_btc

    # ETH/BTC ratio (DeFi vs BTC relative strength)
    if market_data.get('eth_usd') and market_data.get('btc_usd') and market_data['btc_usd'] != 0:
        signals['eth_btc_ratio'] = market_data['eth_usd'] / market_data['btc_usd']

    # Gas 10% rule
    gas_pct_change = None
    if market_data.get('gas_price') and baselines.get('gas_january_baseline'):
        gas_pct_change, gas_triggered = calculate_gas_10pct_rule(
            market_data['gas_price'],
            baselines['gas_january_baseline'],
        )
        if gas_pct_change is not None:
            signals['gas_pct_from_jan'] = gas_pct_change * 100  # Store as percentage
            signals['gas_10pct_triggered'] = 1 if gas_triggered else 0

    # Oil percent change from January
    if market_data.get('oil_wti') and baselines.get('oil_january_avg'):
        oil_pct = (market_data['oil_wti'] - baselines['oil_january_avg']) / baselines['oil_january_avg']
        signals['oil_pct_from_jan'] = oil_pct * 100

    # Danger zone evaluation
    danger = evaluate_danger_zone(
        market_data.get('yield_10y'),
        market_data.get('move_index'),
        gas_pct_change,
    )
    signals['danger_zone'] = 1 if danger.is_danger else 0
    signals['yield_danger'] = 1 if danger.yield_danger else 0
    signals['move_danger'] = 1 if danger.move_danger else 0
    signals['move_panic'] = 1 if danger.move_panic else 0

    logger.info(
        "signals_calculated",
        danger_zone=danger.is_danger,
        message=danger.message,
        signal_count=len(signals),
    )

    return signals
