from datetime import UTC, datetime

import pytest

from wxmodel import Observation, Variable
from wxtransform import derive

T0 = datetime(2026, 7, 1, 14, tzinfo=UTC)


def test_derive_from_temperature_and_humidity():
    d = derive(Observation("praha", T0, {Variable.TEMPERATURE: 32.2222, Variable.HUMIDITY: 70}))
    assert d.dew_point_c == pytest.approx(26.0, abs=0.2)
    assert d.heat_index_c == pytest.approx((106 - 32) * 5 / 9, abs=0.6)


@pytest.mark.parametrize(
    "values",
    [{Variable.TEMPERATURE: 20.0}, {Variable.HUMIDITY: 50.0}, {Variable.TEMPERATURE: 20.0, Variable.HUMIDITY: 0.0}],
)
def test_nothing_is_derived_without_both_inputs(values):
    d = derive(Observation("praha", T0, values))
    assert (d.dew_point_c, d.heat_index_c) == (None, None)
