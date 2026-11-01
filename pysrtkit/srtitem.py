"""SubRip subtitle item parsing and serialization."""

import re

from .comparablemixin import ComparableMixin
from .srtexc import InvalidIndex, InvalidItem  # noqa: F401 (parity re-export)
from .srttime import SubRipTime


class SubRipItem(ComparableMixin):
    """One subtitle entry.

    ``SubRipItem(index, start, end, text, position)``

    ``index`` is the subtitle number, ``start`` and ``end`` are
    :class:`~pysrtkit.srttime.SubRipTime` values (or anything coercible to
    one), ``text`` is the subtitle body and ``position`` holds optional
    SRT/VTT display coordinates.
    """

    ITEM_PATTERN = "%s\n%s --> %s%s\n%s\n"
    TIMESTAMP_SEPARATOR = "-->"

    def __init__(self, index=0, start=None, end=None, text="", position=""):
        try:
            self.index = int(index)
        except (TypeError, ValueError):
            # A non-numeric index is unusual, but pysrt tolerates it.
            self.index = index

        self.start = SubRipTime.coerce(start or 0)
        self.end = SubRipTime.coerce(end or 0)
        self.position = str(position)
        self.text = str(text)

    @property
    def duration(self):
        """Duration of the subtitle as a :class:`SubRipTime`."""
        return self.end - self.start

    @property
    def text_without_tags(self):
        """Subtitle text with all HTML-style tags removed."""
        return re.sub(r"<[^>]*?>", "", self.text)

    @property
    def characters_per_second(self):
        """Reading speed, in characters per second."""
        characters_count = len(self.text_without_tags.replace("\n", ""))
        try:
            return characters_count / (self.duration.ordinal / 1000.0)
        except ZeroDivisionError:
            return 0.0

    def __str__(self):
        position = " %s" % self.position if self.position.strip() else ""
        return self.ITEM_PATTERN % (
            self.index,
            self.start,
            self.end,
            position,
            self.text,
        )

    def _cmpkey(self):
        return (self.start, self.end)

    def shift(self, *args, **kwargs):
        """Shift both ``start`` and ``end``.

        Accepts the same arguments as :meth:`SubRipTime.shift`.
        """
        self.start.shift(*args, **kwargs)
        self.end.shift(*args, **kwargs)

    @classmethod
    def from_string(cls, source):
        """Parse a single subtitle item from a string."""
        return cls.from_lines(source.splitlines(True))

    @classmethod
    def from_lines(cls, lines):
        """Parse a single subtitle item from an iterable of lines."""
        if len(lines) < 2:
            raise InvalidItem()
        lines = [line.rstrip() for line in lines]
        index = None
        if cls.TIMESTAMP_SEPARATOR not in lines[0]:
            index = lines.pop(0)
        start, end, position = cls.split_timestamps(lines[0])
        body = "\n".join(lines[1:])
        return cls(index, start, end, body, position)

    @classmethod
    def split_timestamps(cls, line):
        """Split a timestamp line into ``(start, end, position)``."""
        timestamps = line.split(cls.TIMESTAMP_SEPARATOR)
        if len(timestamps) != 2:
            raise InvalidItem()
        start, end_and_position = timestamps
        end_and_position = end_and_position.lstrip().split(" ", 1)
        end = end_and_position[0]
        position = end_and_position[1] if len(end_and_position) > 1 else ""
        return (part.strip() for part in (start, end, position))
