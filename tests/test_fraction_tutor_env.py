import dataclasses

import numpy as np
import pytest

from src.core.fraction_tutor_env import (
    ACTION_NAMES,
    FINISH_ACTION,
    MIN_STEPS_BEFORE_FINISH,
    NUM_ACTIONS,
    NUM_SKILLS,
    OBS_DIM,
    FractionTutorEnv,
    HiddenState,
)


class FakeStudentModel:
    """Deterministic stand-in for Simulator A/B/C used only in tests."""

    def __init__(self, always_correct: bool = True, test_score: float = 0.5, sampled_test_score: float | None = None):
        self.always_correct = always_correct
        self.test_score = test_score
        # Distinct default so tests can tell expected vs sampled apart.
        self.sampled_test_score_value = test_score if sampled_test_score is None else sampled_test_score
        self.taught: list[tuple[int, str]] = []  # records teach() calls, for assertions

    def reset(self, seed=None) -> HiddenState:
        return HiddenState(
            true_mastery=np.full(NUM_SKILLS, 0.9, dtype=np.float32),
            student_profile_id="student-secret-42",
            simulator_id="sim-A-bkt",
            misconception_assignment={0: 1},
        )

    def answer(self, skill: int, action_name: str):
        correct = self.always_correct
        return correct, None if correct else 1

    def teach(self, skill: int, action_name: str) -> None:
        self.taught.append((skill, action_name))

    def expected_test_score(self, skills: list[int] | None = None) -> float:
        return self.test_score

    def sampled_test_score(self, items_per_skill: int = 2, skills: list[int] | None = None) -> float:
        return self.sampled_test_score_value


def make_env(**kwargs) -> FractionTutorEnv:
    return FractionTutorEnv(student_model=FakeStudentModel(), **kwargs)


def set_tracker_belief(env: FractionTutorEnv, skill: int, value: float) -> None:
    """Test-only helper: force the policy-side BKT tracker's belief for a skill
    (white-box setup, since the tracker only updates from observed answers)."""
    env._bkt_tracker._belief[skill] = value


def test_action_space_is_37():
    env = make_env()
    assert env.action_space.n == NUM_ACTIONS == 37
    assert FINISH_ACTION == 36


def test_observation_space_is_143():
    env = make_env()
    assert env.observation_space.shape == (143,)
    assert OBS_DIM == 143


def test_reset_observation_matches_space():
    env = make_env()
    obs, info = env.reset(seed=0)
    assert obs.shape == (OBS_DIM,)
    assert env.observation_space.contains(obs)
    assert info == {}


def test_finish_action_masked_for_first_six_steps():
    env = make_env()
    env.reset(seed=0)
    for t in range(MIN_STEPS_BEFORE_FINISH):
        mask = env.action_masks()
        assert mask[FINISH_ACTION] is np.bool_(False) or mask[FINISH_ACTION] == False
        env.step(0)  # S1 easy_question, always available
    mask = env.action_masks()
    assert mask[FINISH_ACTION] == True


def test_finish_action_raises_while_masked():
    env = make_env()
    env.reset(seed=0)
    with pytest.raises(ValueError):
        env.step(FINISH_ACTION)


def test_finish_action_allowed_after_min_steps():
    env = make_env()
    env.reset(seed=0)
    for _ in range(MIN_STEPS_BEFORE_FINISH):
        env.step(0)
    obs, reward, terminated, truncated, info = env.step(FINISH_ACTION)
    assert terminated is True
    assert obs.shape == (OBS_DIM,)


def test_episode_truncates_at_max_steps():
    env = make_env(max_steps=10, min_steps_before_finish=100)
    env.reset(seed=0)
    terminated = truncated = False
    steps = 0
    while not (terminated or truncated):
        _, _, terminated, truncated, _ = env.step(0)
        steps += 1
    assert steps == 10
    assert truncated is True


# -- Hidden state must never reach the policy ---------------------------

def test_hidden_state_not_in_reset_observation_or_info():
    env = make_env()
    obs, info = env.reset(seed=0)
    assert info == {}
    hidden = env.hidden_state
    for leaked_value in (
        hidden.student_profile_id,
        hidden.simulator_id,
    ):
        assert leaked_value not in str(obs)
        assert leaked_value not in str(info)
    assert not np.any(np.isin(hidden.true_mastery, obs))


def test_hidden_state_not_in_step_observation_or_info():
    env = make_env()
    env.reset(seed=0)
    obs, reward, terminated, truncated, info = env.step(0)
    assert info == {}
    hidden = env.hidden_state
    assert hidden.student_profile_id not in str(obs)
    assert hidden.simulator_id not in str(obs)


