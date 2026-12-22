"""Run the three baseline tutors on Simulator A and print a comparison table.

    python -m src.core.run_baselines --sessions 1000
    python -m src.core.run_baselines --sessions 1000 --teach-multiplier 2.0

Every tutor meets the same students (same reset seeds). Gain is the normalised
gain g_norm; cost is the sum of action costs; reward = gain - lambda * cost.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass

import numpy as np

from .baseline_tutors import Tutor, all_baselines
from .fraction_tutor_env import (
    ACTION_COST,
    ACTION_NAMES,
    ACTIONS_PER_SKILL,
    FINISH_ACTION,
    LAMBDA_COST,
    FractionTutorEnv,
)
from .simulator_a_bkt import ASSISTMENTS_BKT_PARAMS, PROFILES, TRACKER_BKT_PARAMS, SimulatorA

TEACH_ACTIONS = ("hint", "worked_example", "short_lecture")

# G/S of the tracker. "multiple_choice" is what make_env() uses, because exercise
# items are multiple choice. "short_answer" (before 22 Dec 2026) is for comparison.
TRACKER_PARAMS = {
    "multiple_choice": TRACKER_BKT_PARAMS,
    "short_answer": ASSISTMENTS_BKT_PARAMS,
}


@dataclass
class SessionResult:
    gain: float
    cost: float
    reward: float
    actions: list[int]

    @property
    def steps(self) -> int:
        return len(self.actions)


def run_session(env: FractionTutorEnv, tutor: Tutor, seed: int) -> SessionResult:
    obs, _ = env.reset(seed=seed)
    tutor.reset(seed=seed)
    actions: list[int] = []
    reward = cost = 0.0
    done = False
    while not done:
        action = tutor.act(obs, env.action_masks())
        obs, r, terminated, truncated, _ = env.step(action)
        done = terminated or truncated
        actions.append(action)
        reward += r
        if action != FINISH_ACTION:
            cost += ACTION_COST[ACTION_NAMES[action % ACTIONS_PER_SKILL]]
    return SessionResult(gain=reward + LAMBDA_COST * cost, cost=cost, reward=reward, actions=actions)


def action_shares(results: list[SessionResult]) -> dict[str, float]:
    """Share of each action type over all sessions (action distribution report)."""
    names = [
        "finish" if a == FINISH_ACTION else ACTION_NAMES[a % ACTIONS_PER_SKILL]
        for r in results
        for a in r.actions
    ]
    return {n: names.count(n) / len(names) for n in (*ACTION_NAMES, "finish")}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--sessions", type=int, default=1000)
    parser.add_argument("--seed", type=int, default=0, help="seed of the first student")
    parser.add_argument("--profile", choices=sorted(PROFILES), default=None, help="default: mix of all")
    parser.add_argument(
        "--teach-multiplier",
        type=float,
        default=None,
        help="same multiplier for hint, worked example and lecture (default: simulator defaults)",
    )
    parser.add_argument("--tracker", choices=sorted(TRACKER_PARAMS), default="multiple_choice")
    args = parser.parse_args()
    if args.sessions < 1:
        parser.error("--sessions must be at least 1")

    effects = None if args.teach_multiplier is None else dict.fromkeys(TEACH_ACTIONS, args.teach_multiplier)
    env = FractionTutorEnv(
        student_model=SimulatorA(profile=args.profile, action_effects=effects),
        bkt_params=TRACKER_PARAMS[args.tracker],
    )

    print(f"{'tutor':<18}{'gain':>8}{'std':>8}{'cost':>8}{'reward':>8}{'steps':>8}")
    shares = {}
    for tutor in all_baselines():
        res = [run_session(env, tutor, args.seed + i) for i in range(args.sessions)]
        shares[tutor.name] = action_shares(res)
        gains = [r.gain for r in res]
        print(
            f"{tutor.name:<18}{np.mean(gains):>8.3f}{np.std(gains):>8.3f}"
            f"{np.mean([r.cost for r in res]):>8.1f}{np.mean([r.reward for r in res]):>8.3f}"
            f"{np.mean([r.steps for r in res]):>8.1f}"
        )
    print("\nAction shares (%)")
    for name, s in shares.items():
        print(f"{name:<18}" + "  ".join(f"{a}={100 * v:.0f}" for a, v in s.items()))


if __name__ == "__main__":
    main()
