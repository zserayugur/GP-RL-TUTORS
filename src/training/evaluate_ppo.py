"""WBS 8.2: evaluate a trained MaskablePPO checkpoint the same way the
baseline/LinUCB tutors are evaluated (src/core/run_baselines.py,
run_linucb.py): same env, same Tutor protocol (`reset`/`act`), same held-out
test-student seeds (0..sessions-1) - so gain/cost/reward are directly
comparable across tutors/policies, not just an SB3 training-rollout mean.

A training-time ep_rew_mean only reflects the *exploring* policy on students
seen during training; this is the deterministic, held-out-student number that
actually belongs in the report (onayli metin: "Degerlendirmede ise gercek,
orneklemeli... test kullanilir" - action_masks()/StudentModel already handle
that on the env side, this module just plugs a trained policy into the same
harness the baselines use).

Usage:

    python -m src.training.evaluate_ppo --model models/checkpoints/ppo_trial_1M_seed0.zip --sessions 1000
"""
from __future__ import annotations

import argparse

import numpy as np
from sb3_contrib import MaskablePPO

from ..core.run_baselines import SessionResult, action_shares, run_session
from ..core.simulator_a_bkt import PROFILES, make_env


class PPOTutor:
    """Adapts a trained MaskablePPO model to the Tutor protocol. Deterministic
    greedy policy at eval time - no further exploration/learning, matching how
    LinUCB is frozen for its own evaluate() (src/core/run_linucb.py)."""

    name = "ppo"

    def __init__(self, model: MaskablePPO) -> None:
        self._model = model

    def reset(self, seed: int | None = None) -> None:
        pass  # the trained policy itself is stateless across episodes

    def act(self, obs: np.ndarray, action_mask: np.ndarray) -> int:
        action, _ = self._model.predict(obs, action_masks=action_mask, deterministic=True)
        return int(action)


def evaluate_checkpoint(
    model_path: str,
    sessions: int,
    seed: int,
    profile: str | None = None,
) -> list[SessionResult]:
    model = MaskablePPO.load(model_path)
    tutor = PPOTutor(model)
    # make_env(), not a bare FractionTutorEnv(student_model=SimulatorA(...)) -
    # the latter leaves bkt_params unset, so the policy-side BKT tracker (FR-34)
    # falls back to bkt_tracker's generic uniform placeholder instead of the
    # fitted L0/T + multiple-choice G/S that training actually saw (bug found
    # by Seray, 23 Aralik: eval-time mastery estimate, and therefore the
    # prerequisite mask, didn't match what the policy was trained against).
    env = make_env(profile=profile)
    return [run_session(env, tutor, seed + i) for i in range(sessions)]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--model", required=True, help="path to a saved MaskablePPO .zip")
    parser.add_argument("--sessions", type=int, default=1000, help="held-out test students")
    parser.add_argument("--seed", type=int, default=0, help="seed of the first test student")
    parser.add_argument("--profile", choices=sorted(PROFILES), default=None, help="default: mix of all")
    args = parser.parse_args()
    if args.sessions < 1:
        parser.error("--sessions must be at least 1")

    results = evaluate_checkpoint(args.model, args.sessions, args.seed, args.profile)
    gains = [r.gain for r in results]
    print(f"{'tutor':<18}{'gain':>8}{'std':>8}{'cost':>8}{'reward':>8}{'steps':>8}")
    print(
        f"{'ppo':<18}{np.mean(gains):>8.3f}{np.std(gains):>8.3f}"
        f"{np.mean([r.cost for r in results]):>8.1f}{np.mean([r.reward for r in results]):>8.3f}"
        f"{np.mean([r.steps for r in results]):>8.1f}"
    )
    print("\nAction shares (%)")
    shares = action_shares(results)
    print("  ".join(f"{a}={100 * v:.0f}" for a, v in shares.items()))


if __name__ == "__main__":
    main()
