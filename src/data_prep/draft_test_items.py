"""WBS 5.2: draft short-answer items for the pre-test and post-test pool (FR-06, FR-08).

Each skill has 4 pairs. The two items of a pair have the same form and difficulty but
different numbers: one is for the pre-test, the other for the post-test (UC-02, UC-04).
With 2 questions per skill and test, two pairs are used per session.

Scoring treats equal values as the same answer (UC-21: 2/4 = 1/2 = 0.5). For this reason
no item can be answered by typing the question back (e.g. "simplify 6/8" is not used).

`known_wrong_answers` maps a wrong value to the Eedi MisconceptionId that produces it, so
that UC-21 can record a misconception. Values are computed from the misconception itself.

These are DRAFTS: status 'pending', created_by 'claude-draft'. A team member must approve
each one before it is used (FR-11).

Output: data/processed/test_items_draft.json
Usage: python src/data_prep/draft_test_items.py
"""
from __future__ import annotations

import json
import os
from fractions import Fraction as F

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "..", "data", "processed", "test_items_draft.json")


def tex(n, d) -> str:
    return rf"\frac{{{n}}}{{{d}}}"


def item(text: str, answer, wrong: list) -> dict:
    """wrong: list of (value, misconception_id)."""
    answer = F(answer)
    values = [answer, *(F(v) for v, _ in wrong)]
    if len(set(values)) != len(values):
        raise ValueError(f"two answers have the same value in {text}: {values}")
    return {
        "question_text": text,
        "correct_answer": str(answer),  # canonical value, e.g. '3/20' or '15'
        "known_wrong_answers": [{"value": str(F(v)), "misconception_id": m} for v, m in wrong],
    }


# --- S1: equivalent fractions. Misconceptions: 1429 adds instead of multiplying,
# 6 writes the multiplier, 120 keeps the number unchanged. ---

def s1_numerator(a, b, d) -> dict:
    """a/b = ?/d, where d is a multiple or a divisor of b."""
    factor = F(d, b) if d > b else F(b, d)
    return item(rf"What number should replace the question mark? \( {tex(a, b)} = {tex('?', d)} \)",
                F(a, b) * d, [(a + d - b, 1429), (factor, 6), (a, 120)])


def s1_denominator(a, b, n) -> dict:
    """a/b = n/?."""
    return item(rf"What number should replace the question mark? \( {tex(a, b)} = {tex(n, '?')} \)",
                F(b * n, a), [(b + n - a, 1429), (b, 120)])


# --- S2: ordering. 2212 mixes up smallest and largest, 2030 larger denominator = larger
# fraction, 684 compares numerators only. ---

def s2_extreme(fs, largest: bool) -> dict:
    pick, opposite = (max, min) if largest else (min, max)
    listed = ", ".join(rf"\( {tex(*f)} \)" for f in fs)
    return item(
        f"Type the {'largest' if largest else 'smallest'} of these fractions: {listed}",
        pick(F(*f) for f in fs),
        [(opposite(F(*f) for f in fs), 2212),
         (F(*pick(fs, key=lambda f: f[1])), 2030),
         (F(*pick(fs, key=lambda f: f[0])), 684)],
    )


def s2_smallest_whole(d, a, b) -> dict:
    """Smallest whole number with ?/d > a/b."""
    return item(rf"What is the smallest whole number that makes this true? \( {tex('?', d)} > {tex(a, b)} \)",
                next(n for n in range(d + 1) if F(n, d) > F(a, b)), [(a + 1, 684)])


def s2_largest_whole(d, a, b) -> dict:
    """Largest whole number with ?/d < a/b."""
    return item(rf"What is the largest whole number that makes this true? \( {tex('?', d)} < {tex(a, b)} \)",
                next(n for n in range(d, -1, -1) if F(n, d) < F(a, b)), [(a - 1, 684)])


# --- S3: addition and subtraction. 217 / 172 top and bottom separately, 1909 numerators
# only and the larger denominator, 202 multiplies, 1514 adds instead of subtracting. ---

def s3_add(a, b, c, d) -> dict:
    return item(rf"Calculate: \( {tex(a, b)} + {tex(c, d)} \)", F(a, b) + F(c, d),
                [(F(a + c, b + d), 217), (F(a + c, max(b, d)), 1909), (F(a * c, b * d), 202)])


