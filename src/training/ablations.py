"""WBS 8.4: ablation conditions for MaskablePPO on Simulator A.

Onayli metin / Karar Dokumani:
  (i)   2x2 hint x worked_example (K0-K3)
  (ii)  one-at-a-time removal of short_lecture and misconception_feedback
  (iii) wrong-assumption test for H5 (train at 1x, test at 0.5x/2x) - the
        action_effects override below is the same knob; H5 itself is an
        eval-time comparison (train K3, evaluate at 0.5x/2x), not a separate
        training condition, so it is not listed here.
  (iv)  noisy (sampled) vs expected reward - FractionTutorEnv.reward_mode

Each entry is just an (action_effects override, env kwargs) pair launched
through train_ppo.train() - no duplicated training logic. "On BKT with
MaskablePPO" (Karar Dokumani), i.e. always Simulator A for now.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass, field

from ..core.simulator_a_bkt import DEFAULT_ACTION_EFFECTS
from .train_ppo import train

# -- (i) 2x2 hint x worked_example ------------------------------------------
# K3 (both on) uses DEFAULT_ACTION_EFFECTS as-is - it is the "everything on"
# condition everything else in this project trains with by default.
K0_BOTH_OFF = {"hint": 0.0, "worked_example": 0.0}
K1_HINT_ONLY = {"hint": DEFAULT_ACTION_EFFECTS["hint"], "worked_example": 0.0}
K2_WORKED_EXAMPLE_ONLY = {"hint": 0.0, "worked_example": DEFAULT_ACTION_EFFECTS["worked_example"]}
K3_BOTH_ON = {
    "hint": DEFAULT_ACTION_EFFECTS["hint"],
    "worked_example": DEFAULT_ACTION_EFFECTS["worked_example"],
}

HINT_WORKED_EXAMPLE_CONDITIONS: dict[str, dict[str, float]] = {
    "K0_both_off": K0_BOTH_OFF,
    "K1_hint_only": K1_HINT_ONLY,
    "K2_worked_example_only": K2_WORKED_EXAMPLE_ONLY,
    "K3_both_on": K3_BOTH_ON,
}

# -- (ii) One-at-a-time removal ---------------------------------------------
# Each removes exactly one teaching action from the K3 (full) condition.
ONE_AT_A_TIME_CONDITIONS: dict[str, dict[str, float]] = {
    "no_short_lecture": {**K3_BOTH_ON, "short_lecture": 0.0},
    "no_misconception_feedback": {**K3_BOTH_ON, "misconception_feedback": 0.0},
}

# -- (iv) Noisy vs expected reward -------------------------------------------
REWARD_MODE_CONDITIONS: dict[str, str] = {
    "expected_reward": "expected",
    "sampled_reward": "sampled",
}


@dataclass(frozen=True)
class AblationCondition:
    name: str
    action_effects: dict[str, float] = field(default_factory=lambda: dict(K3_BOTH_ON))
    reward_mode: str = "expected"


def all_conditions() -> list[AblationCondition]:
    """Every condition in (i), (ii) and (iv), each varied independently
    against the K3/expected-reward baseline (Karar Dokumani: each ablation
    isolates one factor, it is not a full factorial across all of them)."""
    conditions = [
        AblationCondition(name, action_effects=effects)
        for name, effects in HINT_WORKED_EXAMPLE_CONDITIONS.items()
    ]
    conditions += [
        AblationCondition(name, action_effects=effects)
        for name, effects in ONE_AT_A_TIME_CONDITIONS.items()
    ]
    conditions += [
        AblationCondition(name, action_effects=dict(K3_BOTH_ON), reward_mode=mode)
        for name, mode in REWARD_MODE_CONDITIONS.items()
        if mode != "expected"  # expected == K3_both_on, already listed above
    ]
    return conditions


def run_condition(
    condition: AblationCondition,
    total_timesteps: int,
    seed: int = 0,
    out_dir: str | None = None,
    **train_kwargs,
):
    out_path = f"{out_dir}/{condition.name}_seed{seed}.zip" if out_dir else None
    return train(
        total_timesteps=total_timesteps,
        seed=seed,
        action_effects=condition.action_effects,
        reward_mode=condition.reward_mode,
        out_path=out_path,
        **train_kwargs,
    )


def _by_name(name: str) -> AblationCondition:
    for condition in all_conditions():
        if condition.name == name:
            return condition
    valid = ", ".join(c.name for c in all_conditions())
    raise ValueError(f"unknown condition {name!r}; choose one of: {valid}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--condition", required=True, help="e.g. K0_both_off, no_short_lecture, sampled_reward")
    parser.add_argument("--timesteps", type=int, default=20_000)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--out-dir", type=str, default=None, help="Directory to save the trained model (.zip) in")
    args = parser.parse_args()
    run_condition(_by_name(args.condition), total_timesteps=args.timesteps, seed=args.seed, out_dir=args.out_dir)


if __name__ == "__main__":
    main()