def test_hidden_state_fields_disjoint_from_observable_mastery():
    """The observation must carry the *tracker-estimated* mastery (FR-34),
    never the ground-truth hidden mastery used by the simulator."""
    env = make_env()
    obs, _ = env.reset(seed=0)
    hidden = env.hidden_state
    tracker_estimate = env._bkt_tracker.estimate()
    # HiddenState.true_mastery (0.9) differs from the tracker's prior (L0=0.3)
    assert not np.allclose(hidden.true_mastery, tracker_estimate)
    block_b = obs[NUM_SKILLS : 2 * NUM_SKILLS]  # after the 6-dim per-skill pretest block
    assert np.allclose(block_b, tracker_estimate)
    assert not np.allclose(block_b, hidden.true_mastery)


def test_hidden_state_dataclass_fields_not_public_env_attributes():
    env = make_env()
    env.reset(seed=0)
    hidden_fields = {f.name for f in dataclasses.fields(HiddenState)}
    public_env_attrs = {name for name in vars(env) if not name.startswith("_")}
    assert hidden_fields.isdisjoint(public_env_attrs)


# -- Policy-side BKT tracker (FR-34) -------------------------------------

def test_bkt_tracker_updates_from_observed_answers_only():
    """The tracker must move on correct/incorrect answers alone - it never
    reads the simulator's hidden state, so it works identically for Simulator
    C (LLM), which has no internal P(L)."""
    env = make_env()
    env.reset(seed=0)
    before = env._bkt_tracker.estimate()[0]
    env.step(0)  # S1 easy_question, FakeStudentModel always answers correctly
    after = env._bkt_tracker.estimate()[0]
    assert after > before  # belief increases after an observed correct answer


# -- Domain masks (Karar Dokumani: Gozlem/Eylem/Odul) --------------------

def test_prerequisite_mask_blocks_dependent_skill_below_threshold():
    env = make_env()
    env.reset(seed=0)
    set_tracker_belief(env, 0, 0.4)  # S1 below 0.6 threshold
    mask = env.action_masks()
    # S2 (skill index 1) depends on S1 -> fully masked
    assert not mask[1 * 6 : 1 * 6 + 6].any()
    # S1 itself (no prerequisite) stays available
    assert mask[0 * 6 : 0 * 6 + 6].any()


def test_prerequisite_mask_opens_dependent_skill_once_threshold_met():
    env = make_env()
    env.reset(seed=0)
    set_tracker_belief(env, 0, 0.7)  # S1 above 0.6 threshold
    mask = env.action_masks()
    # S2 open except short_lecture (semester-1 closed) and misconception_feedback
    # (no outstanding wrong answer yet).
    assert mask[1 * 6 : 1 * 6 + 4].all()
    assert mask[1 * 6 + 4] == False
    assert mask[1 * 6 + 5] == False


def test_misconception_feedback_is_unconditionally_masked_in_semester_1():
    """Report counts misconception_feedback closed alongside short_lecture for
    semester 1 (fix, mirrors SHORT_LECTURE_ENABLED). Stays masked even with an
    outstanding wrong answer tied to a known misconception."""
    import src.core.fraction_tutor_env as env_module

    assert env_module.MISCONCEPTION_FEEDBACK_ENABLED is False
    env = FractionTutorEnv(student_model=FakeStudentModel(always_correct=False))
    env.reset(seed=0)
    set_tracker_belief(env, 0, 0.9)
    env.step(0)  # S1 easy_question -> wrong answer, misconception recorded
    mask = env.action_masks()
    misconception_feedback_action = 0 * 6 + 5
    assert mask[misconception_feedback_action] == False


def test_misconception_feedback_masked_without_outstanding_wrong_answer(monkeypatch):
    """Dormant semester-2 path: once MISCONCEPTION_FEEDBACK_ENABLED flips back
    to True, feedback is still gated on having an outstanding wrong answer."""
    import src.core.fraction_tutor_env as env_module

    monkeypatch.setattr(env_module, "MISCONCEPTION_FEEDBACK_ENABLED", True)
    env = make_env()
    env.reset(seed=0)
    set_tracker_belief(env, 0, 0.9)
    mask = env.action_masks()
    misconception_feedback_action = 0 * 6 + 5  # skill 0, misconception_feedback
    assert mask[misconception_feedback_action] == False


