"""Загрузка и валидация конфига тренажёра."""

import os
from dataclasses import dataclass

import yaml

DEFAULT_CONFIG_PATH = "config.yaml"
CONFIG_PATH_ENV_VAR = "TRAINER_CONFIG_PATH"

VALID_OPERATIONS = {"+", "-", "*", "/"}
VALID_START_MODES = ("main", "multiplication", "fast", "fractions")


class ConfigError(Exception):
    """Ошибка структуры или значений конфига."""


@dataclass(frozen=True)
class SessionConfig:
    length: int
    table_length: int
    fast_length: int
    fast_addsub_max: int
    fractions_length: int
    feedback_hold_correct: float
    feedback_hold_incorrect: float


@dataclass(frozen=True)
class CatConfig:
    ecstatic_min: float
    happy_min: float
    neutral_min: float
    sad_min: float
    crying_warmup_share: float


@dataclass(frozen=True)
class LevelConfig:
    name: str
    operations: tuple[str, ...]
    min_operand: int
    max_operand: int


@dataclass(frozen=True)
class Config:
    session: SessionConfig
    levels: dict[str, LevelConfig]
    active_level: str
    start_mode: str
    cat: CatConfig


def config_path() -> str:
    return os.environ.get(CONFIG_PATH_ENV_VAR, DEFAULT_CONFIG_PATH)


def load_config(path: str) -> Config:
    try:
        with open(path, encoding="utf-8") as f:
            raw = yaml.safe_load(f)
    except FileNotFoundError as e:
        raise ConfigError(f"Конфиг не найден: {path}") from e
    except yaml.YAMLError as e:
        raise ConfigError(f"Конфиг {path} не является корректным YAML: {e}") from e

    if not isinstance(raw, dict):
        raise ConfigError(f"Конфиг {path} должен быть словарём с ключами session, levels, active_level")

    session = _load_session(raw.get("session"), path)
    levels = _load_levels(raw.get("levels"), path)
    cat = _load_cat(raw.get("cat"), path)
    active_level = raw.get("active_level")
    if active_level not in levels:
        raise ConfigError(
            f"Конфиг {path}: active_level = {active_level!r} не входит в уровни {sorted(levels)}"
        )
    start_mode = raw.get("start_mode")
    if start_mode not in VALID_START_MODES:
        raise ConfigError(
            f"Конфиг {path}: start_mode = {start_mode!r} должен быть одним из {list(VALID_START_MODES)}"
        )
    return Config(
        session=session, levels=levels, active_level=active_level, start_mode=start_mode, cat=cat
    )


def _load_session(raw, path: str) -> SessionConfig:
    if not isinstance(raw, dict) or "length" not in raw:
        raise ConfigError(
            f"Конфиг {path}: секция session должна содержать length, table_length, fast_length, "
            "fast_addsub_max, fractions_length, feedback_hold_correct и feedback_hold_incorrect"
        )
    length = raw["length"]
    if not isinstance(length, int) or isinstance(length, bool) or length < 1:
        raise ConfigError(f"Конфиг {path}: session.length должен быть целым числом >= 1, получено {length!r}")
    table_length = raw.get("table_length")
    if not isinstance(table_length, int) or isinstance(table_length, bool) or table_length < 1:
        raise ConfigError(f"Конфиг {path}: session.table_length должен быть целым числом >= 1, получено {table_length!r}")
    fast_length = raw.get("fast_length")
    if not isinstance(fast_length, int) or isinstance(fast_length, bool) or fast_length < 1:
        raise ConfigError(f"Конфиг {path}: session.fast_length должен быть целым числом >= 1, получено {fast_length!r}")
    fast_addsub_max = raw.get("fast_addsub_max")
    if not isinstance(fast_addsub_max, int) or isinstance(fast_addsub_max, bool) or fast_addsub_max < 2:
        raise ConfigError(f"Конфиг {path}: session.fast_addsub_max должен быть целым числом >= 2, получено {fast_addsub_max!r}")
    fractions_length = raw.get("fractions_length")
    if not isinstance(fractions_length, int) or isinstance(fractions_length, bool) or fractions_length < 1:
        raise ConfigError(f"Конфиг {path}: session.fractions_length должен быть целым числом >= 1, получено {fractions_length!r}")
    feedback_hold_correct = _load_feedback_hold(raw, "feedback_hold_correct", path)
    feedback_hold_incorrect = _load_feedback_hold(raw, "feedback_hold_incorrect", path)
    return SessionConfig(
        length=length,
        table_length=table_length,
        fast_length=fast_length,
        fast_addsub_max=fast_addsub_max,
        fractions_length=fractions_length,
        feedback_hold_correct=feedback_hold_correct,
        feedback_hold_incorrect=feedback_hold_incorrect,
    )


