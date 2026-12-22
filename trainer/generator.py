"""Генерация арифметических примеров и сессии тренажёра."""

import random
from dataclasses import dataclass

from trainer.config import Config, LevelConfig

DISPLAY_SYMBOLS = {"*": "×", "/": "÷"}


@dataclass(frozen=True)
class Exercise:
    text: str
    answer: int


def generate_exercise(level: LevelConfig, rng: random.Random) -> Exercise:
    operation = rng.choice(level.operations)
    low, high = level.min_operand, level.max_operand
    a = rng.randint(low, high)
    b = rng.randint(low, high)
    if operation == "-":
        a, b = max(a, b), min(a, b)
        answer = a - b
    elif operation == "/":
        divisor = b if b > 1 else b + 1
        quotient = a
        a, b = divisor * quotient, divisor
        answer = quotient
    elif operation == "*":
        answer = a * b
    else:
        answer = a + b
    symbol = DISPLAY_SYMBOLS.get(operation, operation)
    return Exercise(text=f"{a} {symbol} {b}", answer=answer)


def generate_session(config: Config, rng: random.Random | None = None) -> list[Exercise]:
    rng = rng or random.Random()
    level = config.levels[config.active_level]
    return [generate_exercise(level, rng) for _ in range(config.session.length)]


TABLE_MIN_FACTOR = 2
TABLE_MAX_FACTOR = 9


def generate_table_session(config: Config, rng: random.Random | None = None) -> list[Exercise]:
    rng = rng or random.Random()
    pool = [
        (a, b)
        for a in range(TABLE_MIN_FACTOR, TABLE_MAX_FACTOR + 1)
        for b in range(a, TABLE_MAX_FACTOR + 1)
    ]
    length = config.session.table_length
    if length <= len(pool):
        chosen = rng.sample(pool, length)
    else:
        chosen = rng.sample(pool, len(pool)) + [
            rng.choice(pool) for _ in range(length - len(pool))
        ]
    exercises = []
    for a, b in chosen:
        if rng.random() < 0.5:
            a, b = b, a
        exercises.append(Exercise(text=f"{a} × {b}", answer=a * b))
    return exercises


FAST_FACTOR_MAX = 12
FAST_DIVISOR_MAX = 10
FAST_DIVIDEND_MAX = 120

_FAST_KINDS = ("+", "-", "*", "/")

_FAST_COMPOSITION_CHECKS = (
    lambda kind, a, b: kind == "+",
    lambda kind, a, b: kind == "-",
    lambda kind, a, b: kind == "*",
    lambda kind, a, b: kind == "/",
    lambda kind, a, b: a == 0 or b == 0,
    lambda kind, a, b: a == 1 or b == 1,
    lambda kind, a, b: kind == "*" and (a in (2, 5, 10) or b in (2, 5, 10)),
    lambda kind, a, b: kind == "/" and b in (2, 5, 10),
)


def _fast_triple(kind: str, addsub_max: int, rng: random.Random) -> tuple[str, int, int]:
    if kind == "+":
        return kind, rng.randint(2, addsub_max), rng.randint(2, addsub_max)
    if kind == "-":
        a = rng.randint(2, addsub_max)
        return kind, a, rng.randint(2, a)
    if kind == "*":
        return kind, rng.randint(0, FAST_FACTOR_MAX), rng.randint(0, FAST_FACTOR_MAX)
    divisor = rng.randint(1, FAST_DIVISOR_MAX)
    quotient = rng.randint(0, FAST_DIVIDEND_MAX // divisor)
    return kind, divisor * quotient, divisor


def _ensure_fast_composition(
    triples: list[tuple[str, int, int]], addsub_max: int, rng: random.Random
) -> None:
    # заменяем только «лишние» примеры: выбранный слот не должен быть
    # единственным носителем уже выполненной гарантии состава
    for _ in range(20):
        missing = [
            fn
            for fn in _FAST_COMPOSITION_CHECKS
            if not any(fn(kind, a, b) for kind, a, b in triples)
        ]
        if not missing:
            return
        replaceable = [
            i
            for i, _triple in enumerate(triples)
            if all(
                any(fn(kind, a, b) for kind, a, b in triples[:i] + triples[i + 1 :])
                for fn in _FAST_COMPOSITION_CHECKS
                if fn not in missing
            )
        ]
        if not replaceable:
            return
        idx = rng.choice(replaceable)
        for _ in range(1000):
            candidate = _fast_triple(rng.choice(_FAST_KINDS), addsub_max, rng)
            if any(fn(*candidate) for fn in missing):
                triples[idx] = candidate
                break


def _fast_exercise(triple: tuple[str, int, int]) -> Exercise:
    kind, a, b = triple
    if kind == "+":
        answer = a + b
    elif kind == "-":
        answer = a - b
    elif kind == "*":
        answer = a * b
    else:
        answer = a // b
    symbol = DISPLAY_SYMBOLS.get(kind, kind)
    return Exercise(text=f"{a} {symbol} {b}", answer=answer)


def generate_fast_session(config: Config, rng: random.Random | None = None) -> list[Exercise]:
    rng = rng or random.Random()
    addsub_max = config.session.fast_addsub_max
    triples = [
        _fast_triple(rng.choice(_FAST_KINDS), addsub_max, rng)
        for _ in range(config.session.fast_length)
    ]
    _ensure_fast_composition(triples, addsub_max, rng)
    return [_fast_exercise(triple) for triple in triples]
