"""Tests for the weather-aware delay model."""
from berlin_pipeline.delay import FEATURES, train_delay_model


def test_delay_model_shape_and_fit():
    m = train_delay_model()
    assert m["features"] == FEATURES
    assert len(m["coef"]) == len(FEATURES)
    assert m["r2"] > 0.8  # the linear signal is strong


def test_delay_coefficients_have_expected_signs():
    m = train_delay_model()
    by = dict(zip(m["features"], m["coef"]))
    # Rain, wind, freezing, peak and S-Bahn should all *increase* delay.
    assert by["precip_mm"] > 0
    assert by["wind_kmh"] > 0
    assert by["freeze"] > 0
    assert by["peak"] > 0
