"""WBS 5.2: draft team-written teaching items for skills with too few Eedi items.

Decision 25 Nov 2026 (risk 10): the missing teaching items are written by the team;
each wrong option is mapped to an Eedi misconception (MisconceptionId from the Kaggle
"Eedi - Mining Misconceptions in Mathematics" mapping). Items are generated from
templates and every answer is checked with exact fraction arithmetic (`fractions`).

These are DRAFTS: status 'pending', created_by 'claude-draft'. A team member must
read each one and set it to 'approved' (FR-11: the author cannot approve their own items).

Output: data/processed/team_items_draft.json (our own content, so it can be in Git).
Usage: python src/data_prep/draft_team_items.py
"""
from __future__ import annotations

import json
import math
import os
from fractions import Fraction

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "..", "data", "processed", "team_items_draft.json")

# Eedi MisconceptionIds used (names from misconception_mapping.csv)
M_NOT_UNDERSTAND_EQUIV = 120  # Does not understand equivalent fractions
M_ADDITIVE = 1429  # Believes equivalent fractions are formed with addition not multiplication
M_MULTIPLIER_AS_NUMERATOR = 6  # Can identify the multiplier ... but does not apply to the numerator
# S2 ordering
M_LARGER_DENOMINATOR = 2030  # Believes that fractions with larger denominators are greater in size
M_NO_COMMON_DENOMINATOR = 684  # Does not find a common denominator when comparing fractions
M_SMALLEST_LARGEST = 2212  # Mixes up smallest and largest when ordering fractions
# S4 multiplication
M_MUL_ADD_BOTH = 1980  # adds the numerators and the denominators
M_MUL_ADD_NUM = 317  # adds the numerators and multiplies the denominators
M_MUL_ADD_DEN = 1280  # multiplies the numerator and adds the denominator
M_INT_BOTH = 1976  # fraction x integer: multiplies both numerator and denominator
M_INT_DENOMINATOR = 78  # fraction x integer: multiplies the denominator instead of the numerator
M_ADDS = 1416  # Adds instead of multiplies
M_MIXED_FORGETS_FRACTION = 1807  # When multiplying mixed numbers, forgets to multiply the fraction
# S5 division
M_DIV_NUM_TIMES_INT = 609  # fraction / integer: multiplies the numerator by the integer
M_DIV_BOTH_TIMES_INT = 1621  # fraction / integer: multiplies numerator and denominator by the integer
M_DIV_FLIPS_FIRST = 1152  # does the reciprocal of the first fraction instead of the second
M_DIV_FLIPS_BOTH = 1749  # does the reciprocal of both fractions
M_DIV_UNIT_RECIPROCAL = 839  # multiplies by the reciprocal of the corresponding unit fraction
M_DIV_JUST_MULTIPLIES = 733  # integer / fraction: thinks they can just multiply instead
M_DIV_MIXED_FRACTION_ONLY = 983  # mixed number / integer: only divides the fraction
M_DIV_MIXED_INTEGER_ONLY = 1418  # mixed number / integer: only divides the integers


def frac(n, d) -> str:
    return rf"\( \frac{{{n}}}{{{d}}} \)"


def s1_missing_numerator(a: int, b: int, k: int) -> dict:
    """a/b = ?/(k*b). Correct: k*a."""
    c = k * b
    correct = k * a
    wrong = [
        (a + (c - b), M_ADDITIVE),  # adds the same number to top and bottom
        (k, M_MULTIPLIER_AS_NUMERATOR),  # writes the multiplier as the numerator
        (a, M_NOT_UNDERSTAND_EQUIV),  # keeps the numerator unchanged
    ]
    assert Fraction(correct, c) == Fraction(a, b)
    return _mc_item(
        "S1",
        rf"Complete the statement \( \frac{{{a}}}{{{b}}}=\frac{{?}}{{{c}}} \)",
        correct, wrong, fmt=lambda v: rf"\( {v} \)",
        check=lambda v: Fraction(v, c) == Fraction(a, b),
        difficulty="easy" if k <= 3 else "hard",
        template="s1_missing_numerator",
    )


def s1_missing_denominator(a: int, b: int, k: int) -> dict:
    """a/b = (k*a)/?. Correct: k*b."""
    n = k * a
    correct = k * b
    wrong = [
        (b + (n - a), M_ADDITIVE),  # adds the same number to top and bottom
        (b, M_NOT_UNDERSTAND_EQUIV),  # keeps the denominator unchanged
        (n, M_NOT_UNDERSTAND_EQUIV),  # copies the numerator (gives n/n = 1)
    ]
    assert Fraction(n, correct) == Fraction(a, b)
    item = _mc_item(
        "S1",
        rf"Complete the statement \( \frac{{{a}}}{{{b}}}=\frac{{{n}}}{{?}} \)",
        correct, wrong, fmt=lambda v: rf"\( {v} \)",
        check=lambda v: Fraction(n, v) == Fraction(a, b),
        difficulty="easy" if k <= 3 else "hard",
        template="s1_missing_denominator",
    )
    return item


