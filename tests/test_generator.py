import random
import re

from trainer.config import Config, LevelConfig, SessionConfig
from trainer.generator import generate_exercise, generate_session, generate_table_session

EASY = LevelConfig(name="easy", operations=("+", "-"), min_operand=10, max_operand=99)
NORMAL = LevelConfig(
    name="normal", operations=("+", "-", "*", "/"), min_operand=2, max_operand=1000
)
CONFIG = Config(
    session=SessionConfig(length=15, table_length=15),
    levels={"easy": EASY, "normal": NORMAL},
    active_level="easy",
)


def evaluate(text: str) -> int:
    expr = text.replace("×", "*").replace("÷", "/")
    a, op, b = re.split(r"\s+", expr.strip())
    a, b = int(a), int(b)
    return {"+": a + b, "-": a - b, "*": a * b, "/": a // b}[op]


def test_easy_level_holds_guarantees():
    rng = random.Random(42)
    for _ in range(100):
        ex = generate_exercise(EASY, rng)
        assert EASY.min_operand <= 100  # операнды 10..99 видны в тексте
        a, op, b = re.split(r"\s+", ex.text)
        a, b = int(a), int(b)
        assert 10 <= a <= 99 and 10 <= b <= 99 or op == "÷"  # деление: делимое — произведение
        if op == "-":
            assert a >= b
            assert ex.answer >= 0
        assert evaluate(ex.text) == ex.answer


def test_normal_level_division_is_exact_with_divisor_gt_one():
    rng = random.Random(7)
    for _ in range(100):
        ex = generate_exercise(NORMAL, rng)
        assert evaluate(ex.text) == ex.answer
        a, op, b = re.split(r"\s+", ex.text)
        if op == "÷":
            assert int(b) > 1
            assert int(a) % int(b) == 0
            assert ex.answer == int(a) // int(b)


def test_addition_and_multiplication_answers():
    rng = random.Random(3)
    level = LevelConfig(name="m", operations=("+", "*"), min_operand=2, max_operand=50)
    for _ in range(100):
        ex = generate_exercise(level, rng)
        a, op, b = re.split(r"\s+", ex.text)
        assert evaluate(ex.text) == ex.answer
        assert 2 <= int(a) <= 50 and 2 <= int(b) <= 50


def test_session_length_and_active_level():
    rng = random.Random(1)
    exercises = generate_session(CONFIG, rng)
    assert len(exercises) == 15
    for ex in exercises:
        a, op, _ = re.split(r"\s+", ex.text)
        assert op in ("+", "-")  # easy: только сложение и вычитание
        assert isinstance(ex.answer, int)


def test_session_follows_config_length_change():
    config = Config(
        session=SessionConfig(length=5, table_length=5),
        levels={"easy": EASY},
        active_level="easy",
    )
    assert len(generate_session(config, random.Random(0))) == 5


def test_table_session_factors_range_answers_and_unique_pairs():
    rng = random.Random(11)
    config = Config(
        session=SessionConfig(length=15, table_length=15),
        levels={"easy": EASY},
        active_level="easy",
    )
    exercises = generate_table_session(config, rng)
    assert len(exercises) == 15
    seen = set()
    for ex in exercises:
        a, op, b = re.split(r"\s+", ex.text)
        assert op == "×"
        assert 2 <= int(a) <= 9 and 2 <= int(b) <= 9
        assert ex.answer == int(a) * int(b)
        pair = frozenset((int(a), int(b)))
        assert pair not in seen  # пары множителей не повторяются
        seen.add(pair)


def test_table_session_refills_after_pool_exhausted():
    rng = random.Random(5)
    config = Config(
        session=SessionConfig(length=50, table_length=50),
        levels={"easy": EASY},
        active_level="easy",
    )
    exercises = generate_table_session(config, rng)
    assert len(exercises) == 50
    for ex in exercises:
        a, op, b = re.split(r"\s+", ex.text)
        assert op == "×"
        assert 2 <= int(a) <= 9 and 2 <= int(b) <= 9
        assert ex.answer == int(a) * int(b)


def test_table_session_independent_of_active_level():
    rng = random.Random(9)
    config = Config(
        session=SessionConfig(length=15, table_length=15),
        levels={"normal": NORMAL},
        active_level="normal",
    )
    for ex in generate_table_session(config, rng):
        a, op, b = re.split(r"\s+", ex.text)
        assert op == "×"
        assert 2 <= int(a) <= 9 and 2 <= int(b) <= 9


def test_table_session_uses_its_own_length():
    rng = random.Random(2)
    config = Config(
        session=SessionConfig(length=5, table_length=12),
        levels={"easy": EASY},
        active_level="easy",
    )
    assert len(generate_session(config, rng)) == 5  # обычная длина не изменилась
    assert len(generate_table_session(config, random.Random(3))) == 12
