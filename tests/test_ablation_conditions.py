import numpy as np
import pytest
from sb3_contrib import MaskablePPO
from sb3_contrib.common.wrappers import ActionMasker

from src.core.ablation_conditions import CONDITIONS, condition_effects, make_condition_env
from src.core.baseline_tutors import FixedCurriculumTutor, RandomTutor, action_id, all_baselines
from src.core.fraction_tutor_env import LAMBDA_COST
from src.core.run_ablations import run_condition
from src.core.run_baselines import run_session
from src.core.simulator_a_bkt import make_env

ALL = sorted(CONDITIONS)


@pytest.mark.parametrize(
    "name, hint, example", [("K0", 0, 0), ("K1", 1, 0), ("K2", 0, 1), ("K3", 1, 1)]
)
@pytest.mark.parametrize("m", [0.5, 1.0, 2.0])
def test_two_by_two_table(name, hint, example, m):
    assert condition_effects(name, m) == {
        "hint": hint * m,
        "worked_example": example * m,
        "short_lecture": m,
    }


def test_unknown_condition_and_bad_multiplier_are_rejected():
    with pytest.raises(ValueError):
        condition_effects("K4")
    with pytest.raises(ValueError):
        condition_effects("K3", 0.0)


@pytest.mark.parametrize("name", ALL)
@pytest.mark.parametrize("action", ["hint", "worked_example"])
def test_action_teaches_only_when_it_is_on(name, action):
    """Through env.step(), as a tutor would do it: 50 times on an unlearned S1."""
    env = make_condition_env(name, profile="base")
    learned = 0
    for seed in range(20):
        env.reset(seed=seed)
        env.student_model._learned[:] = 0.0
        for _ in range(50):
            env.step(action_id(0, action))
        learned += env.hidden_state.true_mastery[0]
    if getattr(CONDITIONS[name], action):
        assert learned > 0
    else:
        assert learned == 0


def test_switched_off_action_stays_allowed_and_costs_the_same():
    env = make_condition_env("K0")
    env.reset(seed=0)
    for action, cost in (("hint", 1.0), ("worked_example", 1.5)):
        assert env.action_masks()[action_id(0, action)]
        _, reward, *_ = env.step(action_id(0, action))
        assert reward == pytest.approx(-cost * LAMBDA_COST)


def test_k3_is_the_default_environment():
    for tutor in all_baselines():
        for seed in range(20):
            assert run_session(make_condition_env("K3"), tutor, seed) == run_session(make_env(), tutor, seed)


def test_first_observation_and_mask_do_not_reveal_the_condition():
    seen = []
    for name in ALL:
        env = make_condition_env(name)
        obs, info = env.reset(seed=5)
        assert info == {}
        seen.append((obs, env.action_masks()))
    for obs, mask in seen[1:]:
        assert np.array_equal(obs, seen[0][0])
        assert np.array_equal(mask, seen[0][1])


@pytest.mark.parametrize("tutor", all_baselines(), ids=lambda t: t.name)
@pytest.mark.parametrize("name", ALL)
def test_every_baseline_runs_and_repeats(name, tutor):
    assert run_condition(name, tutor, sessions=20) == run_condition(name, tutor, sessions=20)


def test_more_help_gives_more_gain_for_a_fixed_plan():
    gain = {k: np.mean([r.gain for r in run_condition(k, FixedCurriculumTutor(), 500)]) for k in ALL}
    assert gain["K0"] < gain["K1"] < gain["K3"]
    assert gain["K0"] < gain["K2"] < gain["K3"]


def test_env_kwargs_are_passed_on():
    env = make_condition_env("K1", max_steps=8)
    assert run_session(env, RandomTutor(), seed=0).steps <= 8


@pytest.mark.parametrize("name", ALL)
def test_maskable_ppo_trains_under_every_condition(name):
    env = ActionMasker(make_condition_env(name), lambda e: e.action_masks())
    model = MaskablePPO("MlpPolicy", env, n_steps=64, batch_size=32, seed=0)
    model.learn(total_timesteps=64)
    assert model.num_timesteps == 64
