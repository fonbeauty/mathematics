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