def test_misconception_feedback_opens_after_wrong_answer_once_reenabled(monkeypatch):
    """Same dormant path: once re-enabled, a tied wrong answer opens it."""
    import src.core.fraction_tutor_env as env_module

    monkeypatch.setattr(env_module, "MISCONCEPTION_FEEDBACK_ENABLED", True)
    env = FractionTutorEnv(student_model=FakeStudentModel(always_correct=False))
    env.reset(seed=0)
    set_tracker_belief(env, 0, 0.9)
    env.step(0)  # S1 easy_question -> wrong answer, misconception recorded
    mask = env.action_masks()
    misconception_feedback_action = 0 * 6 + 5
    assert mask[misconception_feedback_action] == True


# -- "Son eylem" must be in the observation, not just used for masking ---
# (gap found by Seray while checking against the approved TUBITAK text,
# Yontem 2.1: "genel duzeyde son eylem... kullanilacaktir").

# Offset of the 13-dim last-action block inside the 143-dim observation
# (Karar Dokumani block layout, 25 Kasim fix): 6 (pretest) + 6 (bkt) +
# 6 (correct) + 6 (incorrect) + 6 (streaks) + 18 (last-N-answers, per skill)
# + 24 (teaching-action counts) + 6 (steps-since-last-exercise, per skill)
# + 1 + 1 (step counters) + 24 (current misconceptions) = 104
LAST_ACTION_OFFSET = 104
LAST_ACTION_TYPE_DIM = len(ACTION_NAMES) + 1  # 7


def test_last_action_block_is_zero_before_any_action():
    env = make_env()
    obs, _ = env.reset(seed=0)
    block = obs[LAST_ACTION_OFFSET : LAST_ACTION_OFFSET + LAST_ACTION_TYPE_DIM + NUM_SKILLS]
    assert not block.any()


def test_last_action_block_reflects_last_educational_action():
    env = make_env()
    env.reset(seed=0)
    obs, *_ = env.step(0)  # S1 (skill 0), easy_question (index 0)
    block = obs[LAST_ACTION_OFFSET : LAST_ACTION_OFFSET + LAST_ACTION_TYPE_DIM + NUM_SKILLS]
    assert block[ACTION_NAMES.index("easy_question")] == 1.0
    assert block[LAST_ACTION_TYPE_DIM + 0] == 1.0  # skill 0
    assert block.sum() == 2.0  # exactly one action-type bit + one skill bit


def test_last_action_block_reflects_finish():
    env = make_env()
    env.reset(seed=0)
    for _ in range(MIN_STEPS_BEFORE_FINISH):
        env.step(0)
    obs, *_ = env.step(FINISH_ACTION)
    block = obs[LAST_ACTION_OFFSET : LAST_ACTION_OFFSET + LAST_ACTION_TYPE_DIM + NUM_SKILLS]
    assert block[LAST_ACTION_TYPE_DIM - 1] == 1.0  # "finish" slot
    assert block[LAST_ACTION_TYPE_DIM:].sum() == 0.0  # no skill bit for finish


def test_short_lecture_is_unconditionally_masked_in_semester_1():
    """Report says short_lecture is closed in semester 1 (no lecture content
    yet, WBS 5.2); fix 23 Aralik. Tutors are already robust to this (Seray,
    PR #18 seray/tutor-uyum) - this test is about the env's own mask."""
    import src.core.fraction_tutor_env as env_module

    assert env_module.SHORT_LECTURE_ENABLED is False
    env = make_env()
    env.reset(seed=0)
    set_tracker_belief(env, 0, 0.9)
    mask = env.action_masks()
    for skill in range(NUM_SKILLS):
        assert mask[skill * 6 + 4] == False, f"short_lecture should be masked for skill {skill}"


def test_short_lecture_repeat_rule_still_works_once_reenabled(monkeypatch):
    """Dormant code path for semester 2, once SHORT_LECTURE_ENABLED flips back
    to True: short_lecture still can't repeat back-to-back on the same skill."""
    import src.core.fraction_tutor_env as env_module

    monkeypatch.setattr(env_module, "SHORT_LECTURE_ENABLED", True)
    env = make_env()
    env.reset(seed=0)
    set_tracker_belief(env, 0, 0.9)
    short_lecture_action = 0 * 6 + 4  # skill 0, short_lecture
    env.step(short_lecture_action)
    mask = env.action_masks()
    assert mask[short_lecture_action] == False
    # a different action on the same skill is still fine
    assert mask[0 * 6 + 0] == True