def s3_subtract(a, b, c, d) -> dict:
    return item(rf"Calculate: \( {tex(a, b)} - {tex(c, d)} \)", F(a, b) - F(c, d),
                [(F(a - c, b - d), 172), (F(a - c, max(b, d)), 1909), (F(a, b) + F(c, d), 1514)])


def s3_add_mixed(w, a, b, v, c, d) -> dict:
    return item(rf"Calculate: \( {w} {tex(a, b)} + {v} {tex(c, d)} \)", w + v + F(a, b) + F(c, d),
                [(w + v + F(a + c, b + d), 217), (w + v + F(a + c, max(b, d)), 1909)])


# --- S4: multiplication. ---

def s4_fractions(a, b, c, d, text=None) -> dict:
    return item(text or rf"Calculate: \( {tex(a, b)} \times {tex(c, d)} \)", F(a, b) * F(c, d),
                [(F(a + c, b + d), 1980), (F(a + c, b * d), 317), (F(a * c, b + d), 1280)])


def s4_integer(a, b, n) -> dict:
    return item(rf"Calculate: \( {tex(a, b)} \times {n} \)", F(a, b) * n,
                [(F(a * n, b * n), 1976), (F(a, b * n), 78), (F(a, b) + n, 1416)])


def s4_mixed(w, a, b, n) -> dict:
    return item(rf"Calculate: \( {w} {tex(a, b)} \times {n} \)", (w + F(a, b)) * n,
                [(w * n + F(a, b), 1807), (w * n + F(a, b * n), 78), (w + n + F(a, b), 1416)])


# --- S5: division. ---

def s5_by_integer(a, b, n) -> dict:
    return item(rf"Calculate: \( {tex(a, b)} \div {n} \)", F(a, b) / n,
                [(F(a * n, b), 609), (F(a, b), 1621), (F(b, a) * n, 1152)])


def s5_fractions(a, b, c, d) -> dict:
    return item(rf"Calculate: \( {tex(a, b)} \div {tex(c, d)} \)", F(a, b) / F(c, d),
                [(F(b, a) * F(c, d), 1152), (F(b, a) * F(d, c), 1749), (F(a, b) * d, 839)])


def s5_integer_by(n, c, d, text=None) -> dict:
    return item(text or rf"Calculate: \( {n} \div {tex(c, d)} \)", n / F(c, d),
                [(n * F(c, d), 733), (n * d, 839), (F(1, n) * F(c, d), 1152)])


# --- S6: conversion. The answer is always a plain number in the blank, so the student
# cannot get the point by typing the given fraction or decimal back. ---

def s6_fraction_to_percent(a, b) -> dict:
    return item(rf"What number should replace the question mark? \( {tex(a, b)} = ?\% \)", F(a, b) * 100,
                [(a, 800), (b, 292), (int(f"{a}{b}"), 1786)])


def s6_decimal_to_percent(dec: str) -> dict:
    """dec has one significant figure in the hundredths, e.g. '0.07'."""
    return item(rf"What number should replace the question mark? \( {dec} = ?\% \)", F(dec) * 100,
                [(F(dec) * 10, 61), (F(dec) * 1000, 1632)])


def s6_percent_to_fraction(p, d) -> dict:
    return item(rf"What number should replace the question mark? \( {p}\% = {tex('?', d)} \)", F(p, 100) * d,
                [(p, 2361), (F(p, 10) * d, 619)])


def s6_decimal_to_fraction(dec: str, d) -> dict:
    return item(rf"What number should replace the question mark? \( {dec} = {tex('?', d)} \)", F(dec) * d,
                [(F(dec) * 100, 120)])