def _mc_item(skill, text, correct, wrong: list, fmt, check, difficulty, template) -> dict:
    """wrong: list of (value, misconception_id); every wrong option must have a label (FR-07)."""
    values = [correct, *(v for v, _ in wrong)]
    if len(set(values)) != len(values):
        raise ValueError(f"duplicate options in {text}: {values}")
    for v in values[1:]:
        if check(v):
            raise ValueError(f"distractor {v} is also correct in {text}")
    if not check(correct):
        raise ValueError(f"correct answer wrong in {text}")
    if any(m is None for _, m in wrong):
        raise ValueError(f"unlabelled distractor in {text}")
    opts = [(correct, None)] + list(wrong)
    if len(opts) != 4:
        raise ValueError(f"need 4 options, got {len(opts)} in {text}")
    # deterministic but varied position of the correct answer
    shift = sum(map(ord, text)) % 4
    opts = opts[shift:] + opts[:shift]
    labels = "ABCD"
    return {
        "skill_id": skill,
        "pool": "teaching",
        "item_format": "multiple_choice",
        "difficulty": difficulty,
        "question_text": text,
        "correct_answer": labels[[i for i, (v, _) in enumerate(opts) if v == correct][0]],
        "options": [
            {"label": labels[i], "text": fmt(v), "misconception_id": m} for i, (v, m) in enumerate(opts)
        ],
        "source": "team",
        "license": "project (team-written)",
        "status": "pending",
        "created_by": "claude-draft",
        "template": template,
    }


def draft_s1() -> list[dict]:
    items = []
    # (a, b, k): proper fractions in lowest terms, small multipliers; for missing numerator a must differ from 1 and k
    # (otherwise the correct answer k*a equals the "multiplier as numerator" distractor k)
    for a, b, k in [(5, 8, 3), (2, 3, 4), (3, 4, 2), (2, 5, 3), (3, 7, 2), (4, 5, 3), (5, 6, 3), (3, 8, 5), (7, 9, 2)]:
        items.append(s1_missing_numerator(a, b, k))
    for a, b, k in [(1, 3, 4), (4, 7, 3), (3, 5, 2), (4, 9, 3), (5, 8, 2), (2, 9, 5), (5, 7, 4), (1, 6, 5)]:
        items.append(s1_missing_denominator(a, b, k))
    return items


# --- S2: ordering -----------------------------------------------------------------

def _value(f) -> Fraction:
    return Fraction(*f)


def _ordering_difficulty(fs) -> str:
    """Provisional rule: easy when the common denominator is small (lcm <= 24)."""
    return "easy" if math.lcm(*(d for _, d in fs)) <= 24 else "hard"


def _unique(fs, pick, key):
    """pick(fs) by key; fails on a tie, so each wrong strategy leads to exactly one answer."""
    best = pick(map(key, fs))
    found = [f for f in fs if key(f) == best]
    if len(found) != 1:
        raise ValueError(f"tie in {fs}")
    return found[0]


def s2_order(fs, descending: bool = False) -> dict:
    """Order three fractions, given as (numerator, denominator)."""
    if any(len({f[i] for f in fs}) != len(fs) for i in (0, 1)):
        raise ValueError(f"repeated numerator or denominator in {fs}")

    def order(key):
        return tuple(sorted(fs, key=key, reverse=descending))

    correct = order(_value)
    wrong = [
        (correct[::-1], M_SMALLEST_LARGEST),
        (order(lambda f: f[1]), M_LARGER_DENOMINATOR),
        (order(lambda f: f[0]), M_NO_COMMON_DENOMINATOR),  # compares numerators only
    ]
    direction = "largest to smallest" if descending else "smallest to largest"
    return _mc_item(
        "S2",
        f"Which option shows {', '.join(frac(*f) for f in fs)} in order from {direction}?",
        correct, wrong,
        fmt=lambda o: ", ".join(frac(*f) for f in o),
        check=lambda o: list(o) == sorted(fs, key=_value, reverse=descending),
        difficulty=_ordering_difficulty(fs),
        template="s2_order",
    )


