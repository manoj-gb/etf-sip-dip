"""Baselines are the bar a model has to beat. They never guess through missing history."""

from app.adapters.ml.baselines import AlwaysBuyBaseline, RuleDipBaseline


def _ready(drop: float | None) -> dict:
    return {"drop_vs_prev_close": drop, "complete": drop is not None}


async def test_always_buy_predicts_up() -> None:
    model = AlwaysBuyBaseline()
    prediction = await model.predict(_ready(0.0))
    assert prediction.p_up == 1.0
    assert prediction.label == "up"
    assert prediction.confidence == 1.0
    assert prediction.abstain is False


async def test_rule_dip_predicts_up_only_when_the_drop_meets_the_threshold() -> None:
    model = RuleDipBaseline(min_drop_pct=1.0)
    dip = await model.predict(_ready(0.02))
    bounce = await model.predict(_ready(0.005))
    assert dip.label == "up"
    assert dip.p_up == 1.0
    assert dip.abstain is False
    assert bounce.label == "down"
    assert bounce.p_up == 0.0
    assert bounce.abstain is False


async def test_baselines_abstain_when_history_is_missing() -> None:
    missing = {"drop_vs_prev_close": None, "complete": False}
    always = await AlwaysBuyBaseline().predict(missing)
    rule = await RuleDipBaseline(min_drop_pct=0.0).predict({})
    assert always.abstain is True
    assert always.label == "abstain"
    assert always.p_up is None
    assert rule.abstain is True
    assert rule.label == "abstain"


def test_baseline_fit_records_the_model_key() -> None:
    always = AlwaysBuyBaseline().fit([])
    rule = RuleDipBaseline(min_drop_pct=1.0).fit([])
    assert always.model_key == "baseline_always"
    assert rule.model_key == "baseline_dip"
