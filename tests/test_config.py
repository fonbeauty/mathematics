import textwrap

import pytest

from trainer.config import ConfigError, load_config

VALID_CONFIG = """\
session:
  length: 15
  table_length: 12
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
