from app.config.models import UiConfig


def test_ui_motion_defaults_match_config_reference() -> None:
    cfg = UiConfig()
    assert cfg.palette_search_debounce_ms == 200
    assert cfg.motion_fast_ms == 150
    assert cfg.motion_base_ms == 220
    assert cfg.motion_slow_ms == 340
    assert cfg.hold_confirm_ms == 900
    assert cfg.recent_etf_limit == 6
