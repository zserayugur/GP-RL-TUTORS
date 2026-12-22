"""Checks on the short-answer pre-test / post-test drafts (WBS 5.2).

Answers are solved again from the question text, independently of the generator.
"""
import json
import os
import re
from collections import Counter, defaultdict
from fractions import Fraction

import pytest

DATA = os.path.join(os.path.dirname(__file__), "..", "data", "processed")
with open(os.path.join(DATA, "test_items_draft.json"), encoding="utf-8") as f:
    ITEMS = json.load(f)
with open(os.path.join(DATA, "team_items_draft.json"), encoding="utf-8") as f:
    TEACHING = json.load(f)

NUMBER = re.compile(r"(?:(\d+)\s*)?\\frac\{(\d+)\}\{(\d+)\}|(\d+(?:\.\d+)?)")


def numbers(text):
    return [
        Fraction(plain) if plain else int(whole or 0) + Fraction(int(n), int(d))
        for whole, n, d, plain in NUMBER.findall(text)
    ]


def side(text):
    """Value of one side of an equation, with an optional % sign."""
    return numbers(text)[0] / (100 if "%" in text else 1)


def is_right(question, answer: Fraction) -> bool:
    math = " ".join(re.findall(r"\\\((.*?)\\\)", question))
    if "?" in math:
        # put the answer in the blank and check the (in)equality
        relation = re.search(r"[=<>]", math)[0]
        left, right = math.split(relation)

        def value(s, x):
            blank = re.search(r"\\frac\{(\?|\d+)\}\{(\?|\d+)\}", s)
            if blank and "?" in blank[0]:
                n, d = (x if g == "?" else Fraction(g) for g in blank.groups())
                return n / d
            return x / 100 if "?" in s else side(s)

        def holds(x):
            a, b = value(left, x), value(right, x)
            return {"=": a == b, "<": a < b, ">": a > b}[relation]

        if relation == "=":
            return holds(answer)
        step = -1 if "smallest" in question else 1
        return answer.denominator == 1 and holds(answer) and not holds(answer + step)
    values = numbers(question)
    if question.startswith("Type the"):
        return answer == (max if "largest" in question else min)(values)
    a, b = values
    if " + " in math:
        return answer == a + b
    if " - " in math:
        return answer == a - b
    if r"\div" in math or "How many pieces" in question or "How many cups" in question:
        return answer == a / b
    assert r"\times" in math or "of the" in question
    return answer == a * b


@pytest.mark.parametrize("item", ITEMS, ids=lambda i: f"{i['pair_id']}-{i['form']}")
def test_item(item):
    assert is_right(item["question_text"], Fraction(item["correct_answer"]))
    wrong = [Fraction(w["value"]) for w in item["known_wrong_answers"]]
    assert wrong and len(set(wrong)) == len(wrong)
    assert not any(is_right(item["question_text"], w) for w in wrong)
    assert all(isinstance(w["misconception_id"], int) for w in item["known_wrong_answers"])


def test_every_skill_has_four_parallel_pairs():
    pairs = defaultdict(list)
    for i in ITEMS:
        pairs[i["pair_id"]].append(i)
    assert Counter(p[0]["skill_id"] for p in pairs.values()) == {f"S{k}": 4 for k in range(1, 7)}
    for a, b in pairs.values():
        assert (a["form"], b["form"]) == ("A", "B")
        assert (a["skill_id"], a["difficulty"]) == (b["skill_id"], b["difficulty"])
        assert a["correct_answer"] != b["correct_answer"]
        assert [w["misconception_id"] for w in a["known_wrong_answers"]] == [
            w["misconception_id"] for w in b["known_wrong_answers"]]


def test_test_pool_does_not_repeat_teaching_drafts():
    def key(i):
        return i["skill_id"], tuple(sorted(re.findall(r"\d+(?:\.\d+)?", i["question_text"])))

    assert len({key(i) for i in ITEMS}) == len(ITEMS)
    assert not {key(i) for i in ITEMS} & {key(i) for i in TEACHING}
