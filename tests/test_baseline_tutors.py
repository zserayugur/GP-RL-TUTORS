import inspect

import numpy as np
import pytest

from src.core.baseline_tutors import (
    HELP_LADDER,
    LESSON_PLAN,
    OBS_LAST_ACTION,
    OBS_LAST_ANSWERS,
    OBS_LAST_SKILL,
    OBS_MASTERY,
    FixedCurriculumTutor,
    RandomTutor,
    RuleBasedTutor,
    action_id,
    all_baselines,
)
from src.core.fraction_tutor_env import (
    ACTION_COST,
    ACTION_NAMES,
    ACTIONS_PER_SKILL,
    FINISH_ACTION,
    LAMBDA_COST,
    MAX_STEPS_H,
    NUM_ACTIONS,
    NUM_SKILLS,
    OBS_DIM,
    FractionTutorEnv,
    HiddenState,
)
from src.core.run_baselines import action_shares, run_session
from src.core.simulator_a_bkt import PROFILES, SimulatorA, make_env


def make_obs(mastery, answers=None, last=None):
    """Hand-made observation. answers: {skill: newest-first list}; last: (skill, action name)."""
    obs = np.zeros(OBS_DIM, dtype=np.float32)
    obs[OBS_MASTERY] = mastery
    window = np.full((NUM_SKILLS, 3), 0.5, dtype=np.float32)
    for skill, seq in (answers or {}).items():
        window[skill, : len(seq)] = seq
    obs[OBS_LAST_ANSWERS] = window.flatten()
    if last is not None:
        obs[OBS_LAST_ACTION.start + ACTION_NAMES.index(last[1])] = 1.0
        obs[OBS_LAST_SKILL.start + last[0]] = 1.0
    return obs


def make_mask(finish=True, feedback=False):
    mask = np.ones(NUM_ACTIONS, dtype=bool)
    mask[FINISH_ACTION] = finish
    for k in range(NUM_SKILLS):
        mask[action_id(k, "misconception_feedback")] = feedback
    return mask


# -- The observation positions the tutors read must match the env ---------------

def test_observation_positions_match_env():
    env = make_env()
    env.reset(seed=1)
    for action in (action_id(0, "easy_question"), action_id(3, "hard_question"), action_id(3, "hint")):
        obs, *_ = env.step(action)
    assert np.allclose(obs[OBS_MASTERY], env._bkt_tracker.estimate())
    assert np.array_equal(obs[OBS_LAST_ANSWERS], env._encode_last_n_answers())
    assert obs[OBS_LAST_ACTION].tolist() == [0, 0, 1, 0, 0, 0, 0]  # hint
    assert obs[OBS_LAST_SKILL].tolist() == [0, 0, 0, 1, 0, 0]  # S4


# -- FR-EXP-08: all three produce error-free sessions ---------------------------

@pytest.mark.parametrize("tutor", all_baselines(), ids=lambda t: t.name)
@pytest.mark.parametrize("profile", sorted(PROFILES))
def test_sessions_run_without_errors(tutor, profile):
    env = make_env(profile=profile)
    for seed in range(50):  # env.step raises if a masked action is chosen
        assert 1 <= run_session(env, tutor, seed).steps <= MAX_STEPS_H


@pytest.mark.parametrize("tutor", all_baselines(), ids=lambda t: t.name)
def test_same_seed_gives_same_session(tutor):
    env = make_env()
    assert run_session(env, tutor, 7) == run_session(env, tutor, 7)


@pytest.mark.parametrize("tutor", all_baselines(), ids=lambda t: t.name)
def test_works_with_a_student_that_shows_misconceptions(tutor):
    """Simulator A never reports a misconception; B and C will."""

    class AlwaysWrong:
        def reset(self, seed=None):
            return HiddenState(np.zeros(NUM_SKILLS, dtype=np.float32), "p", "s")

        def answer(self, skill, action_name):
            return False, 1

        def teach(self, skill, action_name):
            pass

        def expected_test_score(self, skills=None):
            return 0.2

        def sampled_test_score(self, items_per_skill=2, skills=None):
            return 0.2

    env = FractionTutorEnv(AlwaysWrong())
    for seed in range(20):
        result = run_session(env, tutor, seed)
    if tutor.name == "rule_based":  # question on S1, help on S1, question, help, ...
        assert result.actions[::2] == [action_id(0, "easy_question")] * 30
        help_actions = {action_id(0, name) for name in (*HELP_LADDER, "misconception_feedback")}
        assert set(result.actions[1::2]) <= help_actions


# -- No access to the hidden state ----------------------------------------------

@pytest.mark.parametrize("tutor", all_baselines(), ids=lambda t: t.name)
def test_tutors_get_only_observation_and_mask(tutor):
    assert list(inspect.signature(tutor.act).parameters) == ["obs", "action_mask"]


# -- Random ---------------------------------------------------------------------

def test_random_uses_every_allowed_action_and_only_those():
    tutor = RandomTutor()
    tutor.reset(seed=0)
    mask = np.zeros(NUM_ACTIONS, dtype=bool)
    mask[[2, 9, FINISH_ACTION]] = True
    assert {tutor.act(np.zeros(OBS_DIM), mask) for _ in range(200)} == {2, 9, FINISH_ACTION}


# -- Fixed curriculum -----------------------------------------------------------

def test_fixed_plan_fills_the_session_in_skill_order():
    tutor = FixedCurriculumTutor()
    tutor.reset()
    actions = [tutor.act(np.zeros(OBS_DIM), make_mask()) for _ in range(MAX_STEPS_H)]
    assert actions == [action_id(k, a) for k in range(NUM_SKILLS) for a in LESSON_PLAN]
    assert tutor.act(np.zeros(OBS_DIM), make_mask()) == FINISH_ACTION


