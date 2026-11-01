import codecs
from io import StringIO
from pathlib import Path

import pytest

import pysrtkit
from pysrtkit import SubRipFile, SubRipItem

STATIC = Path(__file__).parent / "static"
UTF8 = STATIC / "utf-8.srt"
WINDOWS = STATIC / "windows-1252.srt"
INVALID = STATIC / "invalid.srt"


def utf8_content():
    return UTF8.read_text(encoding="utf-8")


class TestOpen:
    def test_utf8(self):
        subs = pysrtkit.open(str(UTF8))
        assert len(subs) == 10
        assert subs.encoding == "utf_8"
        assert subs.path == str(UTF8)
        assert subs.eol == "\n"

    def test_windows1252_requires_encoding(self):
        with pytest.raises(UnicodeDecodeError):
            pysrtkit.open(str(WINDOWS))

    def test_windows1252(self):
        subs = pysrtkit.open(str(WINDOWS), encoding="windows-1252")
        assert len(subs) == 10
        assert subs.encoding == "windows-1252"
        assert subs.eol == "\r\n"
        assert subs[4].text == "Café naïve."

    def test_ascii_on_utf8_fails(self):
        with pytest.raises(UnicodeDecodeError):
            pysrtkit.open(str(UTF8), encoding="ascii")

    def test_missing_file(self):
        with pytest.raises(FileNotFoundError):
            pysrtkit.open(str(STATIC / "does-not-exist.srt"))


class TestFromString:
    def test_utf8(self):
        subs = pysrtkit.from_string(utf8_content())
        assert len(subs) == 10
        assert subs.encoding == "utf-8"
        assert subs.eol == "\n"

    def test_explicit_encoding_and_eol(self):
        content = utf8_content()
        subs = pysrtkit.from_string(
            content, encoding="windows_1252", eol="\r\n"
        )
        assert len(subs) == 10
        assert subs.encoding == "windows_1252"
        assert subs.eol == "\r\n"

    def test_empty(self):
        subs = SubRipFile.from_string("")
        assert len(subs) == 0


class TestSerialization:
    def test_roundtrip_windows_to_utf8(self, tmp_path):
        subs = pysrtkit.open(str(WINDOWS), encoding="windows-1252")
        target = tmp_path / "roundtrip.srt"
        subs.save(str(target), eol="\n", encoding="utf-8")
        assert target.read_bytes() == UTF8.read_bytes()

    def test_save_eol(self, tmp_path):
        subs = pysrtkit.open(str(WINDOWS), encoding="windows-1252")
        target = tmp_path / "converted.srt"
        subs.save(str(target), eol="\n", encoding="utf-8")
        assert b"\r\n" not in target.read_bytes()

    def test_save_uses_initial_path(self, tmp_path):
        target = tmp_path / "movie.srt"
        target.write_bytes(UTF8.read_bytes())
        subs = pysrtkit.open(str(target))
        subs.shift(seconds=1)
        subs.save()
        assert pysrtkit.open(str(target))[0].start == (0, 0, 2, 0)

    def test_write_into(self):
        subs = pysrtkit.from_string(
            "1\n00:00:01,000 --> 00:00:02,000\nHello\n"
        )
        output = StringIO()
        subs.write_into(output)
        assert output.getvalue() == (
            "1\n00:00:01,000 --> 00:00:02,000\nHello\n\n"
        )


class TestBOM:
    TEXT = "1\r\n00:00:01,000 --> 00:00:02,000\r\nHello\r\n\r\n"

    @pytest.mark.parametrize(
        "name,bom,codec",
        [
            ("utf-8", codecs.BOM_UTF8, "utf-8"),
            ("utf-16-le", codecs.BOM_UTF16_LE, "utf-16-le"),
            ("utf-16-be", codecs.BOM_UTF16_BE, "utf-16-be"),
            ("utf-32-le", codecs.BOM_UTF32_LE, "utf-32-le"),
            ("utf-32-be", codecs.BOM_UTF32_BE, "utf-32-be"),
        ],
    )
    def test_bom_detection(self, tmp_path, name, bom, codec):
        path = tmp_path / ("bom-%s.srt" % name)
        path.write_bytes(bom + self.TEXT.encode(codec))

        subs = pysrtkit.open(str(path))

        assert subs.encoding == codec.replace("-", "_")
        assert len(subs) == 1
        assert subs[0].index == 1
        assert subs[0].text == "Hello"

    def test_utf8_bom_is_stripped(self, tmp_path):
        path = tmp_path / "bom.srt"
        path.write_bytes(codecs.BOM_UTF8 + b"1\n00:00:01,000 --> 00:00:02,000\nHi\n\n")
        subs = pysrtkit.open(str(path))
        assert subs[0].index == 1
        assert subs[0].text == "Hi"

    @pytest.mark.parametrize("encoding", ["utf-8", "UTF-8", "utf_8"])
    def test_bom_is_stripped_with_encoding_alias(self, tmp_path, encoding):
        path = tmp_path / "bom-alias.srt"
        path.write_bytes(codecs.BOM_UTF8 + b"1\n00:00:01,000 --> 00:00:02,000\nHi\n\n")
        subs = pysrtkit.open(str(path), encoding=encoding)
        assert subs[0].index == 1
        assert subs[0].text == "Hi"