# -- Block layout must follow Karar Dokumani (per-skill, not global) -----
# (25 Kasim fix: pre-test, last-N-answers, teaching-action counts and
# steps-since-last-exercise were wrongly collapsed to global scalars.)


def test_pretest_scores_are_reported_per_skill():
    pretest = np.array([0.1, 0.2, 0.3, 0.4, 0.5, 0.6], dtype=np.float32)
    env = FractionTutorEnv(student_model=FakeStudentModel(), pretest_scores=pretest)
    obs, _ = env.reset(seed=0)
    assert np.allclose(obs[:NUM_SKILLS], pretest)


def test_last_n_answers_is_per_skill_scalar_not_global_list():
    env = make_env()
    env.reset(seed=0)
    offset = 5 * NUM_SKILLS  # after pretest(6)+bkt(6)+correct(6)+incorrect(6)+streaks(6)
    last_n = env.last_n_answers
    env.step(0)  # S1 (skill 0) easy_question, FakeStudentModel always correct
    obs, *_ = env.step(6)  # S2 (skill 1) easy_question
    block = obs[offset : offset + NUM_SKILLS * last_n]
    skill0_slots = block[0 * last_n : 0 * last_n + last_n]
    skill1_slots = block[1 * last_n : 1 * last_n + last_n]
    skill2_slots = block[2 * last_n : 2 * last_n + last_n]
    assert skill0_slots[0] == 1.0  # S1's one attempt, correct
    assert skill1_slots[0] == 1.0  # S2's one attempt, correct
    assert np.all(skill2_slots == 0.5)  # S3 never attempted -> "cevap yok"


def test_teaching_action_counts_exclude_questions():
    env = make_env()
    env.reset(seed=0)
    offset = 5 * NUM_SKILLS + NUM_SKILLS * env.last_n_answers  # pretest..streaks (5*6) + last-N
    env.step(0)  # S1 easy_question - must NOT bump the teaching-action block
    obs, *_ = env.step(2)  # S1 hint - must bump it
    block = obs[offset : offset + NUM_SKILLS * 4]
    skill0_counts = block[0:4]  # order: hint, worked_example, short_lecture, misconception_feedback
    assert skill0_counts[0] > 0  # hint was used
    assert skill0_counts.sum() == pytest.approx(skill0_counts[0])  # only hint, nothing else


def test_steps_since_last_exercise_is_per_skill():
    env = make_env()
    env.reset(seed=0)
    pretest_bkt_counts_streaks_lastn = 5 * NUM_SKILLS + NUM_SKILLS * env.last_n_answers
    teaching_block = NUM_SKILLS * 4
    offset = pretest_bkt_counts_streaks_lastn + teaching_block
    env.step(0)  # S1 (skill 0) easy_question -> resets skill 0's counter to 0
    obs, *_ = env.step(8)  # S2 (skill 1) hint -> skill 1 not exercised, both counters age by 1 more step
    block = obs[offset : offset + NUM_SKILLS]
    assert block[0] == pytest.approx(1 / env.max_steps)  # one step since S1 was exercised
    assert block[1] == pytest.approx(2 / env.max_steps)  # S2 never exercised, aged 2 steps


# -- Reward must reflect a real gain, and teaching actions must teach ----
# (bug found by Seray, 24 Kasim: post-test was never computed so gain was
# always ~0, and hint/worked_example/short_lecture never reached the student
# model so they taught nothing.)


def test_teaching_actions_reach_the_student_model():
    model = FakeStudentModel()
    env = FractionTutorEnv(student_model=model)
    env.reset(seed=0)
    env.step(2)  # S1 (skill 0), hint
    assert (0, "hint") in model.taught


def test_exercise_actions_do_not_call_teach():
    model = FakeStudentModel()
    env = FractionTutorEnv(student_model=model)
    env.reset(seed=0)
    env.step(0)  # S1 easy_question
    assert model.taught == []


def test_pretest_is_computed_from_simulator_when_not_overridden():
    model = FakeStudentModel(test_score=0.42)
    env = FractionTutorEnv(student_model=model)
    env.reset(seed=0)
    assert np.allclose(env.pretest_scores, 0.42)


