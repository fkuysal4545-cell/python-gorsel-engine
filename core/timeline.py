import math
from dataclasses import dataclass
from typing import Any, Callable, Iterable


class Easing:
    @staticmethod
    def linear(t: float) -> float:
        return t

    @staticmethod
    def cubic_in(t: float) -> float:
        return t * t * t

    @staticmethod
    def cubic_out(t: float) -> float:
        u = 1.0 - t
        return 1.0 - u * u * u

    @staticmethod
    def cubic_in_out(t: float) -> float:
        if t < 0.5:
            return 4.0 * t * t * t
        u = -2.0 * t + 2.0
        return 1.0 - (u * u * u) / 2.0

    @staticmethod
    def expo_in(t: float) -> float:
        return 0.0 if t <= 0.0 else 2.0 ** (10.0 * t - 10.0)

    @staticmethod
    def expo_out(t: float) -> float:
        return 1.0 if t >= 1.0 else 1.0 - 2.0 ** (-10.0 * t)

    @staticmethod
    def expo_in_out(t: float) -> float:
        if t <= 0.0:
            return 0.0
        if t >= 1.0:
            return 1.0
        if t < 0.5:
            return 2.0 ** (20.0 * t - 10.0) / 2.0
        return (2.0 - 2.0 ** (-20.0 * t + 10.0)) / 2.0

    @staticmethod
    def elastic_in(t: float) -> float:
        if t <= 0.0 or t >= 1.0:
            return t
        c = 2.0 * math.pi / 3.0
        return -(2.0 ** (10.0 * t - 10.0)) * math.sin((t * 10.0 - 10.75) * c)

    @staticmethod
    def elastic_out(t: float) -> float:
        if t <= 0.0 or t >= 1.0:
            return t
        c = 2.0 * math.pi / 3.0
        return 2.0 ** (-10.0 * t) * math.sin((t * 10.0 - 0.75) * c) + 1.0

    @staticmethod
    def elastic_in_out(t: float) -> float:
        if t <= 0.0 or t >= 1.0:
            return t
        c = 2.0 * math.pi / 4.5
        if t < 0.5:
            return -(2.0 ** (20.0 * t - 10.0) * math.sin((20.0 * t - 11.125) * c)) / 2.0
        return (2.0 ** (-20.0 * t + 10.0) * math.sin((20.0 * t - 11.125) * c)) / 2.0 + 1.0

    @staticmethod
    def get(name: str) -> Callable[[float], float]:
        easing = getattr(Easing, name, None)
        if easing is None or not callable(easing):
            raise ValueError(f"Unknown easing: {name}")
        return easing


@dataclass
class Keyframe:
    time: float
    value: Any
    easing: str = "cubic_in_out"


@dataclass
class Track:
    target: Any
    attribute: str
    keyframes: list[Keyframe]
    on_complete: Callable[[], None] | None = None
    completed: bool = False

    def __post_init__(self):
        if not self.attribute:
            raise ValueError("Track attribute cannot be empty")
        if len(self.keyframes) < 1:
            raise ValueError("A track requires at least one keyframe")
        self.keyframes.sort(key=lambda frame: frame.time)
        previous_time = -math.inf
        for frame in self.keyframes:
            if not math.isfinite(float(frame.time)) or frame.time < 0.0:
                raise ValueError("Keyframe times must be finite and non-negative")
            if frame.time <= previous_time:
                raise ValueError("Keyframe times must be strictly increasing")
            Easing.get(frame.easing)
            previous_time = frame.time

    def evaluate(self, time_value: float):
        frames = self.keyframes
        if time_value <= frames[0].time:
            return frames[0].value
        if time_value >= frames[-1].time:
            return frames[-1].value

        for index in range(len(frames) - 1):
            start = frames[index]
            end = frames[index + 1]
            if start.time <= time_value <= end.time:
                span = end.time - start.time
                progress = (time_value - start.time) / span
                eased = Easing.get(start.easing)(progress)
                return _interpolate(start.value, end.value, eased)

        return frames[-1].value


