import pytest

from pysrtkit import InvalidItem, SubRipItem, SubRipTime


class TestAttributes:
    def test_defaults(self):
        item = SubRipItem()
        assert item.index == 0
        assert isinstance(item.start, SubRipTime)
        assert isinstance(item.end, SubRipTime)
        assert item.text == ""
        assert item.position == ""

    def test_index_coercion(self):
        assert SubRipItem(index="42").index == 42
        assert SubRipItem(index="foo").index == "foo"

    def test_position(self):
        item = SubRipItem(1, position="X1:000")
        assert item.position == "X1:000"


class TestDurationAndCPS:
    def setup_method(self):
        self.item = SubRipItem(1, text="Hello world !")
        self.item.shift(minutes=1)
        self.item.end.shift(seconds=20)

    def test_duration(self):
        assert self.item.duration == (0, 0, 20, 0)

    def test_characters_per_second(self):
        assert self.item.characters_per_second == 0.65

    def test_text_change(self):
        self.item.text = "Hello world !\nHello world again !"
        assert self.item.characters_per_second == 1.6

    def test_zero_duration(self):
        self.item.start.shift(seconds=20)
        assert self.item.characters_per_second == 0.0

    def test_tags_do_not_count(self):
        self.item.text = (
            '<b>bold</b>, <i>italic</i>, <u>underlined</u>\n'
            '<font color="#ff0000">red text</font>, '
            "<b>one,<i> two,<u> three</u></i></b>"
        )
        assert self.item.characters_per_second == 2.45


class TestTagRemoval:
    def setup_method(self):
        self.item = SubRipItem(1, text="Hello world !")

    @pytest.mark.parametrize(
        "text,expected",
        [
            ("<i>Hello world !</i>", "Hello world !"),
            ("<b>Hello world !</b>", "Hello world !"),
            ("<u>Hello world !</u>", "Hello world !"),
            ('<font color="#ff0000">Hello world !</font>', "Hello world !"),
        ],
    )
    def test_single_tag(self, text, expected):
        self.item.text = text
        assert self.item.text_without_tags == expected

    def test_all_tags(self):
        self.item.text = (
            "<b>Bold</b>, <i>italic</i>, <u>underlined</u>\n"
            '<font color="#ff0000">red text</font>, '
            "<b>one,<i> two,<u> three</u></i></b>."
        )
        assert self.item.text_without_tags == (
            "Bold, italic, underlined\nred text, one, two, three."
        )


class TestShifting:
    def setup_method(self):
        self.item = SubRipItem(1, text="Hello world !")
        self.item.shift(minutes=1)
        self.item.end.shift(seconds=20)

    def test_shift_up(self):
        self.item.shift(1, 2, 3, 4)
        assert self.item.start == (1, 3, 3, 4)
        assert self.item.end == (1, 3, 23, 4)
        assert self.item.duration == (0, 0, 20, 0)
        assert self.item.characters_per_second == 0.65

    def test_shift_down(self):
        self.item.shift(5)
        self.item.shift(-1, -2, -3, -4)
        assert self.item.start == (3, 58, 56, 996)
        assert self.item.end == (3, 59, 16, 996)
        assert self.item.duration == (0, 0, 20, 0)

    def test_shift_by_ratio(self):
        self.item.shift(ratio=2)
        assert self.item.start == {"minutes": 2}
        assert self.item.end == {"minutes": 2, "seconds": 40}
        assert self.item.duration == (0, 0, 40, 0)


class TestSerialization:
    def setup_method(self):
        self.item = SubRipItem(1, text="Hello world !")
        self.item.shift(minutes=1)
        self.item.end.shift(seconds=20)
        self.string = "1\n00:01:00,000 --> 00:01:20,000\nHello world !\n"
        self.coordinates = (
            "1\n00:01:00,000 --> 00:01:20,000 X1:000 X2:000 "
            "Y1:050 Y2:100\nHello world !\n"
        )
        self.vtt = (
            "1\n00:01:00,000 --> 00:01:20,000 D:vertical A:start "
            "L:12%\nHello world !\n"
        )
        self.string_index = "foo\n00:01:00,000 --> 00:01:20,000\nHello !\n"
        self.dots = "1\n00:01:00.000 --> 00:01:20.000\nHello world !\n"
        self.no_index = "00:01:00,000 --> 00:01:20,000\nHello world !\n"
        self.junk_after_timestamp = (
            "1\n00:01:00,000 --> 00:01:20,000?\nHello world !\n"
        )

    def test_serialization(self):
        assert str(self.item) == self.string

    def test_from_string(self):
        assert SubRipItem.from_string(self.string) == self.item
        with pytest.raises(InvalidItem):
            SubRipItem.from_string("foobar")

    def test_coordinates(self):
        item = SubRipItem.from_string(self.coordinates)
        assert item == self.item
        assert item.position == "X1:000 X2:000 Y1:050 Y2:100"

    def test_vtt_positioning(self):
        item = SubRipItem.from_string(self.vtt)
        assert item.position == "D:vertical A:start L:12%"
        assert item.index == 1
        assert item.text == "Hello world !"

    def test_idempotence(self):
        vtt = SubRipItem.from_string(self.vtt)
        assert str(vtt) == self.vtt
        item = SubRipItem.from_string(self.coordinates)
        assert str(item) == self.coordinates

    def test_dots(self):
        assert SubRipItem.from_string(self.dots) == self.item

    def test_parsing_error(self):
        with pytest.raises(InvalidItem):
            SubRipItem.from_string(
                "1\n00:01:00,000 -> 00:01:20,000 X1:000 X2:000 "
                "Y1:050 Y2:100\nHello world !\n"
            )

    def test_string_index(self):
        item = SubRipItem.from_string(self.string_index)
        assert item.index == "foo"
        assert item.text == "Hello !"

    def test_no_index(self):
        item = SubRipItem.from_string(self.no_index)
        assert item.index is None
        assert item.text == "Hello world !"

    def test_junk_after_timestamp(self):
        assert SubRipItem.from_string(self.junk_after_timestamp) == self.item

    def test_split_timestamps(self):
        start, end, position = SubRipItem.split_timestamps(
            "00:01:00,000 --> 00:01:20,000 X1:000 X2:000"
        )
        assert start == "00:01:00,000"
        assert end == "00:01:20,000"
        assert position == "X1:000 X2:000"

    def test_too_few_lines(self):
        with pytest.raises(InvalidItem):
            SubRipItem.from_lines(["00:01:00,000 --> 00:01:20,000"])


class TestComparisons:
    def test_equality_uses_times(self):
        first = SubRipItem(1, 0, 1000, "hello")
        second = SubRipItem(2, 0, 1000, "goodbye")
        assert first == second

    def test_ordering(self):
        first = SubRipItem(1, 0, 1000, "hello")
        second = SubRipItem(2, 2000, 3000, "goodbye")
        assert first < second
        assert first <= second
        assert second > first
        assert second >= first
        assert first != second
