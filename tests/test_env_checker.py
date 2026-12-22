"""WBS 7.3: environment checker + full-pipeline reproducibility (NFR-01).

Onayli metin, Yontem 2.1 / Amac-Hedef 5: "ortami birim testleri, environment
checker ve sabit tohumlarla dogrulamak". gymnasium.utils.env_checker.check_env
is the standard tool for this, but it samples actions with
`env.action_space.sample()`, which ignores our action mask - a routinely
invalid action for a MaskablePPO-style env, not a bug. We patch sampling to
respect the mask (exactly what a real random baseline must also do; see the
note in FractionTutorEnv.action_masks) and run the checker through that.
"""
import numpy as np
from gymnasium.utils.env_checker import check_env

from src.core.fraction_tutor_env import FINISH_ACTION
from src.core.simulator_a_bkt import make_env


def _mask_aware_sample(env, rng: np.random.Generator):
    valid = np.flatnonzero(env.action_masks())
    non_finish = valid[valid != FINISH_ACTION]
    return int(rng.choice(non_finish)) if len(non_finish) else int(valid[0])


def test_gymnasium_check_env_passes_with_mask_aware_sampling():
    env = make_env()
    rng = np.random.default_rng(0)
    env.action_space.sample = lambda mask=None: _mask_aware_sample(env, rng)
    check_env(env, skip_render_check=True)  # raises on any API non-conformance


def _run_episode(seed: int) -> tuple[list[int], list[float], np.ndarray]:
    env = make_env(profile="fast_learner")
    obs, _ = env.reset(seed=seed)
    rng = np.random.default_rng(seed)
    actions: list[int] = []
    rewards: list[float] = []
    done = False
    while not done:
        action = _mask_aware_sample(env, rng)
        actions.append(action)
        obs, reward, terminated, truncated, _ = env.step(action)
        rewards.append(reward)
        done = terminated or truncated
    return actions, rewards, obs


def test_same_seed_reproduces_the_full_episode():
    """NFR-01 / approved text IP3: 'sabit tohumda ayni oturumun yeniden
    uretilebilmesi'. Covers the env, Simulator A (profiles, BKT transitions,
    guess/slip sampling) and the policy-side BKT tracker together - not just
    env.reset()."""
    actions_a, rewards_a, obs_a = _run_episode(seed=42)
    actions_b, rewards_b, obs_b = _run_episode(seed=42)
    assert actions_a == actions_b
    assert rewards_a == rewards_b
    assert np.array_equal(obs_a, obs_b)


def test_different_seeds_can_diverge():
    """Sanity check for the reproducibility test above: if everything matched
    regardless of seed, test_same_seed_reproduces_the_full_episode would be
    vacuous (e.g. a forgotten RNG seeding somewhere)."""
    actions_a, rewards_a, _ = _run_episode(seed=1)
    actions_b, rewards_b, _ = _run_episode(seed=2)
    assert actions_a != actions_b or rewards_a != rewards_b
