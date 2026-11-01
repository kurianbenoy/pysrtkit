from datetime import time

import pytest

from pysrtkit import InvalidTimeString, SubRipTime

KNOWN_VALUES = [
    ("00:00:00,000", (0, 0, 0, 0)),
    ("00:00:00,001", (0, 0, 0, 1)),
    ("00:00:02,000", (0, 0, 2, 0)),
    ("00:03:00,000", (0, 3, 0, 0)),
    ("04:00:00,000", (4, 0, 0, 0)),
    ("12:34:56,789", (12, 34, 56, 789)),
]


class TestDefaults:
    def test_default_ordinal(self):
        assert SubRipTime().ordinal == 0

    def test_repr(self):
        assert repr(SubRipTime(1, 2, 3, 4)) == "SubRipTime(1, 2, 3, 4)"

    def test_descriptor_from_class(self):
        with pytest.raises(AttributeError):
            SubRipTime.hours

    def test_milliseconds(self):
        value = SubRipTime()
        value.milliseconds = 1
        assert value.milliseconds == 1
        value.hours += 42
        assert value.milliseconds == 1
        value.milliseconds += 1000
        assert value.seconds == 1

    def test_seconds(self):
        value = SubRipTime()
        value.seconds = 1
        assert value.seconds == 1
        value.hours += 42
        assert value.seconds == 1
        value.seconds += 60
        assert value.minutes == 1

    def test_minutes(self):
        value = SubRipTime()
        value.minutes = 1
        assert value.minutes == 1
        value.hours += 42
        assert value.minutes == 1
        value.minutes += 60
        assert value.hours == 43

    def test_hours(self):
        value = SubRipTime()
        value.hours = 1
        assert value.hours == 1
        value.minutes += 42
        assert value.hours == 1

    def test_component_wrapping(self):
        assert SubRipTime(seconds=61).seconds == 1
        assert SubRipTime(seconds=61).minutes == 1
        assert SubRipTime(minutes=61).minutes == 1
        assert SubRipTime(minutes=61).hours == 1
        assert SubRipTime(milliseconds=1001).milliseconds == 1


class TestTimeParsing:
    @pytest.mark.parametrize("time_string,parts", KNOWN_VALUES)
    def test_parsing(self, time_string, parts):
        assert SubRipTime.from_string(time_string) == parts

    @pytest.mark.parametrize("time_string,parts", KNOWN_VALUES)
    def test_serialization(self, time_string, parts):
        assert str(SubRipTime(*parts)) == time_string

    def test_dot_and_colon_separators(self):
        assert SubRipTime.from_string("00:00:01.500") == (0, 0, 1, 500)
        assert SubRipTime.from_string("00:00:01:500") == (0, 0, 1, 500)

    def test_negative_serialization(self):
        assert str(SubRipTime(-1, 2, 3, 4)) == "00:00:00,000"

    def test_invalid_time_string(self):
        with pytest.raises(InvalidTimeString):
            SubRipTime.from_string("hello")

    def test_parse_int(self):
        assert SubRipTime.parse_int("12abc") == 12
        assert SubRipTime.parse_int("abc") == 0


class TestCoercion:
    def test_from_tuple(self):
        assert SubRipTime() == (0, 0, 0, 0)
        assert SubRipTime(milliseconds=1) == (0, 0, 0, 1)
        assert SubRipTime(seconds=2) == (0, 0, 2, 0)
        assert SubRipTime(minutes=3) == (0, 3, 0, 0)
        assert SubRipTime(hours=4) == (4, 0, 0, 0)
        assert SubRipTime(1, 2, 3, 4) == (1, 2, 3, 4)

    def test_from_dict(self):
        assert SubRipTime() == {}
        assert SubRipTime(milliseconds=1) == {"milliseconds": 1}
        assert SubRipTime(seconds=2) == {"seconds": 2}
        assert SubRipTime(minutes=3) == {"minutes": 3}
        assert SubRipTime(hours=4) == {"hours": 4}
        assert SubRipTime(1, 2, 3, 4) == {
            "hours": 1,
            "minutes": 2,
            "seconds": 3,
            "milliseconds": 4,
        }

    def test_from_list(self):
        assert SubRipTime.coerce([1, 2, 3, 4]) == (1, 2, 3, 4)

    def test_from_string(self):
        assert SubRipTime(0, 0, 1, 500) == "00:00:01,500"

    def test_from_time(self):
        time_obj = time(1, 2, 3, 4000)
        assert SubRipTime(1, 2, 3, 4) == time_obj
        assert SubRipTime(1, 2, 3, 5) >= time_obj
        assert SubRipTime(1, 2, 3, 3) <= time_obj
        assert SubRipTime(1, 2, 3, 0) != time_obj
        assert SubRipTime(1, 2, 3, 4).to_time() == time_obj

    def test_from_ordinal(self):
        assert SubRipTime.from_ordinal(3600000) == {"hours": 1}
        assert SubRipTime(1) == 3600000

    def test_incompatible_comparison(self):
        assert not (SubRipTime() == None)  # noqa: E711
        assert SubRipTime() != None  # noqa: E711


class TestOperators:
    def setup_method(self):
        self.time = SubRipTime(1, 2, 3, 4)

    def test_add(self):
        assert self.time + (1, 2, 3, 4) == (2, 4, 6, 8)

    def test_iadd(self):
        self.time += (1, 2, 3, 4)
        assert self.time == (2, 4, 6, 8)

    def test_sub(self):
        assert self.time - (1, 2, 3, 4) == 0

    def test_isub(self):
        self.time -= (1, 2, 3, 4)
        assert self.time == 0

    def test_mul(self):
        assert self.time * 2 == SubRipTime(2, 4, 6, 8)
        assert self.time * 0.5 == (0, 31, 1, 502)

    def test_rmul(self):
        assert 2 * self.time == SubRipTime(2, 4, 6, 8)

    def test_imul(self):
        self.time *= 2
        assert self.time == (2, 4, 6, 8)
        self.time *= 0.5
        assert self.time == (1, 2, 3, 4)

    def test_shift(self):
        self.time.shift(1, 1, 1, 1)
        assert self.time == (2, 3, 4, 5)

    def test_shift_ratio_and_offset(self):
        self.time.shift(seconds=1, ratio=2)
        assert self.time == (2, 4, 7, 8)


class TestConversion:
    def test_to_time(self):
        assert SubRipTime(1, 2, 3, 4).to_time() == time(1, 2, 3, 4000)

    def test_from_time(self):
        assert SubRipTime.from_time(time(1, 2, 3, 4000)) == (1, 2, 3, 4)
