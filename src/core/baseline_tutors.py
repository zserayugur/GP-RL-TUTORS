"""Three baseline tutors (WBS 7.2, FR-EXP-08, DD-12).

  - RandomTutor:          picks any allowed action with equal probability.
  - FixedCurriculumTutor: same lesson plan for every student, S1 to S6.
  - RuleBasedTutor:       mastery learning driven by the BKT tracker estimate.

Every tutor has the same interface: `reset(seed)` once per session, then
`act(obs, action_mask)` at each step. They receive only the 143-dim observation
and the action mask, never the environment or the simulator, so they cannot read
the hidden state and they run unchanged on Simulators A, B and C.

The privileged teacher (upper reference) is not a baseline and is not here.
"""
from __future__ import annotations

from typing import Protocol

import numpy as np

from .fraction_tutor_env import (
    ACTION_NAMES,
    ACTIONS_PER_SKILL,
    FINISH_ACTION,
    LAST_N_ANSWERS_DEFAULT,
    NUM_SKILLS,
    SKILL_PREREQS,
)

# --- Observation blocks used here --------------------------------------------
# Same order as FractionTutorEnv._build_observation with the default settings
# (last_n_answers=3, 3 misconception classes). test_baseline_tutors.py checks
# these positions against the env, so a layout change makes a test fail.
OBS_MASTERY = slice(6, 12)  # BKT tracker estimate per skill
OBS_LAST_ANSWERS = slice(30, 30 + NUM_SKILLS * LAST_N_ANSWERS_DEFAULT)  # newest first; 1/0, 0.5 = none
OBS_LAST_ACTION = slice(104, 111)  # one-hot: 6 action types + "finish"
OBS_LAST_SKILL = slice(111, 117)  # one-hot: skill of the last action

QUESTION_ACTIONS = ("easy_question", "hard_question")


def action_id(skill: int, action_name: str) -> int:
    return skill * ACTIONS_PER_SKILL + ACTION_NAMES.index(action_name)


class Tutor(Protocol):
    name: str

    def reset(self, seed: int | None = None) -> None: ...

    def act(self, obs: np.ndarray, action_mask: np.ndarray) -> int: ...


class RandomTutor:
    """Uniform choice over the allowed actions, including "finish" once allowed."""

    name = "random"

    def __init__(self) -> None:
        self._rng = np.random.default_rng()

    def reset(self, seed: int | None = None) -> None:
        self._rng = np.random.default_rng(seed)

    def act(self, obs: np.ndarray, action_mask: np.ndarray) -> int:
        return int(self._rng.choice(np.flatnonzero(action_mask)))


# One 10-step lesson per skill: 6 skills x 10 steps = H (60).
# ASSUMPTION: our own explain -> example -> practise plan, not tuned on results.
LESSON_PLAN: tuple[str, ...] = (
    "short_lecture",
    "worked_example",
    "easy_question",
    "easy_question",
    "hint",
    "easy_question",
    "worked_example",
    "hard_question",
    "hint",
    "hard_question",
)


class FixedCurriculumTutor:
    """Same plan for every student: LESSON_PLAN on S1, then S2, ... S6.

    It does not adapt to the answers. The only exception is forced by the env:
    when the prerequisite mask blocks the planned skill, that step is spent on
    the prerequisite instead. The plan still moves on, so pacing stays fixed.
    """

    name = "fixed_curriculum"

    def __init__(self, lesson_plan: tuple[str, ...] = LESSON_PLAN) -> None:
        self._plan = [(skill, name) for skill in range(NUM_SKILLS) for name in lesson_plan]
        self._step = 0

    def reset(self, seed: int | None = None) -> None:
        self._step = 0

    def act(self, obs: np.ndarray, action_mask: np.ndarray) -> int:
        if self._step >= len(self._plan) and action_mask[FINISH_ACTION]:
            return FINISH_ACTION
        skill, name = self._plan[self._step % len(self._plan)]
        self._step += 1
        while not action_mask[action_id(skill, "easy_question")]:  # skill blocked
            skill = SKILL_PREREQS[skill][0]
        action = action_id(skill, name)
        return action if action_mask[action] else action_id(skill, "easy_question")


# Mastery learning threshold of the Cognitive Tutor (Corbett & Anderson, 1994).
MASTERY_THRESHOLD = 0.95
# ASSUMPTION: above this estimate the tutor asks hard questions. Not tuned.
HARD_QUESTION_THRESHOLD = 0.80
# ASSUMPTION: help after 1, 2, 3 wrong answers in a row on the skill.
HELP_LADDER = ("hint", "worked_example", "short_lecture")


class RuleBasedTutor:
    """Mastery learning on the BKT tracker estimate ("BKT without RL").

    1. Work on the first allowed skill (S1..S6) with estimate < 0.95.
    2. After a wrong answer, help once, then ask again: misconception feedback
       if it is available, otherwise hint -> worked example -> short lecture as
       wrong answers in a row increase. A masked step of this ladder is skipped,
       so with the short lecture masked it stays at the worked example.
    3. Otherwise ask: easy question below 0.80, hard question above.
    4. When every skill is at 0.95, finish.
    """

    name = "rule_based"

    def __init__(
        self,
        mastery_threshold: float = MASTERY_THRESHOLD,
        hard_question_threshold: float = HARD_QUESTION_THRESHOLD,
    ) -> None:
        self.mastery_threshold = mastery_threshold
        self.hard_question_threshold = hard_question_threshold

    def reset(self, seed: int | None = None) -> None:
        pass  # everything it needs is in the observation

    def act(self, obs: np.ndarray, action_mask: np.ndarray) -> int:
        mastery = obs[OBS_MASTERY]
        allowed = [k for k in range(NUM_SKILLS) if action_mask[action_id(k, "easy_question")]]
        to_learn = [k for k in allowed if mastery[k] < self.mastery_threshold]

        if not to_learn:
            if action_mask[FINISH_ACTION]:
                return FINISH_ACTION
            # "finish" is still masked: review the weakest skill meanwhile.
            return action_id(min(allowed, key=lambda k: mastery[k]), "easy_question")

        skill = to_learn[0]
        wrong_in_a_row = self._wrong_in_a_row(obs, skill)
        if wrong_in_a_row and self._just_asked(obs, skill):
            feedback = action_id(skill, "misconception_feedback")
            if action_mask[feedback]:
                return feedback
            ladder = [h for h in (action_id(skill, name) for name in HELP_LADDER) if action_mask[h]]
            if ladder:
                return ladder[min(wrong_in_a_row, len(ladder)) - 1]

        hard = mastery[skill] >= self.hard_question_threshold
        return action_id(skill, "hard_question" if hard else "easy_question")

    @staticmethod
    def _wrong_in_a_row(obs: np.ndarray, skill: int) -> int:
        answers = obs[OBS_LAST_ANSWERS].reshape(NUM_SKILLS, LAST_N_ANSWERS_DEFAULT)[skill]
        count = 0
        for a in answers:  # newest first
            if a != 0.0:
                break
            count += 1
        return count

    @staticmethod
    def _just_asked(obs: np.ndarray, skill: int) -> bool:
        asked = any(obs[OBS_LAST_ACTION][ACTION_NAMES.index(a)] == 1.0 for a in QUESTION_ACTIONS)
        return asked and obs[OBS_LAST_SKILL][skill] == 1.0


def all_baselines() -> list[Tutor]:
    return [FixedCurriculumTutor(), RandomTutor(), RuleBasedTutor()]
