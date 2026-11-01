"""Small compatibility shim kept for API parity with pysrt.

pysrt exposed ``basestring``, ``str``, ``open`` and the ``is_py2``/``is_py3``
flags from this module. Downstream code occasionally imports them, so they are
kept here. pysrtkit only supports Python 3.
"""

import sys
from io import open as io_open

is_py2 = False
is_py3 = sys.version_info[0] == 3

basestring = (str, bytes)
str = str
open = io_open
