"""Checks on the team-written teaching items (WBS 5.2).

The correct answer is solved again from the question text, independently of the
generator in src/data_prep/draft_team_items.py.
"""
import json
import os
import re
from collections import Counter
from fractions import Fraction

import pytest

PATH = os.path.join(os.path.dirname(__file__), "..", "data", "processed", "team_items_draft.json")
with open(PATH, encoding="utf-8") as f:
    ITEMS = json.load(f)

NUMBER = re.compile(r"(\d+)?\s*\\frac\{(\d+)\}\{(\d+)\}|(\d+)")


def numbers(text):
    """All numbers in a LaTeX text, in order; '2 \\frac{1}{5}' is one mixed number."""
    out = []
    for whole, n, d, integer in NUMBER.findall(text):
        out.append(Fraction(int(integer)) if integer else int(whole or 0) + Fraction(int(n), int(d)))
    return out


def option_is_right(item, option_text):
    q = item["question_text"]
    if item["skill_id"] == "S1":  # put the option in place of '?'
        value = numbers(option_text)[0]
        left, right = q.replace("?", str(value)).split("=")
        return numbers(left) == numbers(right)
    values = numbers(q)
    if "in order from" in q:
        return numbers(option_text) == sorted(values, reverse="largest to smallest" in q)
    if "Who has read the most" in q:
        named = dict(re.findall(r"([A-Z][a-z]+) (\\\( \\frac\{\d+\}\{\d+\} \\\))", q))
        return numbers(named[option_text])[0] == max(values)
    if "is the largest" in q or "is the smallest" in q:
        return numbers(option_text)[0] == (max if "largest" in q else min)(values)
    a, b = values
    return numbers(option_text)[0] == (a / b if r"\div" in q or "How many bottles" in q else a * b)


@pytest.mark.parametrize("item", ITEMS, ids=lambda i: f"{i['skill_id']}-{i['question_text'][:60]}")
def test_item(item):
    options = item["options"]
    assert [o["label"] for o in options] == list("ABCD")
    assert len({o["text"] for o in options}) == 4
    right = [o["label"] for o in options if option_is_right(item, o["text"])]
    assert right == [item["correct_answer"]]  # exactly one right option, and it is the key
    for o in options:  # FR-07: every wrong option has a misconception
        assert (o["misconception_id"] is None) == (o["label"] == item["correct_answer"])
    assert item["difficulty"] in ("easy", "hard")


def test_no_repeated_question():
    assert len({i["question_text"] for i in ITEMS}) == len(ITEMS)


def test_enough_items_to_reach_20_per_skill():
    # Usable Eedi items (24 Nov 2026): S1 3, S2 8, S4 12, S5 12
    count = Counter(i["skill_id"] for i in ITEMS)
    assert count == {"S1": 17, "S2": 12, "S4": 8, "S5": 8}
