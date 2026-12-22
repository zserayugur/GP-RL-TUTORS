"""Run the baseline tutors under conditions K0-K3 on Simulator A (WBS 6.4 / 8.4).

    python -m src.core.run_ablations --sessions 1000
    python -m src.core.run_ablations --conditions K0 K3 --multiplier 2.0

Every tutor meets the same students in every condition (same reset seeds).
hint% and example% are the shares of these two actions among all actions.
"""
from __future__ import annotations

import argparse

import numpy as np

from .ablation_conditions import CONDITIONS, make_condition_env
from .baseline_tutors import Tutor, all_baselines
from .run_baselines import SessionResult, action_shares, run_session
from .simulator_a_bkt import PROFILES


def run_condition(
    name: str,
    tutor: Tutor,
    sessions: int,
    seed: int = 0,
    multiplier: float = 1.0,
    profile: str | None = None,
) -> list[SessionResult]:
    """Sessions of one tutor (any object with reset/act) under one condition."""
    env = make_condition_env(name, multiplier=multiplier, profile=profile)
    return [run_session(env, tutor, seed + i) for i in range(sessions)]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--conditions", nargs="+", choices=sorted(CONDITIONS), default=sorted(CONDITIONS))
    parser.add_argument("--sessions", type=int, default=1000)
    parser.add_argument("--seed", type=int, default=0, help="seed of the first student")
    parser.add_argument("--multiplier", type=float, default=1.0, help="effect of the actions that are on")
    parser.add_argument("--profile", choices=sorted(PROFILES), default=None, help="default: mix of all")
    args = parser.parse_args()
    if args.sessions < 1:
        parser.error("--sessions must be at least 1")
    if args.multiplier <= 0:
        parser.error("--multiplier must be positive")

    print(f"multiplier = {args.multiplier} (assumption), {args.sessions} sessions per row")
    print(
        f"{'cond':<6}{'tutor':<18}{'gain':>8}{'std':>8}{'cost':>8}{'reward':>8}{'steps':>8}"
        f"{'hint%':>8}{'example%':>10}"
    )
    for name in args.conditions:
        for tutor in all_baselines():
            res = run_condition(name, tutor, args.sessions, args.seed, args.multiplier, args.profile)
            shares = action_shares(res)
            gains = [r.gain for r in res]
            print(
                f"{name:<6}{tutor.name:<18}{np.mean(gains):>8.3f}{np.std(gains):>8.3f}"
                f"{np.mean([r.cost for r in res]):>8.1f}{np.mean([r.reward for r in res]):>8.3f}"
                f"{np.mean([r.steps for r in res]):>8.1f}"
                f"{100 * shares['hint']:>8.0f}{100 * shares['worked_example']:>10.0f}"
            )


if __name__ == "__main__":
    main()
