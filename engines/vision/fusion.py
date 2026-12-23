"""Post-registration fusion for one physical space at a given UTC instant."""
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Literal

State = Literal['free', 'occupied', 'unknown']


@dataclass(frozen=True)
class Observation:
    source: str
    space: str  # globally registered physical space, never camera-local ID
    observed: datetime | None
    state: State
    mode: Literal['real', 'demo'] = 'real'


def fuse(rows, *, space, at, max_age, allowed_sources):
    if not space.strip() or at.utcoffset() is None or max_age < timedelta(0):
        raise ValueError('Require registered space, aware clock and valid age limit')
    latest = {}
    for row in rows:
        t = row.observed
        if (row.mode != 'real' or row.space != space or not row.source
                or row.source not in allowed_sources or t is None
                or t.utcoffset() is None or not timedelta(0) <= at-t <= max_age):
            continue
        if row.state not in ('free', 'occupied', 'unknown'):
            raise ValueError('Invalid observation state')
        if row.source not in latest or t > latest[row.source][0]:
            latest[row.source] = (t, set())
        if t == latest[row.source][0]:
            latest[row.source][1].add(row.state)
    states = {s for _, values in latest.values() for s in values}
    state = next(iter(states)) if len(states) == 1 else 'unknown'
    return {'space': space, 'state': state,
            'evidence': [{'source': src, 'observed': t.isoformat(), 'states': sorted(values)}
                         for src, (t, values) in sorted(latest.items())]}
