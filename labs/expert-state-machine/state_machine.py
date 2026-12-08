"""Teaching temporal rule; not a MegFlow tracker or AlarmV2 implementation."""
from dataclasses import dataclass
import math


@dataclass(frozen=True)
class Observation:
    stream: str
    revision: int
    roi: int
    track: str
    timestamp: float
    sequence: int
    inside: bool
    qualified: bool
    related_count: int


@dataclass
class State:
    last_timestamp: float
    last_sequence: int
    since: float | None = None
    last_alarm: float | None = None


class TemporalRule:
    def __init__(self, duration=3.0, cooldown=5.0, max_gap=1.1, ttl=30.0, minimum_related=1):
        values = [duration, cooldown, max_gap, ttl]
        if any(not math.isfinite(v) or v < 0 for v in values) or ttl < max_gap:
            raise ValueError('invalid timing contract')
        if type(minimum_related) is not int or minimum_related < 0:
            raise ValueError('invalid related count')
        self.duration, self.cooldown, self.max_gap, self.ttl = values
        self.minimum_related = minimum_related
        self.states = {}
        self.revisions = {}

    def consume(self, obs):
        if not math.isfinite(obs.timestamp) or obs.timestamp < 0 or obs.sequence < 0:
            raise ValueError('invalid timestamp or sequence')
        revision = self.revisions.get(obs.stream)
        if revision is not None and obs.revision < revision:
            return False  # stale config cannot switch a stream back to an old rule
        if revision is not None and obs.revision > revision:
            self.close(obs.stream)  # this teaching contract resets timing AND cooldown
        self.revisions[obs.stream] = obs.revision
        # Per-stream media clocks must never expire another stream's state.
        self.states = {k: v for k, v in self.states.items()
                       if k[0] != obs.stream or obs.timestamp - v.last_timestamp <= self.ttl}
        key = (obs.stream, obs.revision, obs.roi, obs.track)
        state = self.states.get(key)
        if state is not None:
            if obs.sequence <= state.last_sequence or obs.timestamp < state.last_timestamp:
                return False
            if obs.timestamp - state.last_timestamp > self.max_gap:
                state.since = None
        else:
            state = State(obs.timestamp, obs.sequence)
            self.states[key] = state
        state.last_timestamp = obs.timestamp
        state.last_sequence = obs.sequence
        valid = obs.inside and obs.qualified and obs.related_count >= self.minimum_related
        if not valid:
            state.since = None
            return False
        if state.since is None:
            state.since = obs.timestamp
        duration_ready = obs.timestamp - state.since >= self.duration
        cooldown_ready = state.last_alarm is None or obs.timestamp - state.last_alarm >= self.cooldown
        if duration_ready and cooldown_ready:
            state.last_alarm = obs.timestamp
            return True
        return False

    def finish(self, stream, track):
        self.states = {k: v for k, v in self.states.items() if not (k[0] == stream and k[3] == track)}

    def close(self, stream):
        self.states = {k: v for k, v in self.states.items() if k[0] != stream}
        self.revisions.pop(stream, None)
