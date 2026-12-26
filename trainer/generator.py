"""Генерация арифметических примеров и сессии тренажёра."""

import random
from dataclasses import dataclass
from math import gcd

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


def _duplicate_key(op: str, a: int, b: int) -> tuple:
    # «12 + 7» и «7 + 12» — один пример, повтор недопустим; для «−» и «÷» порядок значим.
    # op приходит и внутренним символом (*), и экранным (×)
    if op in ("+", "*", "×"):
        return (op, min(a, b), max(a, b))
    return (op, a, b)


def _exercise_key(exercise: Exercise) -> tuple:
    a, op, b = exercise.text.split(" ")
    return _duplicate_key(op, int(a), int(b))


def generate_session(config: Config, rng: random.Random | None = None) -> list[Exercise]:
    rng = rng or random.Random()
    level = config.levels[config.active_level]
    exercises: list[Exercise] = []
    seen: set[tuple] = set()
    for _ in range(config.session.length):
        # после 100 неудачных попыток допускаем повтор — только чтобы не зависнуть
        # на вырожденном конфиге, где пул примеров меньше длины сессии
        for _ in range(100):
            exercise = generate_exercise(level, rng)
            if _exercise_key(exercise) not in seen:
                break
        exercises.append(exercise)
        seen.add(_exercise_key(exercise))
    return exercises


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
    # состав-гарантии важнее уникальности: заменяем только повторы,
    # не разрушая ни одну из гарантий состава
    keys = [_duplicate_key(kind, a, b) for kind, a, b in triples]
    for i in range(len(triples)):
        if keys.index(keys[i]) != i:
            for _ in range(1000):
                candidate = _fast_triple(rng.choice(_FAST_KINDS), addsub_max, rng)
                key = _duplicate_key(*candidate)
                if key not in keys and all(
                    any(fn(*t) for j, t in enumerate(triples) if j != i)
                    or fn(*candidate)
                    for fn in _FAST_COMPOSITION_CHECKS
                ):
                    triples[i] = candidate
                    keys[i] = key
                    break
    return [_fast_exercise(triple) for triple in triples]


FRACTIONS_DENOMINATOR_MIN = 2
FRACTIONS_DENOMINATOR_MAX = 12

_FRACTION_KINDS = ("+", "-", "*", "/")


@dataclass(frozen=True)
class FractionsExercise:
    text: str
    answer: str


def _random_proper_fraction(rng: random.Random) -> tuple[int, int]:
    # правильная дробь в сокращённой записи: числитель взаимно прост со знаменателем
    denominator = rng.randint(FRACTIONS_DENOMINATOR_MIN, FRACTIONS_DENOMINATOR_MAX)
    numerator = rng.randint(1, denominator - 1)
    while gcd(numerator, denominator) != 1:
        numerator = rng.randint(1, denominator - 1)
    return numerator, denominator


def _canonical_fraction(numerator: int, denominator: int) -> str:
    # каноническая запись: сокращение, неправильная — смешанным числом, целое — числом
    if denominator == 1:
        return str(numerator)
    common = gcd(numerator, denominator)
    numerator //= common
    denominator //= common
    if denominator == 1:
        return str(numerator)
    whole, remainder = divmod(numerator, denominator)
    if whole == 0:
        return f"{numerator}/{denominator}"
    return f"{whole} {remainder}/{denominator}"


def _fraction_key(op: str, a: tuple[int, int], b: tuple[int, int]) -> tuple:
    # для «+» и «×» порядок дробей не значим, для «−» и «÷» — значим
    if op in ("+", "*"):
        return (op, min(a, b), max(a, b))
    return (op, a, b)


def _fractions_exercise(
    op: str, a: tuple[int, int], b: tuple[int, int]
) -> FractionsExercise:
    (n1, d1), (n2, d2) = a, b
    if op == "+":
        num, den = n1 * d2 + n2 * d1, d1 * d2
    elif op == "-":
        num, den = n1 * d2 - n2 * d1, d1 * d2
    elif op == "*":
        num, den = n1 * n2, d1 * d2
    else:
        num, den = n1 * d2, d1 * n2
    symbol = DISPLAY_SYMBOLS.get(op, op)
    text = f"{n1}/{d1} {symbol} {n2}/{d2}"
    return FractionsExercise(text=text, answer=_canonical_fraction(num, den))


def generate_fractions_exercise(rng: random.Random) -> FractionsExercise:
    op = rng.choice(_FRACTION_KINDS)
    a = _random_proper_fraction(rng)
    b = _random_proper_fraction(rng)
    if op == "-":
        # разность неотрицательна: дроби упорядочиваются по величине
        if a[0] * b[1] < b[0] * a[1]:
            a, b = b, a
    return _fractions_exercise(op, a, b)


def generate_fractions_session(
    config: Config, rng: random.Random | None = None
) -> list[FractionsExercise]:
    rng = rng or random.Random()
    exercises: list[FractionsExercise] = []
    seen: set[tuple] = set()
    for _ in range(config.session.fractions_length):
        # после 100 неудачных попыток допускаем повтор — как в основном режиме
        for _ in range(100):
            exercise = generate_fractions_exercise(rng)
            a, op, b = exercise.text.split(" ")
            key = _fraction_key(op, _parse_fraction(a), _parse_fraction(b))
            if key not in seen:
                break
        exercises.append(exercise)
        seen.add(key)
    return exercises


def _parse_fraction(text: str) -> tuple[int, int]:
    # разбирает и «5/6», и смешанное «1 1/5» — ключ уникальности по значению дроби
    whole = 0
    part = text
    if " " in text:
        whole_text, part = text.split(" ", 1)
        whole = int(whole_text)
    numerator, denominator = map(int, part.split("/"))
    return (whole * denominator + numerator, denominator)
