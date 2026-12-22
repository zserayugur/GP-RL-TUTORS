"""WBS 8.2: first MaskablePPO training pass against Simulator A.

Wires FractionTutorEnv (via simulator_a_bkt.make_env) into sb3-contrib's
MaskablePPO using the standard ActionMasker wrapper, so invalid actions
(prerequisite not met, no outstanding wrong answer, repeated lecture) are
masked out during both rollout collection and action selection - the env
itself still raises if a masked action is ever passed to step() directly
(see fraction_tutor_env.action_masks docstring), which is why every action
here goes through the mask-aware policy, never env.action_space.sample().

This is a first pass, not the full RQ1 experiment harness (FR-25: single
command + config + seed sweep is WBS 7.3/8.3, broader team scope).

gamma=0.999 (not SB3's 0.99 default, fix 23 Aralik per Seray): reward only
arrives at the terminal step (FR-22), so with H=60 steps 0.99**60 ~ 0.55
already discounts the first action's credit to about half by the time it
sees any reward; 0.999**60 ~ 0.94 keeps credit assignment intact across the
whole episode.

Usage:

    python -m src.training.train_ppo --timesteps 20000 --seed 0 --out models/checkpoints/ppo_sim_a.zip

    python -m src.training.train_ppo --timesteps 20000 --seed 0 --out models/checkpoints/ppo_sim_a.zip
"""
from __future__ import annotations

import argparse

from sb3_contrib import MaskablePPO
from sb3_contrib.common.wrappers import ActionMasker
from stable_baselines3.common.monitor import Monitor

from ..core.simulator_a_bkt import make_env


def _mask_fn(env):
    return env.action_masks()


def build_env(
    profile: str | None = None,
    action_effects: dict[str, float] | None = None,
    **env_kwargs,
):
    """Simulator A, action-masked and wrapped for episode-stat logging (Monitor).

    `action_effects` and `**env_kwargs` (e.g. reward_mode="sampled") pass
    straight through to simulator_a_bkt.make_env - this is the hook WBS 8.4's
    ablations (src/training/ablations.py) use to change what the tutor is
    trained against without touching the training loop itself."""
    env = make_env(profile=profile, action_effects=action_effects, **env_kwargs)
    env = ActionMasker(env, _mask_fn)
    return Monitor(env)


def train(
    total_timesteps: int,
    seed: int = 0,
    n_steps: int = 2048,
    batch_size: int = 64,
    gamma: float = 0.999,
    out_path: str | None = None,
    action_effects: dict[str, float] | None = None,
    **env_kwargs,
) -> MaskablePPO:
    env = build_env(action_effects=action_effects, **env_kwargs)
    model = MaskablePPO(
        "MlpPolicy",
        env,
        n_steps=n_steps,
        batch_size=batch_size,
        gamma=gamma,
        seed=seed,
        verbose=1,
    )
    model.learn(total_timesteps=total_timesteps)
    if out_path:
        model.save(out_path)
    return model


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--timesteps", type=int, default=20_000)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--n-steps", type=int, default=2048)
    parser.add_argument("--batch-size", type=int, default=64)
    parser.add_argument("--gamma", type=float, default=0.999)
    parser.add_argument("--out", type=str, default=None, help="Path to save the trained model (.zip)")
    args = parser.parse_args()
    train(
        total_timesteps=args.timesteps,
        seed=args.seed,
        n_steps=args.n_steps,
        batch_size=args.batch_size,
        gamma=args.gamma,
        out_path=args.out,
    )


if __name__ == "__main__":
    main()