def test_fixed_goes_to_prerequisite_when_skill_is_blocked():
    tutor = FixedCurriculumTutor()
    tutor.reset()
    for _ in range(len(LESSON_PLAN)):
        tutor.act(np.zeros(OBS_DIM), make_mask())
    mask = make_mask()
    mask[action_id(1, ACTION_NAMES[0]) : action_id(2, ACTION_NAMES[0])] = False  # S2 blocked
    assert tutor.act(np.zeros(OBS_DIM), mask) == action_id(0, LESSON_PLAN[0])
    # the plan moved on: next step is the second lesson action, on S2 again
    assert tutor.act(np.zeros(OBS_DIM), make_mask()) == action_id(1, LESSON_PLAN[1])


# -- Rule-based -----------------------------------------------------------------

def test_rule_works_on_first_skill_below_threshold():
    obs = make_obs([0.96, 0.97, 0.5, 0.2, 0.2, 0.2])
    assert RuleBasedTutor().act(obs, make_mask()) == action_id(2, "easy_question")


def test_rule_asks_hard_question_when_estimate_is_high():
    obs = make_obs([0.85] * NUM_SKILLS)
    assert RuleBasedTutor().act(obs, make_mask()) == action_id(0, "hard_question")


@pytest.mark.parametrize(
    "answers, help_action",
    [([0, 1, 1], "hint"), ([0, 0, 1], "worked_example"), ([0, 0, 0], "short_lecture")],
)
def test_rule_help_grows_with_wrong_answers(answers, help_action):
    obs = make_obs([0.5] * NUM_SKILLS, {0: answers}, last=(0, "easy_question"))
    assert RuleBasedTutor().act(obs, make_mask()) == action_id(0, help_action)


@pytest.mark.parametrize(
    "answers, help_action",
    [([0, 1, 1], "hint"), ([0, 0, 1], "worked_example"), ([0, 0, 0], "worked_example")],
)
def test_rule_skips_a_masked_lecture(answers, help_action):
    mask = make_mask()
    mask[[action_id(k, "short_lecture") for k in range(NUM_SKILLS)]] = False
    obs = make_obs([0.5] * NUM_SKILLS, {0: answers}, last=(0, "easy_question"))
    assert RuleBasedTutor().act(obs, mask) == action_id(0, help_action)


@pytest.mark.parametrize("closed", [("short_lecture",), ("short_lecture", "misconception_feedback")])
@pytest.mark.parametrize("tutor", all_baselines(), ids=lambda t: t.name)
def test_sessions_run_with_teaching_actions_closed(tutor, closed):
    env = make_env()
    env_mask = env.action_masks
    closed_ids = [action_id(k, name) for k in range(NUM_SKILLS) for name in closed]

    def mask_with_closed_actions():
        mask = env_mask()
        mask[closed_ids] = False
        return mask

    env.action_masks = mask_with_closed_actions  # env.step checks this mask too
    for seed in range(50):
        assert not set(closed_ids) & set(run_session(env, tutor, seed).actions)


def test_rule_asks_again_after_helping():
    obs = make_obs([0.5] * NUM_SKILLS, {0: [0]}, last=(0, "hint"))
    assert RuleBasedTutor().act(obs, make_mask()) == action_id(0, "easy_question")


def test_rule_prefers_misconception_feedback_when_available():
    obs = make_obs([0.5] * NUM_SKILLS, {0: [0]}, last=(0, "easy_question"))
    assert RuleBasedTutor().act(obs, make_mask(feedback=True)) == action_id(0, "misconception_feedback")


def test_rule_finishes_only_when_all_mastered_and_allowed():
    obs = make_obs([0.99, 0.98, 0.96, 0.99, 0.99, 0.99])
    assert RuleBasedTutor().act(obs, make_mask()) == FINISH_ACTION
    assert RuleBasedTutor().act(obs, make_mask(finish=False)) == action_id(2, "easy_question")


# -- Runner ---------------------------------------------------------------------

def test_session_result_adds_up():
    env = make_env()
    result = run_session(env, FixedCurriculumTutor(), seed=3)
    # Reward's pre-test reference, NOT env.pretest_scores (that block is the
    # real, sampled, observable pre-test shown to the policy - it must never
    # match the privileged expected_test_score() used for reward; see
    # test_pretest_scores_block_never_uses_expected_test_score, Seray's
    # finding, 23 Aralik).
    pre = env._pretest_score_for_reward
    post = env.student_model.expected_test_score()
    assert result.gain == pytest.approx((post - pre) / (1 - pre), abs=1e-6)
    # from the actions taken, not from LESSON_PLAN: a masked lecture becomes an easy question
    assert result.cost == pytest.approx(
        sum(ACTION_COST[ACTION_NAMES[a % ACTIONS_PER_SKILL]] for a in result.actions if a != FINISH_ACTION)
    )
    assert result.reward == pytest.approx(result.gain - LAMBDA_COST * result.cost)
    assert sum(action_shares([result]).values()) == pytest.approx(1.0)


def test_tutors_run_for_every_effect_multiplier():
    """Tutors must run for every action-effect setting (WBS 6.4 is still open)."""
    for m in (0.0, 0.5, 2.0):
        sim = SimulatorA(action_effects={"hint": m, "worked_example": m, "short_lecture": m})
        for tutor in all_baselines():
            run_session(FractionTutorEnv(sim), tutor, seed=0)
