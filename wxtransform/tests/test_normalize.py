from datetime import UTC, datetime

import pytest

from wxmodel import Variable
from wxtransform import UnknownField, normalize

T0 = datetime(2026, 11, 1, 10, tzinfo=UTC)


def test_readings_with_units_are_stored_in_base_units():
    obs = normalize(
        "praha", T0, {"temperature": "41 F", "wind": "36 km/h", "precipitation": "0.1 in", "humidity": "81 %"}
    )
    assert obs.get(Variable.TEMPERATURE) == pytest.approx(5.0)
    assert obs.get(Variable.WIND_SPEED) == pytest.approx(10.0)
    assert obs.get(Variable.PRECIPITATION) == pytest.approx(2.54)
    assert obs.get(Variable.HUMIDITY) == 81.0


def test_bare_numbers_and_missing_readings_pass_through():
    obs = normalize("praha", T0, {"temperature": 3.5, "humidity": None})
    assert obs.get(Variable.TEMPERATURE) == 3.5
    assert Variable.HUMIDITY in obs.values
    assert obs.get(Variable.HUMIDITY) is None


def test_unit_of_the_wrong_quantity_is_rejected():
    with pytest.raises(ValueError, match="not a °C quantity"):
        normalize("praha", T0, {"temperature": "12 km/h"})


def test_unknown_field_is_rejected():
    with pytest.raises(UnknownField):
        normalize("praha", T0, {"visibility": "10 km"})
