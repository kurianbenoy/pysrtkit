"""pysrtkit - a modern, API-compatible SubRip (``.srt``) parser and writer.

The public API mirrors pysrt 1.1.x::

    import pysrtkit as pysrt

    subs = pysrt.open("movie.srt")
    subs.shift(seconds=2.5)
    subs.save("shifted.srt")
"""

from .srtexc import Error, InvalidIndex, InvalidItem, InvalidTimeString
from .srtfile import (
    SUPPORT_UTF_32_BE,
    SUPPORT_UTF_32_LE,
    SubRipFile,
)
from .srtitem import SubRipItem
from .srttime import SubRipTime
from .version import VERSION, VERSION_STRING

__version__ = VERSION_STRING

ERROR_PASS = SubRipFile.ERROR_PASS
ERROR_LOG = SubRipFile.ERROR_LOG
ERROR_RAISE = SubRipFile.ERROR_RAISE

open = SubRipFile.open
stream = SubRipFile.stream
from_string = SubRipFile.from_string

__all__ = [
    "SubRipFile",
    "SubRipItem",
    "SubRipTime",
    "Error",
    "InvalidItem",
    "InvalidIndex",
    "InvalidTimeString",
    "ERROR_PASS",
    "ERROR_LOG",
    "ERROR_RAISE",
    "open",
    "stream",
    "from_string",
    "VERSION",
    "VERSION_STRING",
    "SUPPORT_UTF_32_LE",
    "SUPPORT_UTF_32_BE",
]