# (skill, difficulty, template, pre-test/post-test pair)
def draft_pairs() -> list[tuple]:
    recipe = (r"A recipe needs \( \frac{5}{8} \) kg of flour. Elif makes \( \frac{2}{5} \) of the recipe. "
              "How many kg of flour does Elif need?")
    ribbon = (r"A ribbon is \( \frac{5}{6} \) m long. Deniz uses \( \frac{3}{4} \) of the ribbon. "
              "How many metres of ribbon does Deniz use?")
    rope = r"A rope is \( 8 \) m long. How many pieces of \( \frac{2}{5} \) m can be cut from it?"
    tank = r"A tank holds \( 9 \) litres of water. How many cups of \( \frac{3}{8} \) litre can be filled from it?"
    return [
        ("S1", "easy", "numerator_expand", s1_numerator(4, 7, 21), s1_numerator(5, 9, 27)),
        ("S1", "easy", "denominator_expand", s1_denominator(3, 8, 6), s1_denominator(4, 11, 8)),
        ("S1", "hard", "numerator_reduce", s1_numerator(12, 18, 9), s1_numerator(14, 20, 10)),
        ("S1", "hard", "denominator_reduce", s1_denominator(15, 24, 5), s1_denominator(12, 21, 4)),
        ("S2", "easy", "smallest_whole", s2_smallest_whole(8, 3, 4), s2_smallest_whole(10, 2, 5)),
        ("S2", "hard", "largest_whole", s2_largest_whole(9, 3, 4), s2_largest_whole(7, 4, 5)),
        ("S2", "hard", "largest_of_four", s2_extreme([(4, 9), (2, 3), (1, 6), (3, 10)], True),
         s2_extreme([(7, 10), (5, 6), (1, 5), (5, 12)], True)),
        ("S2", "hard", "smallest_of_four", s2_extreme([(4, 9), (5, 6), (5, 12), (7, 8)], False),
         s2_extreme([(7, 8), (3, 4), (3, 10), (2, 5)], False)),
        ("S3", "easy", "add_related_denominators", s3_add(1, 4, 3, 8), s3_add(1, 5, 3, 10)),
        ("S3", "hard", "add_different_denominators", s3_add(2, 5, 1, 4), s3_add(3, 7, 1, 2)),
        ("S3", "hard", "subtract_different_denominators", s3_subtract(7, 8, 2, 3), s3_subtract(8, 9, 3, 4)),
        ("S3", "hard", "add_mixed", s3_add_mixed(3, 1, 4, 1, 2, 3), s3_add_mixed(2, 1, 3, 4, 2, 5)),
        ("S4", "easy", "fraction_integer", s4_integer(3, 11, 2), s4_integer(3, 10, 3)),
        ("S4", "easy", "fraction_fraction", s4_fractions(2, 5, 3, 7), s4_fractions(3, 8, 3, 5)),
        ("S4", "hard", "mixed_integer", s4_mixed(1, 2, 7, 3), s4_mixed(2, 1, 9, 4)),
        ("S4", "hard", "word_problem", s4_fractions(2, 5, 5, 8, recipe), s4_fractions(3, 4, 5, 6, ribbon)),
        ("S5", "easy", "fraction_integer", s5_by_integer(4, 9, 5), s5_by_integer(2, 11, 3)),
        ("S5", "easy", "integer_fraction", s5_integer_by(4, 3, 5), s5_integer_by(3, 2, 7)),
        ("S5", "hard", "fraction_fraction", s5_fractions(4, 7, 3, 5), s5_fractions(2, 9, 3, 4)),
        ("S5", "hard", "word_problem", s5_integer_by(8, 2, 5, rope), s5_integer_by(9, 3, 8, tank)),
        ("S6", "easy", "fraction_to_percent", s6_fraction_to_percent(7, 20), s6_fraction_to_percent(9, 25)),
        ("S6", "easy", "decimal_to_percent", s6_decimal_to_percent("0.07"), s6_decimal_to_percent("0.03")),
        ("S6", "hard", "percent_to_fraction", s6_percent_to_fraction(45, 20), s6_percent_to_fraction(28, 25)),
        ("S6", "hard", "decimal_to_fraction", s6_decimal_to_fraction("0.35", 20), s6_decimal_to_fraction("0.44", 25)),
    ]


def build() -> list[dict]:
    items = []
    for skill, difficulty, template, pre, post in draft_pairs():
        for form, body in (("A", pre), ("B", post)):
            items.append({
                "skill_id": skill,
                "pool": "test",
                "item_format": "short_answer",
                "pair_id": f"{skill}_{template}",
                "form": form,
                "difficulty": difficulty,
                **body,
                "source": "team",
                "license": "project (team-written)",
                "status": "pending",
                "created_by": "claude-draft",
            })
    return items


def main() -> None:
    items = build()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(items, f, ensure_ascii=False, indent=1)
    print(f"{len(items)} draft test items written to {os.path.normpath(OUT)}")


if __name__ == "__main__":
    main()
