"""参数范围边界：极端值必须被拒绝。"""
from __future__ import annotations

import pytest
from pydantic import ValidationError

from config.api_schemas import ParamInput, ProfileInput


def test_default_temperature():
    assert ParamInput().temperature == 0.3


@pytest.mark.parametrize(
    "kwargs",
    [
        {"temperature": 10},
        {"temperature": -1},
        {"top_p": 0},
        {"max_tokens": 1},
        {"max_tokens": 5_000_000},
    ],
)
def test_extreme_params_rejected(kwargs):
    with pytest.raises(ValidationError):
        ParamInput(**kwargs)


def test_profile_rejects_sensitive_extra_fields():
    with pytest.raises(ValidationError):
        ProfileInput(name="测试", id_card="110101199001011234")
