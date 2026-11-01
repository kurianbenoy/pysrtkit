"""SubRip file reading, writing and manipulation."""

import codecs
import os
import sys
from collections import UserList
from copy import copy
from itertools import chain

from .srtexc import Error, InvalidIndex, InvalidItem, InvalidTimeString
from .srtitem import SubRipItem
from .srttime import SubRipTime

#: Feature flags kept for compatibility with older pysrt releases.
SUPPORT_UTF_32_LE = True
SUPPORT_UTF_32_BE = True

BOMS = (
    (codecs.BOM_UTF32_LE, "utf_32_le"),
    (codecs.BOM_UTF32_BE, "utf_32_be"),
    (codecs.BOM_UTF16_LE, "utf_16_le"),
    (codecs.BOM_UTF16_BE, "utf_16_be"),
    (codecs.BOM_UTF8, "utf_8"),
)
CODECS_BOMS = {codec: bom.decode(codec) for bom, codec in BOMS}
BIGGER_BOM = max(len(bom) for bom, _ in BOMS)


class SubRipFile(UserList):
    """A SubRip (``.srt``) file.

    ``SubRipFile(items, eol, path, encoding)``

    ``items`` is a list of :class:`~pysrtkit.srtitem.SubRipItem` objects.
    ``eol`` is the line ending used when saving (defaults to the line ending
    detected while reading, or ``os.linesep``). ``path`` is the default save
    location and ``encoding`` is the encoding used when saving (``utf-8`` by
    default).
    """

    ERROR_PASS = 0
    ERROR_LOG = 1
    ERROR_RAISE = 2
    DEFAULT_ENCODING = "utf_8"

    def __init__(self, items=None, eol=None, path=None, encoding="utf-8"):
        super().__init__(items or [])
        self._eol = eol
        self.path = path
        self.encoding = encoding

    @property
    def eol(self):
        return self._eol or os.linesep

    @eol.setter
    def eol(self, value):
        self._eol = self._eol or value

    def slice(
        self,
        starts_before=None,
        starts_after=None,
        ends_before=None,
        ends_after=None,
    ):
        """Return a clone limited to items matching the time constraints.

        All arguments are optional and may be anything coercible to
        :class:`~pysrtkit.srttime.SubRipTime`. The returned file still
        references the original items, so shifting it mutates both copies.
        """
        clone = copy(self)

        if starts_before:
            clone.data = (i for i in clone.data if i.start < starts_before)
        if starts_after:
            clone.data = (i for i in clone.data if i.start > starts_after)
        if ends_before:
            clone.data = (i for i in clone.data if i.end < ends_before)
        if ends_after:
            clone.data = (i for i in clone.data if i.end > ends_after)

        clone.data = list(clone.data)
        return clone

    def at(self, timestamp=None, **kwargs):
        """Return a clone with every subtitle visible at ``timestamp``."""
        time = timestamp or kwargs
        return self.slice(starts_before=time, ends_after=time)

    def shift(self, *args, **kwargs):
        """Shift every item by a ratio and/or a time offset."""
        for item in self:
            item.shift(*args, **kwargs)

    def clean_indexes(self):
        """Sort items and renumber them from 1."""
        self.sort()
        for index, item in enumerate(self):
            item.index = index + 1

    @property
    def text(self):
        """All subtitle bodies joined by newlines."""
        return "\n".join(item.text for item in self)

    @classmethod
    def open(cls, path="", encoding=None, error_handling=ERROR_PASS):
        """Open an ``.srt`` file.

        Encoding is detected from a byte-order mark when possible and falls
        back to UTF-8. ``error_handling`` controls malformed item handling:
        :attr:`ERROR_PASS`, :attr:`ERROR_LOG` or :attr:`ERROR_RAISE`.
        """
        source_file, detected_encoding = cls._open_unicode_file(path, encoding)
        new_file = cls(path=path, encoding=detected_encoding)
        try:
            new_file.read(source_file, error_handling=error_handling)
        finally:
            source_file.close()
        return new_file

    @classmethod
    def from_string(cls, source, **kwargs):
        """Parse a :class:`SubRipFile` from a string."""
        error_handling = kwargs.pop("error_handling", None)
        new_file = cls(**kwargs)
        new_file.read(source.splitlines(True), error_handling=error_handling)
        return new_file

    def read(self, source_file, error_handling=ERROR_PASS):
        """Append subtitles parsed from an iterable of lines."""
        # ``_get_first_line`` consumes one item to detect the line ending and
        # can only rewind seekable inputs. Materialize one-shot iterators so
        # the first line is not lost.
        if iter(source_file) is source_file and not hasattr(source_file, "seek"):
            source_file = list(source_file)

        self.eol = self._guess_eol(source_file)
        self.extend(self.stream(source_file, error_handling=error_handling))
        return self

    @classmethod
    def stream(cls, source_file, error_handling=ERROR_PASS):
        """Yield :class:`SubRipItem` objects without storing them.

        ``source_file`` may be any iterable yielding text lines, such as a file
        opened in text mode.
        """
        string_buffer = []
        for index, line in enumerate(chain(source_file, ["\n"])):
            if line.strip():
                string_buffer.append(line)
            else:
                block = string_buffer
                string_buffer = []
                if block and all(block):
                    try:
                        yield SubRipItem.from_lines(block)
                    except Error as error:
                        error.args += ("".join(block),)
                        cls._handle_error(error, error_handling, index)

    def save(self, path=None, encoding=None, eol=None):
        """Save the file, defaulting to its ``path``, ``encoding`` and ``eol``."""
        path = path or self.path
        encoding = encoding or self.encoding
        with open(path, "w+", encoding=encoding, newline="") as save_file:
            self.write_into(save_file, eol=eol)

    def write_into(self, output_file, eol=None):
        """Serialize the file into any object that responds to ``write()``."""
        output_eol = eol or self.eol

        for item in self:
            string_repr = str(item)
            if output_eol != "\n":
                string_repr = string_repr.replace("\n", output_eol)
            output_file.write(string_repr)
            # Keep exactly one blank line between items, but do not add an
            # extra line ending when the item already contains two.
            if not string_repr.endswith(2 * output_eol):
                output_file.write(output_eol)

    @classmethod
    def _guess_eol(cls, string_iterable):
        first_line = cls._get_first_line(string_iterable)
        for eol in ("\r\n", "\r", "\n"):
            if first_line.endswith(eol):
                return eol
        return os.linesep

    @classmethod
    def _get_first_line(cls, string_iterable):
        previous_position = None
        if hasattr(string_iterable, "tell"):
            previous_position = string_iterable.tell()

        try:
            first_line = next(iter(string_iterable))
        except StopIteration:
            return ""

        if previous_position is not None and hasattr(string_iterable, "seek"):
            string_iterable.seek(previous_position)

        return first_line

    @classmethod
    def _detect_encoding(cls, path):
        with open(path, "rb") as file_descriptor:
            first_chars = file_descriptor.read(BIGGER_BOM)

        for bom, encoding in BOMS:
            if first_chars.startswith(bom):
                return encoding

        return cls.DEFAULT_ENCODING

    @classmethod
    def _open_unicode_file(cls, path, encoding=None):
        detected_encoding = encoding or cls._detect_encoding(path)
        source_file = open(path, "r", encoding=detected_encoding, newline="")

        # Strip a byte-order mark if the codec did not already remove it.
        possible_bom = CODECS_BOMS.get(detected_encoding)
        if possible_bom is None:
            # The caller may have used an alias such as "utf-8" instead of
            # the canonical "utf_8" key used by CODECS_BOMS.
            canonical = codecs.lookup(detected_encoding).name.replace("-", "_")
            possible_bom = CODECS_BOMS.get(canonical)
        if possible_bom:
            file_bom = source_file.read(len(possible_bom))
            if file_bom != possible_bom:
                source_file.seek(0)
        return source_file, detected_encoding

    @classmethod
    def _handle_error(cls, error, error_handling, index):
        if error_handling == cls.ERROR_RAISE:
            error.args = (index,) + error.args
            raise error
        if error_handling == cls.ERROR_LOG:
            sys.stderr.write("PySRT-%s(line %s):\n" % (type(error).__name__, index))
            sys.stderr.write(str(error.args[0]))
            sys.stderr.write("\n")


__all__ = [
    "BOMS",
    "CODECS_BOMS",
    "BIGGER_BOM",
    "SUPPORT_UTF_32_LE",
    "SUPPORT_UTF_32_BE",
    "Error",
    "InvalidItem",
    "InvalidIndex",
    "InvalidTimeString",
    "SubRipFile",
    "SubRipItem",
    "SubRipTime",
]
