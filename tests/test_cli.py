import argparse
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

import pysrtkit
from pysrtkit.commands import SubRipShifter
from pysrtkit.version import VERSION_STRING

STATIC = Path(__file__).parent / "static"


def copy_fixture(tmp_path, name="utf-8.srt", target="movie.srt"):
    destination = tmp_path / target
    shutil.copyfile(STATIC / name, destination)
    return destination


def run_cli(*args):
    SubRipShifter().run(list(args))


class TestShift:
    def test_to_stdout(self, tmp_path, capsys):
        path = copy_fixture(tmp_path)
        run_cli("shift", "500ms", str(path))

        output = capsys.readouterr().out
        assert "00:00:01,500 --> 00:00:03,000" in output
        assert len(pysrtkit.from_string(output)) == 10

    def test_negative_offset(self, tmp_path, capsys):
        path = copy_fixture(tmp_path)
        run_cli("shift", "-500ms", str(path))

        output = capsys.readouterr().out
        assert "00:00:00,500 --> 00:00:02,000" in output

    def test_in_place(self, tmp_path, capsys):
        path = copy_fixture(tmp_path)
        original = path.read_bytes()

        run_cli("-i", "shift", "1s", str(path))

        assert capsys.readouterr().out == ""
        assert (tmp_path / "movie.srt.bak").read_bytes() == original
        subs = pysrtkit.open(str(path))
        assert subs[0].start == (0, 0, 2, 0)

    def test_in_place_output_encoding(self, tmp_path):
        path = copy_fixture(tmp_path, "windows-1252.srt", "windows.srt")
        run_cli("-e", "utf-8", "-i", "shift", "1s", str(path))

        content = path.read_text(encoding="utf-8")
        assert "Café naïve." in content

    def test_missing_file(self, tmp_path, capsys):
        run_cli("shift", "1s", str(tmp_path / "missing.srt"))
        assert "No such file" in capsys.readouterr().out


class TestRate:
    def test_rate(self, tmp_path, capsys):
        path = copy_fixture(tmp_path)
        run_cli("rate", "25", "23.9", str(path))

        output = capsys.readouterr().out
        subs = pysrtkit.from_string(output)
        assert len(subs) == 10
        assert subs[0].start == (0, 0, 0, 956)


class TestSplit:
    def test_split(self, tmp_path):
        path = copy_fixture(tmp_path)
        run_cli("split", "10s", str(path))

        first = pysrtkit.open(str(tmp_path / "movie.1.srt"))
        second = pysrtkit.open(str(tmp_path / "movie.2.srt"))

        assert len(first) == 4
        assert len(second) == 6
        assert [item.index for item in first] == [1, 2, 3, 4]
        assert [item.index for item in second] == [1, 2, 3, 4, 5, 6]
        assert first[0].start == (0, 0, 1, 0)
        assert second[0].start == (0, 0, 2, 0)

    def test_split_empty_file(self, tmp_path):
        path = tmp_path / "empty.srt"
        path.write_text("", encoding="utf-8")
        run_cli("split", "10s", str(path))
        assert not (tmp_path / "empty.1.srt").exists()


class TestBreak:
    def test_break(self, tmp_path, capsys):
        path = copy_fixture(tmp_path, "long-line.srt", "long.srt")
        run_cli("break", "7", str(path))

        output = capsys.readouterr().out
        subs = pysrtkit.from_string(output)
        lines = subs[0].text.splitlines()
        assert lines == ["one two", "three", "four", "five"]
        assert all(len(line) <= 7 for line in lines)
        assert " ".join(lines) == "one two three four five"


class TestArguments:
    def test_version(self, capsys):
        with pytest.raises(SystemExit):
            run_cli("--version")
        assert VERSION_STRING in capsys.readouterr().out

    def test_parse_time(self):
        shifter = SubRipShifter()
        assert shifter.parse_time("1m12s") == 72000
        assert shifter.parse_time("500ms") == 500
        assert shifter.parse_time("-1s500ms") == -1500
        assert shifter.parse_time("3") == 3000
        assert shifter.parse_time("1h") == 3600000

    def test_parse_encoding(self):
        shifter = SubRipShifter()
        assert shifter.parse_encoding("utf-8") == "utf-8"
        with pytest.raises(argparse.ArgumentTypeError):
            shifter.parse_encoding("definitely-not-a-codec")

    def test_normalize_encoding(self):
        assert SubRipShifter().normalize_encoding("Windows-1252") == "windows_1252"


def console_script():
    sibling = Path(sys.executable).with_name("srt")
    if sibling.exists():
        return str(sibling)
    return shutil.which("srt")


class TestEntryPoints:
    def test_python_dash_m(self):
        root = Path(__file__).parents[1]
        result = subprocess.run(
            [sys.executable, "-m", "pysrtkit", "--version"],
            cwd=root,
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0
        assert VERSION_STRING in result.stdout

    def test_console_script(self):
        executable = console_script()
        if executable is None:
            pytest.skip("srt console script is not installed")
        result = subprocess.run(
            [executable, "--version"], capture_output=True, text=True
        )
        assert result.returncode == 0
        assert VERSION_STRING in result.stdout

    def test_console_script_in_place(self, tmp_path):
        executable = console_script()
        if executable is None:
            pytest.skip("srt console script is not installed")
        path = copy_fixture(tmp_path)
        result = subprocess.run(
            [executable, "-i", "shift", "1s", str(path)],
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0
        assert pysrtkit.open(str(path))[0].start == (0, 0, 2, 0)