def _load_feedback_hold(raw, key: str, path: str) -> float:
    value = raw.get(key)
    if isinstance(value, bool) or not isinstance(value, (int, float)) or value <= 0:
        raise ConfigError(
            f"Конфиг {path}: session.{key} должен быть числом больше 0, получено {value!r}"
        )
    return float(value)


def _load_cat(raw, path: str) -> CatConfig:
    if not isinstance(raw, dict):
        raise ConfigError(
            f"Конфиг {path}: секция cat должна содержать ecstatic_min, happy_min, "
            "neutral_min, sad_min и crying_warmup_share"
        )
    shares = {
        key: _load_cat_share(raw, key, path)
        for key in ("ecstatic_min", "happy_min", "neutral_min", "sad_min", "crying_warmup_share")
    }
    if not (
        shares["ecstatic_min"]
        >= shares["happy_min"]
        >= shares["neutral_min"]
        >= shares["sad_min"]
    ):
        raise ConfigError(
            f"Конфиг {path}: пороги настроения должны убывать: "
            f"ecstatic_min ({shares['ecstatic_min']}) >= happy_min ({shares['happy_min']}) >= "
            f"neutral_min ({shares['neutral_min']}) >= sad_min ({shares['sad_min']})"
        )
    return CatConfig(**shares)


def _load_cat_share(raw, key: str, path: str) -> float:
    value = raw.get(key)
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not 0 <= value <= 1:
        raise ConfigError(
            f"Конфиг {path}: cat.{key} должен быть числом от 0 до 1, получено {value!r}"
        )
    return float(value)


def _load_levels(raw, path: str) -> dict[str, LevelConfig]:
    if not isinstance(raw, dict) or not raw:
        raise ConfigError(f"Конфиг {path}: секция levels должна быть непустым словарём уровней")
    levels = {}
    for name, level in raw.items():
        levels[name] = _load_level(name, level, path)
    return levels


def _load_level(name, raw, path: str) -> LevelConfig:
    if not isinstance(raw, dict):
        raise ConfigError(f"Конфиг {path}: уровень {name!r} должен быть словарём")
    operations = raw.get("operations")
    if not isinstance(operations, list) or not operations:
        raise ConfigError(f"Конфиг {path}: уровень {name!r}: operations должен быть непустым списком")
    for op in operations:
        if op not in VALID_OPERATIONS:
            raise ConfigError(
                f"Конфиг {path}: уровень {name!r}: неизвестная операция {op!r}, "
                f"допустимы {sorted(VALID_OPERATIONS)}"
            )
    min_operand = raw.get("min_operand")
    max_operand = raw.get("max_operand")
    for label, value in (("min_operand", min_operand), ("max_operand", max_operand)):
        if not isinstance(value, int) or isinstance(value, bool):
            raise ConfigError(f"Конфиг {path}: уровень {name!r}: {label} должен быть целым числом")
    if min_operand > max_operand:
        raise ConfigError(
            f"Конфиг {path}: уровень {name!r}: min_operand ({min_operand}) > max_operand ({max_operand})"
        )
    return LevelConfig(
        name=name,
        operations=tuple(operations),
        min_operand=min_operand,
        max_operand=max_operand,
    )
