import random
import re

from trainer.config import CatConfig, Config, LevelConfig, SessionConfig
from trainer.generator import generate_exercise, generate_fast_session, generate_session, generate_table_session

EASY = LevelConfig(name="easy", operations=("+", "-"), min_operand=10, max_operand=99)
NORMAL = LevelConfig(
    name="normal", operations=("+", "-", "*", "/"), min_operand=2, max_operand=1000
)
CAT = CatConfig(
    ecstatic_min=0.9,
    happy_min=0.75,
    neutral_min=0.6,
    sad_min=0.45,
    crying_warmup_share=0.3,
)
CONFIG = Config(
    session=SessionConfig(
        length=15,
        table_length=15,
        fast_length=20,
        fast_addsub_max=200,
        feedback_hold_correct=1.5,
        feedback_hold_incorrect=1.5,
    ),
    levels={"easy": EASY, "normal": NORMAL},
    active_level="easy",
    cat=CAT,
)
FAST_CONFIG = Config(
    session=SessionConfig(
        length=15,
        table_length=15,
        fast_length=20,
        fast_addsub_max=200,
        feedback_hold_correct=1.5,
        feedback_hold_incorrect=1.5,
    ),
    levels={"easy": EASY},
    active_level="easy",
    cat=CAT,
)


def evaluate(text: str) -> int:
    expr = text.replace("×", "*").replace("÷", "/")
    a, op, b = re.split(r"\s+", expr.strip())
    a, b = int(a), int(b)
    if op == "+":
        return a + b
    if op == "-":
        return a - b
    if op == "*":
        return a * b
    return a // b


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


def test_session_exercises_are_unique():
    rng = random.Random(23)
    for _ in range(30):
        exercises = generate_session(CONFIG, rng)
        keys = [tuple(ex.text.split(" ")) for ex in exercises]
        canonical = [
            (op, min(int(a), int(b)), max(int(a), int(b))) if op in ("+", "-") else (op, a, b)
            for a, op, b in keys
        ]
        assert len(set(canonical)) == len(canonical)  # повторов примеров нет


def test_fast_session_exercises_are_unique():
    rng = random.Random(29)
    for _ in range(30):
        exercises = generate_fast_session(FAST_CONFIG, rng)
        keys = [tuple(ex.text.split(" ")) for ex in exercises]
        canonical = [
            (op, min(int(a), int(b)), max(int(a), int(b))) if op in ("+", "×") else (op, a, b)
            for a, op, b in keys
        ]
        assert len(set(canonical)) == len(canonical)  # повторов примеров нет


def test_session_follows_config_length_change():
    config = Config(
        session=SessionConfig(
            length=5,
            table_length=5,
            fast_length=20,
            fast_addsub_max=200,
            feedback_hold_correct=1.5,
            feedback_hold_incorrect=1.5,
        ),
        levels={"easy": EASY},
        active_level="easy",
        cat=CAT,
    )
    assert len(generate_session(config, random.Random(0))) == 5


def test_table_session_factors_range_answers_and_unique_pairs():
    rng = random.Random(11)
    config = Config(
        session=SessionConfig(
            length=15,
            table_length=15,
            fast_length=20,
            fast_addsub_max=200,
            feedback_hold_correct=1.5,
            feedback_hold_incorrect=1.5,
        ),
        levels={"easy": EASY},
        active_level="easy",
        cat=CAT,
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
        session=SessionConfig(
            length=50,
            table_length=50,
            fast_length=20,
            fast_addsub_max=200,
            feedback_hold_correct=1.5,
            feedback_hold_incorrect=1.5,
        ),
        levels={"easy": EASY},
        active_level="easy",
        cat=CAT,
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
        session=SessionConfig(
            length=15,
            table_length=15,
            fast_length=20,
            fast_addsub_max=200,
            feedback_hold_correct=1.5,
            feedback_hold_incorrect=1.5,
        ),
        levels={"normal": NORMAL},
        active_level="normal",
        cat=CAT,
    )
    for ex in generate_table_session(config, rng):
        a, op, b = re.split(r"\s+", ex.text)
        assert op == "×"
        assert 2 <= int(a) <= 9 and 2 <= int(b) <= 9


def test_table_session_uses_its_own_length():
    rng = random.Random(2)
    config = Config(
        session=SessionConfig(
            length=5,
            table_length=12,
            fast_length=20,
            fast_addsub_max=200,
            feedback_hold_correct=1.5,
            feedback_hold_incorrect=1.5,
        ),
        levels={"easy": EASY},
        active_level="easy",
        cat=CAT,
    )
    assert len(generate_session(config, rng)) == 5  # обычная длина не изменилась
    assert len(generate_table_session(config, random.Random(3))) == 12


def test_fast_session_uses_its_own_length():
    rng = random.Random(4)
    config = Config(
        session=SessionConfig(
            length=5,
            table_length=12,
            fast_length=20,
            fast_addsub_max=200,
            feedback_hold_correct=1.5,
            feedback_hold_incorrect=1.5,
        ),
        levels={"easy": EASY},
        active_level="easy",
        cat=CAT,
    )
    assert len(generate_session(config, rng)) == 5
    assert len(generate_table_session(config, random.Random(6))) == 12
    assert len(generate_fast_session(config, random.Random(8))) == 20


def test_fast_session_rules_per_operation():
    rng = random.Random(13)
    for _ in range(30):
        exercises = generate_fast_session(FAST_CONFIG, rng)
        for ex in exercises:
            a, op, b = ex.text.split(" ")
            a, b = int(a), int(b)
            if op == "+":
                assert 2 <= a <= 200 and 2 <= b <= 200
            elif op == "-":
                assert 2 <= b <= a <= 200
            elif op == "×":
                assert 0 <= a <= 12 and 0 <= b <= 12
            else:
                assert 1 <= b <= 10 and 0 <= a <= 120 and a % b == 0
            assert evaluate(ex.text) == ex.answer


def test_fast_session_composition_guarantees():
    rng = random.Random(21)
    for _ in range(30):
        exercises = generate_fast_session(FAST_CONFIG, rng)
        ops = set()
        has_zero = has_one = has_mult_2_5_10 = has_div_2_5_10 = False
        for ex in exercises:
            a, op, b = ex.text.split(" ")
            a, b = int(a), int(b)
            ops.add(op)
            if a == 0 or b == 0:
                has_zero = True
            if a == 1 or b == 1:
                has_one = True
            if op == "×" and (a in (2, 5, 10) or b in (2, 5, 10)):
                has_mult_2_5_10 = True
            if op == "÷" and b in (2, 5, 10):
                has_div_2_5_10 = True
        assert ops == {"+", "-", "×", "÷"}
        assert has_zero
        assert has_one
        assert has_mult_2_5_10
        assert has_div_2_5_10


def test_fast_session_independent_of_active_level():
    rng = random.Random(17)
    config = Config(
        session=SessionConfig(
            length=15,
            table_length=15,
            fast_length=20,
            fast_addsub_max=200,
            feedback_hold_correct=1.5,
            feedback_hold_incorrect=1.5,
        ),
        levels={"normal": NORMAL},
        active_level="normal",
        cat=CAT,
    )
    for ex in generate_fast_session(config, rng):
        a, op, b = ex.text.split(" ")
        a, b = int(a), int(b)
        if op == "×":
            assert a <= 12 and b <= 12  # normal-уровень (до 1000) не влияет на множители
        if op in ("+", "-"):
            assert a <= 200 and b <= 200