def s2_extreme(fs, largest: bool = True, story: str = "", names=()) -> dict:
    """Pick the largest/smallest of four fractions. With `story` and `names`, the options are names."""
    pick, opposite = (max, min) if largest else (min, max)
    correct = _unique(fs, pick, _value)
    wrong = [
        (_unique(fs, opposite, _value), M_SMALLEST_LARGEST),
        (_unique(fs, pick, lambda f: f[1]), M_LARGER_DENOMINATOR),
        (_unique(fs, pick, lambda f: f[0]), M_NO_COMMON_DENOMINATOR),  # compares numerators only
    ]
    if story:
        text = story.format(*(f"{name} {frac(*f)}" for name, f in zip(names, fs)))
    else:
        text = (f"Which of these fractions is the {'largest' if largest else 'smallest'}? "
                + ", ".join(frac(*f) for f in fs))
    return _mc_item(
        "S2", text, correct, wrong,
        fmt=lambda f: names[fs.index(f)] if story else frac(*f),
        check=lambda f: _value(f) == pick(map(_value, fs)),
        difficulty=_ordering_difficulty(fs),
        template="s2_word_problem" if story else "s2_extreme",
    )


def draft_s2() -> list[dict]:
    return [
        s2_order([(3, 4), (2, 5), (7, 10)]),
        s2_order([(7, 12), (5, 6), (3, 8)]),
        s2_order([(5, 9), (2, 3), (1, 6)]),
        s2_order([(3, 7), (2, 3), (1, 4)]),
        s2_order([(5, 12), (3, 4), (7, 8)], descending=True),
        s2_order([(3, 8), (1, 2), (5, 6)], descending=True),
        s2_order([(7, 10), (1, 9), (4, 5)], descending=True),
        s2_extreme([(1, 6), (5, 8), (3, 4), (4, 9)]),
        s2_extreme([(7, 10), (1, 3), (5, 12), (4, 5)]),
        s2_extreme([(3, 4), (3, 10), (9, 10), (2, 5)], largest=False),
        s2_extreme([(7, 8), (2, 3), (2, 9), (1, 4)], largest=False),
        s2_extreme(
            [(3, 10), (5, 8), (1, 5), (3, 4)],
            story="Four friends are reading the same book. So far they have read these parts of it: "
                  "{}, {}, {}, {}. Who has read the most?",
            names=("Ada", "Ben", "Cem", "Defne"),
        ),
    ]


# --- S4 / S5: multiplication and division ------------------------------------------
# Options are fractions written exactly as the (mis)procedure produces them, so values
# are (whole, numerator, denominator) tuples: whole = 0 means a plain fraction.

def _num(v) -> Fraction:
    w, n, d = v
    return w + Fraction(n, d)


def _show(v) -> str:
    w, n, d = v
    if d == 1:
        return rf"\( {w + n} \)"
    return rf"\( {w} \frac{{{n}}}{{{d}}} \)" if w else frac(n, d)


def _calc_item(skill, text, answer: Fraction, correct, wrong, difficulty, template) -> dict:
    values = [_num(correct), *(_num(v) for v, _ in wrong)]
    if len(set(values)) != 4:
        raise ValueError(f"two options have the same value in {text}: {values}")
    return _mc_item(skill, text, correct, wrong, fmt=_show, check=lambda v: _num(v) == answer,
                    difficulty=difficulty, template=template)


def s4_fraction_fraction(a, b, c, d, text: str = "") -> dict:
    return _calc_item(
        "S4", text or rf"Calculate: \( \frac{{{a}}}{{{b}}} \times \frac{{{c}}}{{{d}}} \)",
        Fraction(a, b) * Fraction(c, d), (0, a * c, b * d),
        [
            ((0, a + c, b + d), M_MUL_ADD_BOTH),
            ((0, a + c, b * d), M_MUL_ADD_NUM),
            ((0, a * c, b + d), M_MUL_ADD_DEN),
        ],
        difficulty="hard" if text or b * d > 30 else "easy",
        template="s4_word_problem" if text else "s4_fraction_fraction",
    )


def s4_fraction_integer(a, b, n) -> dict:
    return _calc_item(
        "S4", rf"Calculate: \( \frac{{{a}}}{{{b}}} \times {n} \)",
        Fraction(a, b) * n, (0, a * n, b),
        [
            ((0, a * n, b * n), M_INT_BOTH),
            ((0, a, b * n), M_INT_DENOMINATOR),
            ((0, a + b * n, b), M_ADDS),
        ],
        difficulty="easy", template="s4_fraction_integer",
    )


