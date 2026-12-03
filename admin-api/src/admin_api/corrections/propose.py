"""A replacement value for each flagged reading, from the readings around it that are not flagged."""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime

from wxmodel import Observation, Variable
from wxtransform import smooth


@dataclass(frozen=True, slots=True)
class Proposal:
    time: datetime
    variable: Variable
    original: float
    proposed: float


def propose(observations: Sequence[Observation], flagged: set[tuple[datetime, Variable]]) -> list[Proposal]:
    """Linear interpolation in time between the nearest good readings on both sides; at an edge of the series,
    the trailing three-reading mean of the good readings before it."""
    out = []
    for variable in Variable:
        good = [o for o in observations if o.get(variable) is not None and (o.time, variable) not in flagged]
        if not good:
            continue
        trailing = dict(zip((o.time for o in good), smooth(good, variable, 3), strict=True))
        for obs in observations:
            value = obs.get(variable)
            if value is None or (obs.time, variable) not in flagged:
                continue
            before = [o for o in good if o.time < obs.time]
            after = [o for o in good if o.time > obs.time]
            if before and after:
                a, b = before[-1], after[0]
                share = (obs.time - a.time) / (b.time - a.time)
                va, vb = a.get(variable), b.get(variable)
                assert va is not None and vb is not None
                proposed = va + (vb - va) * share
            else:
                proposed = trailing[before[-1].time] if before else after[0].get(variable)
            assert proposed is not None
            out.append(Proposal(obs.time, variable, value, round(proposed, 2)))
    return sorted(out, key=lambda p: (p.time, p.variable.value))