def test_test_score_functions_called_at_reset_and_at_termination():
    """Observation (sampled_test_score, 6x at reset, per skill) and reward
    (expected_test_score by default, once at reset + once at termination) are
    separate calls - see test_pretest_scores_block_never_uses_expected_test_score
    for why they must never be the same value (Seray's finding, 23 Aralik)."""
    model = FakeStudentModel(test_score=0.3)
    model.expected_calls = 0
    model.sampled_calls = 0
    original_expected = model.expected_test_score
    original_sampled = model.sampled_test_score
    model.expected_test_score = lambda skills=None: (
        setattr(model, "expected_calls", model.expected_calls + 1) or original_expected(skills)
    )
    model.sampled_test_score = lambda items_per_skill=2, skills=None: (
        setattr(model, "sampled_calls", model.sampled_calls + 1) or original_sampled(items_per_skill, skills)
    )
    env = FractionTutorEnv(student_model=model)
    env.reset(seed=0)
    assert model.sampled_calls == NUM_SKILLS  # observation: once per skill
    assert model.expected_calls == 1  # reward's pre-test: once, overall
    for _ in range(MIN_STEPS_BEFORE_FINISH):
        env.step(0)
    env.step(FINISH_ACTION)
    assert model.expected_calls == 2  # +1 at termination, for the post-test
    assert env._post_test_score is not None


def test_gain_is_nonzero_when_post_test_differs_from_pretest():
    model = FakeStudentModel(test_score=0.2)
    env = FractionTutorEnv(student_model=model)
    env.reset(seed=0)
    model.test_score = 0.8  # simulate learning: post-test will score higher
    for _ in range(MIN_STEPS_BEFORE_FINISH):
        env.step(0)
    obs, reward, terminated, truncated, info = env.step(FINISH_ACTION)
    assert terminated is True
    # g_norm = (0.8 - 0.2) / (1 - 0.2) = 0.75, minus a small cost penalty
    assert reward == pytest.approx(0.75, abs=0.01)


# -- Reward mode (WBS 8.4 noisy-vs-expected ablation) ---------------------


def test_reward_mode_defaults_to_expected():
    env = make_env()
    assert env.reward_mode == "expected"


def test_invalid_reward_mode_rejected():
    with pytest.raises(ValueError):
        FractionTutorEnv(student_model=FakeStudentModel(), reward_mode="nope")


def test_pretest_scores_block_never_uses_expected_test_score():
    """Seray's finding (23 Aralik, NFR-02): the observation's pre-test block
    must always be the real, sampled test - never expected_test_score(),
    which is a function of the hidden state and therefore privileged. This
    must hold regardless of reward_mode."""
    model = FakeStudentModel(test_score=0.3, sampled_test_score=0.9)
    for mode in ("expected", "sampled"):
        env = FractionTutorEnv(student_model=model, reward_mode=mode)
        env.reset(seed=0)
        assert np.allclose(env.pretest_scores, 0.9), f"leaked in reward_mode={mode!r}"
        assert not np.allclose(env.pretest_scores, 0.3)


def test_expected_mode_uses_expected_test_score_for_reward_only():
    model = FakeStudentModel(test_score=0.3, sampled_test_score=0.9)
    env = FractionTutorEnv(student_model=model, reward_mode="expected")
    env.reset(seed=0)
    assert env._pretest_score_for_reward == pytest.approx(0.3)
    assert np.allclose(env.pretest_scores, 0.9)  # observation: unaffected, still sampled


def test_sampled_mode_uses_sampled_test_score_for_reward_too():
    model = FakeStudentModel(test_score=0.3, sampled_test_score=0.9)
    env = FractionTutorEnv(student_model=model, reward_mode="sampled")
    env.reset(seed=0)
    assert env._pretest_score_for_reward == pytest.approx(0.9)
    assert np.allclose(env.pretest_scores, 0.9)  # observation: same source, same value here


def test_sampled_mode_reuses_the_observations_pretest_draw_not_a_fresh_one():
    """Seray's finding (23 Aralik): with reward_mode="sampled", the reward's
    pre-test must be THE SAME draw already shown in the observation, not an
    independent second sample - a real student only sits one pre-test, they
    don't get two different scores for it."""

    class VaryingSampledModel(FakeStudentModel):
        def __init__(self):
            super().__init__()
            self.sampled_calls = 0

        def sampled_test_score(self, items_per_skill=2, skills=None):
            self.sampled_calls += 1
            return 0.1 * self.sampled_calls  # a different value every call

    model = VaryingSampledModel()
    env = FractionTutorEnv(student_model=model, reward_mode="sampled")
    env.reset(seed=0)
    assert model.sampled_calls == NUM_SKILLS  # only the 6 per-skill observation calls
    assert env._pretest_score_for_reward == pytest.approx(env.pretest_scores.mean())

