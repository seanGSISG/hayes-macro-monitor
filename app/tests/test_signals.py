"""Unit tests for signal calculations."""

import pytest
from signals import (
    calculate_zec_btc_ratio,
    calculate_gas_10pct_rule,
    evaluate_danger_zone,
    calculate_all_signals,
    THRESHOLDS,
)


class TestZecBtcRatio:
    def test_normal_calculation(self):
        ratio = calculate_zec_btc_ratio(50.0, 100000.0)
        assert ratio == pytest.approx(0.0005)

    def test_zero_btc_returns_none(self):
        assert calculate_zec_btc_ratio(50.0, 0) is None

    def test_none_inputs_returns_none(self):
        assert calculate_zec_btc_ratio(None, 100000.0) is None
        assert calculate_zec_btc_ratio(50.0, None) is None


class TestGas10PctRule:
    def test_below_threshold(self):
        pct, triggered = calculate_gas_10pct_rule(3.30, 3.20)
        assert pct == pytest.approx(0.03125)
        assert triggered is False

    def test_at_threshold(self):
        # Use 3.53 to clearly exceed 10% (3.53/3.20 = 10.31%)
        pct, triggered = calculate_gas_10pct_rule(3.53, 3.20)
        assert triggered is True

    def test_above_threshold(self):
        pct, triggered = calculate_gas_10pct_rule(4.00, 3.20)
        assert pct == pytest.approx(0.25)
        assert triggered is True


class TestDangerZone:
    def test_all_clear(self):
        status = evaluate_danger_zone(4.0, 100.0, 0.05)
        assert status.is_danger is False
        assert status.yield_danger is False
        assert status.move_danger is False

    def test_yield_danger(self):
        status = evaluate_danger_zone(4.9, 100.0, 0.05)
        assert status.is_danger is True
        assert status.yield_danger is True

    def test_move_elevated(self):
        status = evaluate_danger_zone(4.0, 150.0, 0.05)
        assert status.move_danger is True
        assert status.move_panic is False

    def test_move_panic(self):
        status = evaluate_danger_zone(4.0, 175.0, 0.05)
        assert status.move_danger is True
        assert status.move_panic is True
        assert status.is_danger is True

    def test_gas_10pct_triggered(self):
        status = evaluate_danger_zone(4.0, 100.0, 0.15)
        assert status.gas_10pct_rule is True
        assert status.is_danger is True


class TestCalculateAllSignals:
    def test_full_data(self):
        market_data = {
            'oil_wti': 75.0,
            'yield_10y': 4.5,
            'move_index': 120.0,
            'zec_usd': 50.0,
            'btc_usd': 100000.0,
            'eth_usd': 4000.0,
            'gas_price': 3.50,
            'vix': 18.0,
        }
        baselines = {
            'gas_january_baseline': 3.20,
            'oil_january_avg': 72.0,
        }

        signals = calculate_all_signals(market_data, baselines)

        assert 'zec_btc_ratio' in signals
        assert 'eth_btc_ratio' in signals
        assert 'gas_pct_from_jan' in signals
        assert 'oil_pct_from_jan' in signals
        assert 'danger_zone' in signals
