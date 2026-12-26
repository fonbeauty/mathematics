import textwrap

import pytest

from trainer.config import ConfigError, load_config

VALID_CONFIG = """\
session:
  length: 15
  table_length: 12
  fast_length: 20
  fast_addsub_max: 200
  fractions_length: 18
  feedback_hold_correct: 1.5
  feedback_hold_incorrect: 1.5
cat:
  ecstatic_min: 0.9
  happy_min: 0.75
  neutral_min: 0.6
  sad_min: 0.45
  crying_warmup_share: 0.3
levels:
  easy:
    operations: ["+", "-"]
    min_operand: 10
    max_operand: 99
active_level: easy
start_mode: main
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
    assert config.session.fractions_length == 18
    assert config.session.feedback_hold_correct == 1.5
    assert config.session.feedback_hold_incorrect == 1.5
    assert config.active_level == "easy"
    assert config.start_mode == "main"
    level = config.levels["easy"]
    assert level.operations == ("+", "-")
    assert level.min_operand == 10
    assert level.max_operand == 99
    assert config.cat.ecstatic_min == 0.9
    assert config.cat.happy_min == 0.75
    assert config.cat.neutral_min == 0.6
    assert config.cat.sad_min == 0.45
    assert config.cat.crying_warmup_share == 0.3


@pytest.mark.parametrize(
    "param",
    ["ecstatic_min", "happy_min", "neutral_min", "sad_min", "crying_warmup_share"],
)
def test_missing_cat_param_raises_with_clear_message(tmp_path, param):
    lines = [
        "cat:",
        "  ecstatic_min: 0.9",
        "  happy_min: 0.75",
        "  neutral_min: 0.6",
        "  sad_min: 0.45",
        "  crying_warmup_share: 0.3",
    ]
    text = "\n".join(line for line in lines if not line.strip().startswith(param))
    path = write_config(tmp_path, VALID_CONFIG + text + "\n")

    with pytest.raises(ConfigError) as exc_info:
        load_config(path)

    assert param in str(exc_info.value)


def test_missing_cat_section_raises_with_clear_message(tmp_path):
    text = "\n".join(
        line for line in VALID_CONFIG.splitlines() if line.strip() != "cat:"
    )
    path = write_config(tmp_path, text + "\n")

    with pytest.raises(ConfigError) as exc_info:
        load_config(path)

    assert "cat" in str(exc_info.value)
    assert "ecstatic_min" in str(exc_info.value)


@pytest.mark.parametrize(
    "bad_value", [-0.1, 1.1, "0.5", True, None]
)
@pytest.mark.parametrize(
    "param",
    ["ecstatic_min", "happy_min", "neutral_min", "sad_min", "crying_warmup_share"],
)
def test_invalid_cat_share_raises_with_clear_message(tmp_path, param, bad_value):
    lines = {
        "ecstatic_min": "0.9",
        "happy_min": "0.75",
        "neutral_min": "0.6",
        "sad_min": "0.45",
        "crying_warmup_share": "0.3",
    }
    lines[param] = repr(bad_value)
    cat_text = "cat:\n" + "".join(f"  {key}: {value}\n" for key, value in lines.items())
    path = write_config(tmp_path, VALID_CONFIG + cat_text)

    with pytest.raises(ConfigError) as exc_info:
        load_config(path)

    assert f"cat.{param}" in str(exc_info.value)


@pytest.mark.parametrize(
    "overrides",
    [
        {"happy_min": "0.95"},  # радость выше экстаза
        {"neutral_min": "0.8"},  # спокойный выше радости
        {"sad_min": "0.7"},  # грусть выше спокойного
        {"ecstatic_min": "0.5", "happy_min": "0.6"},  # пара внутри лестницы
    ],
)
def test_descending_threshold_order_enforced(tmp_path, overrides):
    lines = {
        "ecstatic_min": "0.9",
        "happy_min": "0.75",
        "neutral_min": "0.6",
        "sad_min": "0.45",
        "crying_warmup_share": "0.3",
    }
    for key, value in overrides.items():
        lines[key] = value
    cat_text = "cat:\n" + "".join(f"  {key}: {value}\n" for key, value in lines.items())
    path = write_config(tmp_path, VALID_CONFIG + cat_text)

    with pytest.raises(ConfigError) as exc_info:
        load_config(path)

    assert "должны убывать" in str(exc_info.value)


@pytest.mark.parametrize(
    "overrides",
    [
        {"happy_min": "0.9"},  # равные пороги разрешены
        {"neutral_min": "0.9", "happy_min": "0.9", "sad_min": "0.9"},
        {"crying_warmup_share": "0"},  # прогрев можно выключить
        {"crying_warmup_share": "1"},  # прогрев можно растянуть на всю сессию
        {"ecstatic_min": "0.0", "happy_min": "0.0", "neutral_min": "0.0", "sad_min": "0.0"},
    ],
)
def test_cat_edge_values_are_legal(tmp_path, overrides):
    lines = {
        "ecstatic_min": "0.9",
        "happy_min": "0.75",
        "neutral_min": "0.6",
        "sad_min": "0.45",
        "crying_warmup_share": "0.3",
    }
    for key, value in overrides.items():
        lines[key] = value
    cat_text = "cat:\n" + "".join(f"  {key}: {value}\n" for key, value in lines.items())
    path = write_config(tmp_path, VALID_CONFIG + cat_text)

    config = load_config(path)

    for key, value in lines.items():
        assert getattr(config.cat, key) == float(value)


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
    path = write_config(tmp_path, text + "\nlevels:\n  easy:\n    operations: [\"+\", \"-\"]\n    min_operand: 1\n    max_operand: 9\nactive_level: easy\nstart_mode: main\n")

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


def test_missing_fractions_length_raises_with_clear_message(tmp_path):
    path = write_config(
        tmp_path,
        """\
        session:
          length: 10
          table_length: 10
          fast_length: 20
          fast_addsub_max: 200
          feedback_hold_correct: 1.5
          feedback_hold_incorrect: 1.5
        levels:
          easy:
            operations: ["+", "-"]
            min_operand: 1
            max_operand: 9
        active_level: easy
        start_mode: main
        """,
    )

    with pytest.raises(ConfigError) as exc_info:
        load_config(path)

    assert "fractions_length" in str(exc_info.value)


@pytest.mark.parametrize(
    "bad_value", [0, -1, "20", 2.5, True]
)
def test_invalid_fractions_length_raises_with_clear_message(tmp_path, bad_value):
    path = write_config(
        tmp_path,
        f"""\
        session:
          length: 10
          table_length: 10
          fast_length: 20
          fast_addsub_max: 200
          fractions_length: {bad_value!r}
          feedback_hold_correct: 1.5
          feedback_hold_incorrect: 1.5
        levels:
          easy:
            operations: ["+", "-"]
            min_operand: 1
            max_operand: 9
        active_level: easy
        start_mode: main
        """,
    )

    with pytest.raises(ConfigError) as exc_info:
        load_config(path)

    assert "fractions_length" in str(exc_info.value)


def test_missing_start_mode_raises_with_clear_message(tmp_path):
    path = write_config(
        tmp_path,
        VALID_CONFIG.replace("start_mode: main\n", ""),
    )

    with pytest.raises(ConfigError) as exc_info:
        load_config(path)

    assert "start_mode" in str(exc_info.value)


@pytest.mark.parametrize(
    "bad_value", ["nonsense", "", 3, True, None]
)
def test_invalid_start_mode_raises_with_clear_message(tmp_path, bad_value):
    path = write_config(
        tmp_path,
        f"""\
        session:
          length: 10
          table_length: 10
          fast_length: 20
          fast_addsub_max: 200
          fractions_length: 20
          feedback_hold_correct: 1.5
          feedback_hold_incorrect: 1.5
        levels:
          easy:
            operations: ["+", "-"]
            min_operand: 1
            max_operand: 9
        active_level: easy
        start_mode: {bad_value!r}
        """,
    )

    with pytest.raises(ConfigError) as exc_info:
        load_config(path)

    assert "start_mode" in str(exc_info.value)


@pytest.mark.parametrize(
    "value", ["main", "multiplication", "fast", "fractions"]
)
def test_valid_start_modes_accepted(tmp_path, value):
    path = write_config(tmp_path, VALID_CONFIG.replace("start_mode: main", f"start_mode: {value}"))

    config = load_config(path)

    assert config.start_mode == value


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
          fractions_length: 20
          feedback_hold_correct: 1.5
          feedback_hold_incorrect: 1.5
        levels:
          easy:
            operations: ["+", "^"]
            min_operand: 1
            max_operand: 9
        active_level: easy
        start_mode: main
        """,
    )

    with pytest.raises(ConfigError) as exc_info:
        load_config(path)

    assert "^" in str(exc_info.value)
    assert "неизвестная операция" in str(exc_info.value)


