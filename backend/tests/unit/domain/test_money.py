from decimal import Decimal

import pytest

from app.domain.money import inr_to_paise, paise_to_inr


def test_inr_to_paise_rounds_half_up() -> None:
    assert inr_to_paise(Decimal("10.235")) == 1024
    assert inr_to_paise(10) == 1000
    assert inr_to_paise("0.10") == 10


def test_paise_to_inr() -> None:
    assert paise_to_inr(1024) == Decimal("10.24")


def test_float_is_rejected() -> None:
    with pytest.raises(TypeError):
        inr_to_paise(10.2)