class TestSlice:
    def setup_method(self):
        self.file = pysrtkit.open(str(UTF8))

    def test_slice(self):
        assert len(self.file.slice(ends_before=(0, 0, 7, 0))) == 2
        assert len(self.file.slice(ends_after=(0, 0, 28, 0))) == 2
        assert len(self.file.slice(starts_before=(0, 0, 12, 0))) == 4
        assert len(self.file.slice(starts_after=(0, 0, 24, 0))) == 2

    def test_slice_accepts_strings(self):
        assert len(self.file.slice(ends_before="00:00:07,000")) == 2
        assert len(self.file.slice(starts_after="00:00:24,000")) == 2

    def test_at(self):
        assert len(self.file.at((0, 0, 29, 0))) == 1
        assert len(self.file.at(seconds=29)) == 1
        assert self.file.at(seconds=29)[0].text == "Nine."

    def test_at_no_match(self):
        assert len(self.file.at(seconds=31)) == 0

    def test_slice_shares_items(self):
        clone = self.file.slice(ends_before=(0, 0, 3, 0))
        clone.shift(seconds=1)
        assert self.file[0].start == (0, 0, 2, 0)


class TestShifting:
    def test_shift_and_ratio(self):
        subs = SubRipFile([SubRipItem()])
        subs.shift(1, 1, 1, 1)
        assert subs[0].end == (1, 1, 1, 1)
        subs.shift(ratio=2)
        assert subs[0].end == (2, 2, 2, 2)


class TestText:
    def test_single_item(self):
        subs = SubRipFile(
            [SubRipItem(1, {"seconds": 1}, {"seconds": 2}, "Hello")]
        )
        assert subs.text == "Hello"

    def test_multiple_items(self):
        subs = SubRipFile(
            [
                SubRipItem(1, {"seconds": 0}, {"seconds": 3}, "Hello"),
                SubRipItem(1, {"seconds": 1}, {"seconds": 2}, "World !"),
            ]
        )
        assert subs.text == "Hello\nWorld !"


class TestListBehavior:
    def test_list_protocol(self):
        subs = SubRipFile()
        assert list(subs) == []
        subs.append(SubRipItem(1, 0, 1000, "Hello"))
        assert len(subs) == 1
        assert subs[0].text == "Hello"
        subs[0] = SubRipItem(2, 0, 1000, "World")
        assert subs[0].text == "World"
        del subs[0]
        assert len(subs) == 0


class TestEOLProperty:
    def test_default_value(self):
        import os

        assert SubRipFile().eol == os.linesep
        assert SubRipFile(eol="\r\n").eol == "\r\n"

    def test_set_eol(self):
        subs = SubRipFile()
        subs.eol = "\r\n"
        assert subs.eol == "\r\n"
        subs.eol = "\n"
        assert subs.eol == "\r\n"


class TestCleanIndexes:
    def test_clean_indexes(self):
        subs = pysrtkit.open(str(UTF8))
        subs.reverse()
        for item in subs:
            item.index = 999
        subs.clean_indexes()
        assert [item.index for item in subs] == list(range(1, 11))
        for first, second in zip(subs[:-1], subs[1:]):
            assert first <= second


class TestErrorHandling:
    def test_error_pass(self):
        subs = pysrtkit.open(str(INVALID))
        assert len(subs) == 2

    def test_error_raise(self):
        with pytest.raises(pysrtkit.Error):
            pysrtkit.open(
                str(INVALID), error_handling=SubRipFile.ERROR_RAISE
            )

    def test_error_log(self, capsys):
        subs = pysrtkit.open(
            str(INVALID), error_handling=SubRipFile.ERROR_LOG
        )
        assert len(subs) == 2
        assert "PySRT-InvalidItem" in capsys.readouterr().err


class TestStream:
    def test_stream(self):
        items = list(SubRipFile.stream(StringIO(utf8_content())))
        assert len(items) == 10
        assert items[0].text == "Hello, world."

    def test_module_level_stream(self):
        items = list(pysrtkit.stream(StringIO(utf8_content())))
        assert len(items) == 10

    def test_read_from_generator(self):
        content = utf8_content()
        subs = SubRipFile()
        subs.read(line for line in content.splitlines(True))
        assert len(subs) == 10
        assert subs[0].text == "Hello, world."


class TestPublicAPI:
    def test_all_names_exist(self):
        for name in pysrtkit.__all__:
            assert hasattr(pysrtkit, name), name

    def test_aliases(self):
        subs = pysrtkit.open(str(UTF8))
        assert isinstance(subs, pysrtkit.SubRipFile)
        assert pysrtkit.ERROR_PASS == 0
        assert pysrtkit.ERROR_LOG == 1
        assert pysrtkit.ERROR_RAISE == 2

    def test_version(self):
        assert pysrtkit.VERSION == (0, 1, 0)
        assert pysrtkit.VERSION_STRING == "0.1.0"
        assert pysrtkit.__version__ == "0.1.0"

    def test_exceptions_are_errors(self):
        assert issubclass(pysrtkit.InvalidItem, pysrtkit.Error)
        assert issubclass(pysrtkit.InvalidIndex, pysrtkit.InvalidItem)
        assert issubclass(pysrtkit.InvalidTimeString, pysrtkit.Error)

    def test_compat_exports(self):
        from pysrtkit.compat import basestring, is_py2, is_py3, open, str

        assert basestring == (str, bytes)
        assert is_py2 is False
        assert is_py3 is True
        assert open is not None

    def test_submodules(self):
        import importlib

        for module in [
            "srttime",
            "srtitem",
            "srtfile",
            "srtexc",
            "comparablemixin",
            "compat",
            "version",
            "commands",
        ]:
            importlib.import_module("pysrtkit.%s" % module)
