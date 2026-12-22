import inspect

import numpy as np
import pytest

from src.core.fraction_tutor_env import FINISH_ACTION, MAX_STEPS_H, NUM_ACTIONS, NUM_SKILLS, OBS_DIM
from src.core.linucb_tutor import LinUCBTutor
from src.core.run_baselines import run_session
from src.core.run_linucb import (
    OBS_PRETEST,
    SampledPretest,
    evaluate,
    make_training_env,
    train,
)
from src.core.simulator_a_bkt import PROFILES, make_env

ALL_ALLOWED = np.ones(NUM_ACTIONS, dtype=bool)


def trained(sessions=20, **kwargs):
    return train(LinUCBTutor(alpha=0.1), make_training_env(), sessions, first_student=1_000_000, **kwargs)


# -- The algorithm ---------------------------------------------------------------

def test_matches_ridge_regression_solved_directly():
    rng = np.random.default_rng(0)
    tutor = LinUCBTutor(alpha=0.5, ridge=2.0)
    xs, ys = rng.random((200, OBS_DIM)), rng.normal(size=200)
    for x, y in zip(xs, ys):
        tutor.learn(x, 4, y)
    a = 2.0 * np.eye(OBS_DIM) + xs.T @ xs
    x = rng.random(OBS_DIM)
    expected = x @ np.linalg.solve(a, xs.T @ ys) + 0.5 * np.sqrt(x @ np.linalg.solve(a, x))
    assert tutor.scores(x)[4] == pytest.approx(expected)


def test_learning_changes_only_the_chosen_action():
    tutor = LinUCBTutor(alpha=0.1)
    x = np.ones(OBS_DIM)
    before = tutor.scores(x)
    tutor.learn(x, 7, 1.0)
    assert np.flatnonzero(~np.isclose(tutor.scores(x), before)).tolist() == [7]


def test_picks_the_better_action_for_each_context():
    tutor = LinUCBTutor()
    first, second = np.eye(OBS_DIM)[0], np.eye(OBS_DIM)[1]
    for _ in range(20):
        for x, good, bad in ((first, 3, 8), (second, 8, 3)):
            tutor.learn(x, good, 1.0)
            tutor.learn(x, bad, -1.0)
    assert (tutor.act(first, ALL_ALLOWED), tutor.act(second, ALL_ALLOWED)) == (3, 8)


def test_exploration_bonus_prefers_the_untried_action():
    x = np.ones(OBS_DIM)
    mask = np.zeros(NUM_ACTIONS, dtype=bool)
    mask[[0, 1]] = True
    tutor = LinUCBTutor(alpha=1.0)
    tutor.learn(x, 0, 0.01)  # tried, slightly good
    assert tutor.act(x, mask) == 1
    assert tutor.frozen().act(x, mask) == 0


def test_never_picks_a_masked_action():
    tutor = LinUCBTutor()
    x = np.ones(OBS_DIM)
    tutor.learn(x, 5, 10.0)
    mask = ALL_ALLOWED.copy()
    mask[5] = False
    assert tutor.act(x, mask) != 5


# -- Sessions ----------------------------------------------------------------------

@pytest.mark.parametrize("profile", sorted(PROFILES))
def test_sessions_run_without_errors(profile):
    tutor, env = trained(), make_env(profile=profile)
    for seed in range(50):  # env.step raises if a masked action is chosen
        assert 1 <= run_session(env, tutor, seed).steps <= MAX_STEPS_H


def test_same_training_seed_gives_same_tutor():
    env = make_env()
    assert evaluate(trained(), env, 20, 0) == evaluate(trained(), env, 20, 0)


def test_evaluation_does_not_change_the_tutor():
    tutor, env = trained(), make_env()
    x = np.ones(OBS_DIM)
    before = tutor.scores(x)
    evaluate(tutor, env, 10, 0)
    assert np.array_equal(tutor.scores(x), before) and tutor.alpha == 0.1


def test_save_and_load(tmp_path):
    tutor = trained()
    tutor.save(tmp_path / "t.npz")
    loaded = LinUCBTutor.load(tmp_path / "t.npz")
    x = np.random.default_rng(1).random(OBS_DIM)
    assert np.allclose(loaded.scores(x), tutor.scores(x))
    loaded.learn(x, 2, 1.0)
    tutor.learn(x, 2, 1.0)
    assert np.allclose(loaded.scores(x), tutor.scores(x))


# -- Learning signal ----------------------------------------------------------------

class Recorder(LinUCBTutor):
    def __init__(self):
        super().__init__(alpha=0.1)
        self.signals, self.seen = [], []

    def learn(self, obs, action, signal):
        self.signals.append(signal)
        self.seen.append(obs.copy())
        super().learn(obs, action, signal)


@pytest.mark.parametrize("student", range(1_000_000, 1_000_010))
def test_gain_signal_adds_up_to_the_env_reward(student):
    env = make_training_env()
    rewards = []
    step = env.step

    def recording_step(action):
        out = step(action)
        rewards.append(out[1])
        return out

    env.step = recording_step
    tutor = Recorder()
    train(tutor, env, 1, student, signal="gain")
    assert sum(tutor.signals) == pytest.approx(sum(rewards), abs=1e-6)


def test_tracker_signal_does_not_read_the_hidden_state():
    env = make_training_env()
    real, calls = env.student_model.expected_test_score, []
    env.student_model.expected_test_score = lambda skills=None: calls.append(skills) or real(skills)
    tutor = Recorder()
    train(tutor, env, 1, 1_000_000, signal="tracker")
    # Only the env's own reward-side calls: the observation's pre-test block
    # now uses sampled_test_score() (23 Aralik fix, NFR-02), not
    # expected_test_score(), so these two are purely the privileged
    # reward's pre-test (reset) and post-test (termination) - never read for
    # "tracker" scoring itself.
    assert calls == [None, None]


# -- No access to the hidden state ---------------------------------------------------

def test_act_gets_only_observation_and_mask():
    assert list(inspect.signature(LinUCBTutor.act).parameters) == ["self", "obs", "action_mask"]


def test_tutor_sees_a_sampled_pretest_that_is_fixed_in_the_session():
    tutor = Recorder()
    train(tutor, make_training_env(), 1, 1_000_000)
    pretests = np.array(tutor.seen)[:, OBS_PRETEST]
    assert set(pretests.flatten()) <= {0.0, 0.5, 1.0}  # 2 questions per skill
    assert (pretests == pretests[0]).all()


def test_sampled_pretest_changes_only_the_pretest_block():
    env = make_env()
    obs, _ = env.reset(seed=3)
    wrapper = SampledPretest(LinUCBTutor())
    wrapper.reset(3)
    seen = wrapper.view(obs)
    assert np.array_equal(seen[OBS_PRETEST.stop :], obs[OBS_PRETEST.stop :])
    assert np.array_equal(obs[OBS_PRETEST], env.pretest_scores)  # original untouched


def test_untrained_finish_is_allowed_only_after_the_minimum_steps():
    tutor = LinUCBTutor()
    tutor.learn(np.ones(OBS_DIM), FINISH_ACTION, 100.0)
    assert run_session(make_env(), tutor, 0).steps == 7  # finish is masked for 6 steps
