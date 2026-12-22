import textwrap

import pytest

from trainer.config import ConfigError, load_config

VALID_CONFIG = """\
session:
  length: 15
  table_length: 12
  fast_length: 20
  fast_addsub_max: 200
levels:
  easy:
    operations: ["+", "-"]
    min_operand: 10
    max_operand: 99
active_level: easy
"""


def write_config(tmp_path, text):
    path = tmp_path / "config.yaml"
    path.write_text(textwrap.dedent(text), encoding="utf-8")
    return str(path)


def test_valid_config_loads(tmp_path):
    config = load_config(write_config(tmp_path, VALID_CONFIG))

    assert config.session.length == 15
    assert config.session.table_length == 12
    assert config.session.fast_length == 20
    assert config.session.fast_addsub_max == 200
    assert config.active_level == "easy"
    level = config.levels["easy"]
    assert level.operations == ("+", "-")
    assert level.min_operand == 10
    assert level.max_operand == 99


def test_missing_table_length_raises_with_clear_message(tmp_path):
    path = write_config(
        tmp_path,
        """\
        session:
          length: 10
        levels:
          easy:
            operations: ["+", "-"]
            min_operand: 1
            max_operand: 9
        active_level: easy
        """,
    )

    with pytest.raises(ConfigError) as exc_info:
        load_config(path)

    assert "table_length" in str(exc_info.value)


@pytest.mark.parametrize("param", ["fast_length", "fast_addsub_max"])
def test_missing_fast_param_raises_with_clear_message(tmp_path, param):
    lines = [
        "session:",
        "  length: 10",
        "  table_length: 10",
        "  fast_length: 20",
        "  fast_addsub_max: 200",
    ]
    text = "\n".join(line for line in lines if not line.strip().startswith(param))
    path = write_config(tmp_path, text + "\nlevels:\n  easy:\n    operations: [\"+\", \"-\"]\n    min_operand: 1\n    max_operand: 9\nactive_level: easy\n")

    with pytest.raises(ConfigError) as exc_info:
        load_config(path)

    assert param in str(exc_info.value)


@pytest.mark.parametrize(
    "bad_value", [0, -1, "20", 2.5, True]
)
def test_invalid_fast_length_raises_with_clear_message(tmp_path, bad_value):
    path = write_config(
        tmp_path,
        f"""\
        session:
          length: 10
          table_length: 10
          fast_length: {bad_value!r}
          fast_addsub_max: 200
        levels:
          easy:
            operations: ["+", "-"]
            min_operand: 1
            max_operand: 9
        active_level: easy
        """,
    )

    with pytest.raises(ConfigError) as exc_info:
        load_config(path)

    assert "fast_length" in str(exc_info.value)


@pytest.mark.parametrize(
    "bad_value", [0, 1, -1, "200", 2.5, True]
)
def test_invalid_fast_addsub_max_raises_with_clear_message(tmp_path, bad_value):
    path = write_config(
        tmp_path,
        f"""\
        session:
          length: 10
          table_length: 10
          fast_length: 20
          fast_addsub_max: {bad_value!r}
        levels:
          easy:
            operations: ["+", "-"]
            min_operand: 1
            max_operand: 9
        active_level: easy
        """,
    )

    with pytest.raises(ConfigError) as exc_info:
        load_config(path)

    assert "fast_addsub_max" in str(exc_info.value)


def test_invalid_table_length_raises_with_clear_message(tmp_path):
    path = write_config(
        tmp_path,
        """\
        session:
          length: 10
          table_length: 0
        levels:
          easy:
            operations: ["+", "-"]
            min_operand: 1
            max_operand: 9
        active_level: easy
        """,
    )

    with pytest.raises(ConfigError) as exc_info:
        load_config(path)

    assert "table_length" in str(exc_info.value)


def test_unknown_operation_raises_with_clear_message(tmp_path):
    path = write_config(
        tmp_path,
        """\
        session:
          length: 10
          table_length: 10
          fast_length: 20
          fast_addsub_max: 200
        levels:
          easy:
            operations: ["+", "^"]
            min_operand: 1
            max_operand: 9
        active_level: easy
        """,
    )

    with pytest.raises(ConfigError) as exc_info:
        load_config(path)

    assert "^" in str(exc_info.value)
    assert "неизвестная операция" in str(exc_info.value)
