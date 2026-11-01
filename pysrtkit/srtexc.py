"""Exception classes used by pysrtkit."""


class Error(Exception):
    """Base exception for pysrtkit."""


class InvalidTimeString(Error):
    """Raised when a timestamp cannot be parsed."""


class InvalidItem(Error):
    """Raised when a subtitle block cannot be parsed."""


class InvalidIndex(InvalidItem):
    """Raised when a subtitle index cannot be parsed."""
