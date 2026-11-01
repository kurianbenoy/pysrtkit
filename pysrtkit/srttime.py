"""SubRip time parsing and formatting: ``HH:MM:SS,mmm``."""

import re
from datetime import time

from .comparablemixin import ComparableMixin
from .srtexc import InvalidTimeString


class TimeItemDescriptor:
    """Descriptor exposing one component of a :class:`SubRipTime`."""

    def __init__(self, ratio, super_ratio=0):
        self.ratio = int(ratio)
        self.super_ratio = int(super_ratio)

    def _get_ordinal(self, instance):
        if self.super_ratio:
            return instance.ordinal % self.super_ratio
        return instance.ordinal

    def __get__(self, instance, owner=None):
        if instance is None:
            raise AttributeError(self)
        return self._get_ordinal(instance) // self.ratio

    def __set__(self, instance, value):
        part = self._get_ordinal(instance) - instance.ordinal % self.ratio
        instance.ordinal += value * self.ratio - part


class SubRipTime(ComparableMixin):
    """A SubRip timestamp.

    ``SubRipTime(hours, minutes, seconds, milliseconds)``

    All arguments are optional and default to ``0``. Internally the value is
    stored as a single ``ordinal`` number of milliseconds, which makes
    arithmetic and comparisons straightforward.
    """

    TIME_PATTERN = "%02d:%02d:%02d,%03d"
    TIME_REPR = "SubRipTime(%d, %d, %d, %d)"
    RE_TIME_SEP = re.compile(r"[:.,]")
    RE_INTEGER = re.compile(r"^(\d+)")
    SECONDS_RATIO = 1000
    MINUTES_RATIO = SECONDS_RATIO * 60
    HOURS_RATIO = MINUTES_RATIO * 60

    hours = TimeItemDescriptor(HOURS_RATIO)
    minutes = TimeItemDescriptor(MINUTES_RATIO, HOURS_RATIO)
    seconds = TimeItemDescriptor(SECONDS_RATIO, MINUTES_RATIO)
    milliseconds = TimeItemDescriptor(1, SECONDS_RATIO)

    def __init__(self, hours=0, minutes=0, seconds=0, milliseconds=0):
        self.ordinal = (
            hours * self.HOURS_RATIO
            + minutes * self.MINUTES_RATIO
            + seconds * self.SECONDS_RATIO
            + milliseconds
        )

    def __repr__(self):
        return self.TIME_REPR % tuple(self)

    def __str__(self):
        if self.ordinal < 0:
            # Represent negative times as zero, like pysrt does.
            return str(SubRipTime.from_ordinal(0))
        return self.TIME_PATTERN % tuple(self)

    def __iter__(self):
        yield self.hours
        yield self.minutes
        yield self.seconds
        yield self.milliseconds

    def _compare(self, other, method):
        try:
            other = self.coerce(other)
        except (TypeError, ValueError):
            return NotImplemented
        return super()._compare(other, method)

    def _cmpkey(self):
        return self.ordinal

    def __add__(self, other):
        return self.from_ordinal(self.ordinal + self.coerce(other).ordinal)

    def __iadd__(self, other):
        self.ordinal += self.coerce(other).ordinal
        return self

    def __sub__(self, other):
        return self.from_ordinal(self.ordinal - self.coerce(other).ordinal)

    def __isub__(self, other):
        self.ordinal -= self.coerce(other).ordinal
        return self

    def __mul__(self, ratio):
        return self.from_ordinal(int(round(self.ordinal * ratio)))

    def __rmul__(self, ratio):
        return self * ratio

    def __imul__(self, ratio):
        self.ordinal = int(round(self.ordinal * ratio))
        return self

    def shift(self, *args, **kwargs):
        """Shift the timestamp by a ratio and/or a time offset.

        ``shift(hours, minutes, seconds, milliseconds)``

        A ``ratio`` keyword applies a multiplicative factor first, then the
        positional offset is added.
        """
        if "ratio" in kwargs:
            self *= kwargs.pop("ratio")
        self += self.__class__(*args, **kwargs)

    @classmethod
    def from_ordinal(cls, ordinal):
        """Build a timestamp from a total number of milliseconds."""
        return cls(milliseconds=int(ordinal))

    @classmethod
    def from_string(cls, source):
        """Parse ``HH:MM:SS,mmm`` (also accepts ``.`` or ``:`` separators)."""
        items = cls.RE_TIME_SEP.split(source)
        if len(items) != 4:
            raise InvalidTimeString(source)
        return cls(*(cls.parse_int(item) for item in items))

    @classmethod
    def from_time(cls, source):
        """Build a timestamp from a :class:`datetime.time` instance."""
        return cls(
            hours=source.hour,
            minutes=source.minute,
            seconds=source.second,
            milliseconds=source.microsecond // 1000,
        )

    def to_time(self):
        """Convert to a :class:`datetime.time` instance."""
        return time(
            self.hours,
            self.minutes,
            self.seconds,
            self.milliseconds * 1000,
        )

    @classmethod
    def parse_int(cls, digits):
        try:
            return int(digits)
        except ValueError:
            match = cls.RE_INTEGER.match(digits)
            return int(match.group()) if match else 0

    @classmethod
    def coerce(cls, other):
        """Coerce common types to a :class:`SubRipTime`.

        Supported inputs are ``SubRipTime`` instances, timestamp strings,
        integers (milliseconds), :class:`datetime.time` instances, mappings and
        any iterable of four values.
        """
        if isinstance(other, SubRipTime):
            return other
        if isinstance(other, str):
            return cls.from_string(other)
        if isinstance(other, int):
            return cls.from_ordinal(other)
        if isinstance(other, time):
            return cls.from_time(other)
        try:
            return cls(**other)
        except TypeError:
            return cls(*other)