@pytest.mark.parametrize("param", ["feedback_hold_correct", "feedback_hold_incorrect"])
def test_missing_feedback_hold_raises_with_clear_message(tmp_path, param):
    lines = [
        "session:",
        "  length: 10",
        "  table_length: 10",
        "  fast_length: 20",
        "  fast_addsub_max: 200",
        "  fractions_length: 20",
        "  feedback_hold_correct: 1.5",
        "  feedback_hold_incorrect: 1.5",
    ]
    text = "\n".join(line for line in lines if not line.strip().startswith(param))
    path = write_config(tmp_path, text + "\nlevels:\n  easy:\n    operations: [\"+\", \"-\"]\n    min_operand: 1\n    max_operand: 9\nactive_level: easy\nstart_mode: main\n")

    with pytest.raises(ConfigError) as exc_info:
        load_config(path)

    assert param in str(exc_info.value)


@pytest.mark.parametrize(
    "bad_value", [0, -1, "1.5", True]
)
@pytest.mark.parametrize("param", ["feedback_hold_correct", "feedback_hold_incorrect"])
def test_invalid_feedback_hold_raises_with_clear_message(tmp_path, param, bad_value):
    path = write_config(
        tmp_path,
        f"""\
        session:
          length: 10
          table_length: 10
          fast_length: 20
          fast_addsub_max: 200
          fractions_length: 20
          feedback_hold_correct: {1.5 if param == "feedback_hold_incorrect" else bad_value!r}
          feedback_hold_incorrect: {1.5 if param == "feedback_hold_correct" else bad_value!r}
        levels:
          easy:
            operations: ["+", "-"]
            min_operand: 1
            max_operand: 9
        active_level: easy
        start_mode: main
        """,
    )

    with pytest.raises(ConfigError) as exc_info:
        load_config(path)

    assert param in str(exc_info.value)


@pytest.mark.parametrize(
    "value, expected",
    [(2, 2.0), (1.5, 1.5), (0.3, 0.3)],
)
@pytest.mark.parametrize("param", ["feedback_hold_correct", "feedback_hold_incorrect"])
def test_feedback_hold_accepts_int_and_float(tmp_path, param, value, expected):
    other = "feedback_hold_incorrect" if param == "feedback_hold_correct" else "feedback_hold_correct"
    path = write_config(
        tmp_path,
        f"""\
        session:
          length: 10
          table_length: 10
          fast_length: 20
          fast_addsub_max: 200
          fractions_length: 20
          {param}: {value!r}
          {other}: 1.5
        cat:
          ecstatic_min: 0.9
          happy_min: 0.75
          neutral_min: 0.6
          sad_min: 0.45
          crying_warmup_share: 0.3
        levels:
          easy:
            operations: ["+", "-"]
            min_operand: 1
            max_operand: 9
        active_level: easy
        start_mode: main
        """,
    )

    config = load_config(path)

    assert getattr(config.session, param) == expected
