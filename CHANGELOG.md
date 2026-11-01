# Changelog

## 0.1.0 - unreleased

Full pysrt 1.1.x API parity, plus modern packaging and tests.

### Added

- `SubRipTime` full rich comparisons with coercion (`==`, `!=`, `<`, `<=`,
  `>`, `>=`) against strings, tuples, dicts, integers and `datetime.time`.
- Settable time descriptors: `time.hours`, `time.minutes`, `time.seconds` and
  `time.milliseconds` now support assignment.
- `InvalidIndex` exception.
- `VERSION`, `VERSION_STRING` and `__version__`.
- Module-level `open`, `stream` and `from_string` helpers.
- `ERROR_PASS`, `ERROR_LOG` and `ERROR_RAISE` module-level constants.
- `srt` and `pysrtkit` console commands with `shift`, `rate`, `split` and
  `break` actions.
- `python -m pysrtkit` entry point.
- pysrt-style submodules: `srttime`, `srtitem`, `srtfile`, `srtexc`,
  `comparablemixin`, `compat`, `version` and `commands`.
- Test suite covering times, items, files, encodings, BOM handling, CLI and
  public API surface.
- Python 3.11+ only. Python 3.9 and 3.10 no longer receive upstream security
  fixes.

### Changed

- Packaging moved to `pyproject.toml` with PEP 621 metadata, a `src`-free
  package layout, console scripts and optional dev dependencies.
- GitHub Actions CI runs the test suite on Python 3.9 through 3.13.
- Release workflow builds and verifies distributions, publishes to PyPI only
  on manual dispatch.
- README rewritten with usage, CLI, compatibility and release documentation.
- File I/O uses built-in `open()` with `newline=""`, avoiding the
  `codecs.open()` deprecation on Python 3.14 while preserving original line
  endings.

### Fixed

- `SubRipFile._get_first_line` no longer raises `UnboundLocalError` for
  iterables without `tell()`, and one-shot iterators no longer lose their
  first line.
- Subtitle files are closed even when parsing raises.
- Byte-order marks are stripped when an encoding alias such as `"utf-8"` is
  passed explicitly.
- CLI `parse_encoding` reports lookup errors correctly on Python 3.
- CLI closes in-place output files deterministically.
- CLI `split` handles an empty subtitle file instead of raising `IndexError`.