def _interpolate(start: Any, end: Any, amount: float):
    if isinstance(start, (int, float)) and isinstance(end, (int, float)):
        return start + (end - start) * amount
    if isinstance(start, (tuple, list)) and isinstance(end, (tuple, list)):
        if len(start) != len(end):
            raise ValueError("Interpolated sequences must have equal lengths")
        values = [_interpolate(a, b, amount) for a, b in zip(start, end)]
        return tuple(values) if isinstance(start, tuple) else values
    raise TypeError("Timeline values must be numeric or equal-length numeric sequences")


class Timeline:
    def __init__(self, time_scale: float = 1.0, max_delta: float = 0.05):
        self.time = 0.0
        self.time_scale = float(time_scale)
        self.max_delta = float(max_delta)
        self.paused = False
        self.tracks: list[Track] = []
        self._pending_callbacks: list[Callable[[], None]] = []
        self._validate_time_scale(self.time_scale)
        if not math.isfinite(self.max_delta) or self.max_delta <= 0.0:
            raise ValueError("max_delta must be a finite positive number")

    @staticmethod
    def _validate_time_scale(value: float):
        if not math.isfinite(value) or value < 0.0:
            raise ValueError("time_scale must be finite and non-negative")

    @property
    def duration(self) -> float:
        if not self.tracks:
            return 0.0
        return max(track.keyframes[-1].time for track in self.tracks)

    @property
    def finished(self) -> bool:
        return bool(self.tracks) and all(
            self.time >= track.keyframes[-1].time for track in self.tracks
        )

    def set_time_scale(self, value: float):
        self._validate_time_scale(float(value))
        self.time_scale = float(value)

    def pause(self):
        self.paused = True

    def resume(self):
        self.paused = False

    def toggle_pause(self):
        self.paused = not self.paused
        return self.paused

    def add_track(
        self,
        target: Any,
        attribute: str,
        keyframes: Iterable[Keyframe | tuple],
        on_complete: Callable[[], None] | None = None
    ) -> Track:
        normalized = []
        for item in keyframes:
            if isinstance(item, Keyframe):
                normalized.append(item)
            else:
                if len(item) == 2:
                    normalized.append(Keyframe(float(item[0]), item[1]))
                elif len(item) == 3:
                    normalized.append(Keyframe(float(item[0]), item[1], str(item[2])))
                else:
                    raise ValueError("Keyframes must be (time, value) or (time, value, easing)")
        track = Track(target, attribute, normalized, on_complete)
        self.tracks.append(track)
        self._apply_track(track)
        return track

    def _apply_track(self, track: Track):
        value = track.evaluate(self.time)
        setattr(track.target, track.attribute, value)
        if self.time >= track.keyframes[-1].time and not track.completed:
            track.completed = True
            if track.on_complete is not None:
                self._pending_callbacks.append(track.on_complete)

    def update(self, dt: float):
        delta = float(dt)
        if not math.isfinite(delta) or delta < 0.0:
            raise ValueError("dt must be finite and non-negative")
        if self.paused or self.time_scale == 0.0:
            return self.time

        self.time += min(delta, self.max_delta) * self.time_scale
        self._pending_callbacks.clear()

        for track in self.tracks:
            was_completed = track.completed
            self._apply_track(track)
            if was_completed and self.time < track.keyframes[-1].time:
                track.completed = False

        callbacks = self._pending_callbacks[:]
        self._pending_callbacks.clear()
        for callback in callbacks:
            callback()

        return self.time

    def seek(self, time_value: float):
        value = float(time_value)
        if not math.isfinite(value) or value < 0.0:
            raise ValueError("Timeline seek time must be finite and non-negative")
        self.time = value
        self._pending_callbacks.clear()
        for track in self.tracks:
            track.completed = self.time >= track.keyframes[-1].time
            setattr(track.target, track.attribute, track.evaluate(self.time))
        return self.time

    def reset(self):
        self.seek(0.0)
        self.paused = False

    def clear(self):
        self.tracks.clear()
        self._pending_callbacks.clear()
        self.time = 0.0

    def remove_track(self, track: Track):
        if track in self.tracks:
            self.tracks.remove(track)
            return True
        return False
