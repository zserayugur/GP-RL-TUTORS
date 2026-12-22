"""WBS 8.2 smoke test: MaskablePPO must actually learn against our masked
env without crashing. Not a convergence test (too slow for CI) - just that
the full stack (ActionMasker, Monitor, MaskablePPO) wires together."""
import pytest

from src.training.train_ppo import build_env, train


def test_build_env_exposes_action_masks_through_the_wrapper():
    env = build_env()
    obs, _ = env.reset(seed=0)
    assert obs.shape == (143,)
    mask = env.unwrapped.action_masks()
    assert mask.shape == (37,)


def test_maskable_ppo_trains_for_a_few_steps_without_crashing():
    model = train(total_timesteps=128, seed=0, n_steps=64, batch_size=32)
    assert model.num_timesteps >= 128


def test_gamma_defaults_to_0_999():
    """Fix, 23 Aralik (Seray): reward is terminal-only (FR-22, H=60), so the
    SB3 default of 0.99 discounts the first action's credit to ~0.55 by the
    time any reward arrives; 0.999 keeps it at ~0.94."""
    model = train(total_timesteps=64, seed=0, n_steps=64, batch_size=32)
    assert model.gamma == pytest.approx(0.999)


def test_gamma_is_configurable():
    model = train(total_timesteps=64, seed=0, n_steps=64, batch_size=32, gamma=0.95)
    assert model.gamma == pytest.approx(0.95)