def s4_mixed_integer(w, a, b, n) -> dict:
    return _calc_item(
        "S4", rf"Calculate: \( {w} \frac{{{a}}}{{{b}}} \times {n} \)",
        (w + Fraction(a, b)) * n, (w * n, a * n, b),
        [
            ((w * n, a, b), M_MIXED_FORGETS_FRACTION),
            ((w * n, a, b * n), M_INT_DENOMINATOR),
            ((w + n, a, b), M_ADDS),
        ],
        difficulty="hard", template="s4_mixed_integer",
    )


def draft_s4() -> list[dict]:
    return [
        s4_fraction_fraction(2, 3, 4, 5),
        s4_fraction_fraction(3, 4, 5, 7),
        s4_fraction_fraction(2, 9, 4, 5),
        s4_fraction_integer(2, 7, 3),
        s4_fraction_integer(3, 8, 5),
        s4_fraction_integer(2, 9, 4),
        s4_mixed_integer(2, 1, 5, 3),
        s4_fraction_fraction(
            3, 5, 3, 4,
            text=r"A garden covers \( \frac{3}{4} \) of a field. Vegetables grow in \( \frac{3}{5} \) of the garden. "
                 "What fraction of the field is used for vegetables?",
        ),
    ]


def s5_fraction_integer(a, b, n) -> dict:
    return _calc_item(
        "S5", rf"Calculate: \( \frac{{{a}}}{{{b}}} \div {n} \)",
        Fraction(a, b) / n, (0, a, b * n),
        [
            ((0, a * n, b), M_DIV_NUM_TIMES_INT),
            ((0, a * n, b * n), M_DIV_BOTH_TIMES_INT),
            ((0, b * n, a), M_DIV_FLIPS_FIRST),
        ],
        difficulty="easy", template="s5_fraction_integer",
    )


def s5_fraction_fraction(a, b, c, d) -> dict:
    return _calc_item(
        "S5", rf"Calculate: \( \frac{{{a}}}{{{b}}} \div \frac{{{c}}}{{{d}}} \)",
        Fraction(a, b) / Fraction(c, d), (0, a * d, b * c),
        [
            ((0, b * c, a * d), M_DIV_FLIPS_FIRST),
            ((0, b * d, a * c), M_DIV_FLIPS_BOTH),
            ((0, a * d, b), M_DIV_UNIT_RECIPROCAL),
        ],
        difficulty="hard", template="s5_fraction_fraction",
    )


def s5_integer_fraction(n, c, d, text: str = "") -> dict:
    return _calc_item(
        "S5", text or rf"Calculate: \( {n} \div \frac{{{c}}}{{{d}}} \)",
        n / Fraction(c, d), (0, n * d, c) if n * d % c else (0, n * d // c, 1),
        [
            ((0, n * c, d), M_DIV_JUST_MULTIPLIES),
            ((0, n * d, 1), M_DIV_UNIT_RECIPROCAL),
            ((0, c, n * d), M_DIV_FLIPS_FIRST),
        ],
        difficulty="hard" if text else "easy",
        template="s5_word_problem" if text else "s5_integer_fraction",
    )


def s5_mixed_integer(w, a, b, n) -> dict:
    """Both parts must divide exactly by n."""
    if w % n or a % n:
        raise ValueError("whole part and numerator must be multiples of n")
    return _calc_item(
        "S5", rf"Calculate: \( {w} \frac{{{a}}}{{{b}}} \div {n} \)",
        (w + Fraction(a, b)) / n, (w // n, a // n, b),
        [
            ((w, a // n, b), M_DIV_MIXED_FRACTION_ONLY),
            ((w // n, a, b), M_DIV_MIXED_INTEGER_ONLY),
            ((0, b * n, w * b + a), M_DIV_FLIPS_FIRST),
        ],
        difficulty="hard", template="s5_mixed_integer",
    )


def draft_s5() -> list[dict]:
    return [
        s5_fraction_integer(3, 4, 2),
        s5_fraction_integer(5, 6, 3),
        s5_fraction_integer(4, 7, 5),
        s5_integer_fraction(5, 2, 3),
        s5_fraction_fraction(2, 5, 3, 4),
        s5_fraction_fraction(4, 9, 3, 5),
        s5_mixed_integer(4, 2, 3, 2),
        s5_integer_fraction(
            6, 3, 4,
            text=r"A jug holds \( 6 \) litres of juice. How many bottles of \( \frac{3}{4} \) litre can be filled from it?",
        ),
    ]


def main() -> None:
    items = draft_s1() + draft_s2() + draft_s4() + draft_s5()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(items, f, ensure_ascii=False, indent=1)
    print(f"{len(items)} draft items written to {os.path.normpath(OUT)}")


if __name__ == "__main__":
    main()
