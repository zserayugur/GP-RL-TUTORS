"""Train the LinUCB tutor on Simulator A and compare it with the baselines.

    python -m src.core.run_linucb --jobs 4                 # 10 training seeds
    python -m src.core.run_linucb --jobs 4 --signal tracker

Test students are the ones run_baselines.py uses (seeds 0, 1, 2, ...). Training
and alpha-selection students come from separate seed ranges.

Learning signal (ASSUMPTION, to be confirmed by the team). The env pays the gain
only at the end of the session, but LinUCB needs a signal after every step:

  - "gain":    change in g_norm caused by this step, minus lambda * cost. The
               steps of a session add up to exactly the env reward, so LinUCB and
               PPO are trained on the same objective. Like that reward, it is
               computed from the hidden state, during training only (DD-06). It is
               never part of the observation.
  - "tracker": the same change, estimated by the BKT tracker from the answers.
               No hidden state at all, but hints, examples and lectures always
               look useless because the tracker moves only on answers.
"""
from __future__ import annotations

import argparse
from collections.abc import Callable
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from .baseline_tutors import OBS_MASTERY, Tutor, all_baselines
from .fraction_tutor_env import (
    ACTION_COST,
    ACTION_NAMES,
    ACTIONS_PER_SKILL,
    FINISH_ACTION,
    LAMBDA_COST,
    NUM_SKILLS,
    FractionTutorEnv,
)
from .linucb_tutor import LinUCBTutor
from .run_baselines import TEACH_ACTIONS, SessionResult, action_shares, run_session
from .simulator_a_bkt import ASSISTMENTS_BKT_PARAMS, TRACKER_BKT_PARAMS, SimulatorA

SIGNALS = ("gain", "tracker")

# Chosen on validation students (0.01, 0.03 and 0.1 were close; 2 training seeds each),
# before short_lecture was masked and the env sampled the pre-test itself.
ALPHA = 0.1
TRAIN_SESSIONS = 10_000
CURVE_POINTS = (0, 100, 300, 1000, 3000, 10_000)
TRAIN_SEED_START = 1_000_000  # training seed i uses students from (i + 1) * 1_000_000
VALIDATION_SEED_START = 500_000


def make_training_env(teach_multiplier: float = 1.0) -> FractionTutorEnv:
    effects = dict.fromkeys(TEACH_ACTIONS, teach_multiplier)
    return FractionTutorEnv(SimulatorA(action_effects=effects), bkt_params=TRACKER_BKT_PARAMS)


def action_cost(action: int) -> float:
    return 0.0 if action == FINISH_ACTION else ACTION_COST[ACTION_NAMES[action % ACTIONS_PER_SKILL]]


# Short-answer score gained when a skill goes from not learned to learned.
_SCORE_STEP = np.array([1.0 - p.s - p.g for p in ASSISTMENTS_BKT_PARAMS])
_SCORE_FLOOR = np.array([p.g for p in ASSISTMENTS_BKT_PARAMS])


def tracker_score(obs: np.ndarray) -> float:
    """Expected test score according to the BKT tracker (observable)."""
    return float(np.mean(_SCORE_FLOOR + _SCORE_STEP * obs[OBS_MASTERY]))


def train(
    tutor: LinUCBTutor,
    env: FractionTutorEnv,
    sessions: int,
    first_student: int,
    signal: str = "gain",
    after_session: Callable[[int], None] | None = None,
) -> LinUCBTutor:
    if signal not in SIGNALS:
        raise ValueError(f"unknown signal {signal!r}")

    def score(obs: np.ndarray) -> float:
        return env.student_model.expected_test_score() if signal == "gain" else tracker_score(obs)

    for i in range(sessions):
        obs, _ = env.reset(seed=first_student + i)
        tutor.reset(first_student + i)
        before = first = score(obs)
        done = False
        while not done:
            seen = obs  # what the tutor acted on
            action = tutor.act(seen, env.action_masks())
            obs, _, terminated, truncated, _ = env.step(action)
            done = terminated or truncated
            after = score(obs)
            tutor.learn(seen, action, (after - before) / (1.0 - first) - LAMBDA_COST * action_cost(action))
            before = after
        if after_session is not None:
            after_session(i + 1)
    return tutor


def evaluate(tutor: Tutor, env: FractionTutorEnv, sessions: int, first_student: int) -> list[SessionResult]:
    """Test a tutor. LinUCB is frozen: it neither explores nor learns here."""
    if isinstance(tutor, LinUCBTutor):
        tutor = tutor.frozen()
    return [run_session(env, tutor, first_student + i) for i in range(sessions)]


def summary(results: list[SessionResult]) -> np.ndarray:
    """Mean gain, cost, reward, steps."""
    return np.mean([(r.gain, r.cost, r.reward, r.steps) for r in results], axis=0)


def print_row(name: str, values: np.ndarray, note: str = "") -> None:
    gain, cost, reward, steps = values
    print(f"{name:<18}{gain:>8.3f}{cost:>8.1f}{reward:>8.3f}{steps:>8.1f}  {note}", flush=True)


def train_and_test(args: argparse.Namespace, seed: int) -> tuple[list[SessionResult], list[tuple[int, np.ndarray]]]:
    """One training seed: (results on the test students, learning curve on validation students)."""
    env = make_training_env(args.teach_multiplier)
    curve_env = make_training_env(args.teach_multiplier)
    tutor = LinUCBTutor(args.alpha)
    curve: list[tuple[int, np.ndarray]] = []

    def add_curve_point(done: int) -> None:
        if args.curve and done in CURVE_POINTS:
            results = evaluate(tutor, curve_env, args.sessions, VALIDATION_SEED_START)
            curve.append((done, summary(results)))

    add_curve_point(0)
    first = (seed + 1) * TRAIN_SEED_START
    train(tutor, env, args.train_sessions, first, args.signal, add_curve_point)
    if args.save_dir is not None:
        args.save_dir.mkdir(parents=True, exist_ok=True)
        tutor.save(args.save_dir / f"linucb_{args.signal}_seed{seed}.npz")
    first_student = VALIDATION_SEED_START if args.validate else 0
    return evaluate(tutor, env, args.sessions, first_student), curve


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--sessions", type=int, default=1000, help="test students")
    parser.add_argument("--train-sessions", type=int, default=TRAIN_SESSIONS)
    parser.add_argument("--train-seeds", type=int, default=10, help="independent training runs (FR-EXP-09: >= 10)")
    parser.add_argument("--alpha", type=float, default=ALPHA)
    parser.add_argument("--signal", choices=SIGNALS, default="gain")
    parser.add_argument("--teach-multiplier", type=float, default=1.0)
    parser.add_argument("--validate", action="store_true", help="use validation students (to choose alpha)")
    parser.add_argument("--curve", action="store_true", help="also print the learning curve (slower)")
    parser.add_argument("--save-dir", type=Path, default=None, help="save the trained tutors, e.g. models/exported")
    parser.add_argument("--jobs", type=int, default=1, help="training seeds to run at the same time")
    args = parser.parse_args()
    if min(args.sessions, args.train_sessions, args.train_seeds, args.jobs) < 1:
        parser.error("session, seed and job counts must be at least 1")

    env = make_training_env(args.teach_multiplier)
    first_student = VALIDATION_SEED_START if args.validate else 0
    print(f"{'tutor':<18}{'gain':>8}{'cost':>8}{'reward':>8}{'steps':>8}")
    baselines = {t.name: evaluate(t, env, args.sessions, first_student) for t in all_baselines()}
    for name, results in baselines.items():
        print_row(name, summary(results))

    with ProcessPoolExecutor(args.jobs) as pool:
        runs = list(pool.map(train_and_test, [args] * args.train_seeds, range(args.train_seeds)))
    rows = [summary(results) for results, _ in runs]
    for seed, row in enumerate(rows):
        print_row(f"  linucb seed {seed}", row)
    print_row("linucb", np.mean(rows, axis=0), f"mean of {len(rows)} training seeds")
    print_row("  std over seeds", np.std(rows, axis=0))

    print("\nLinUCB minus baseline, same students (mean, 95% CI over students)")
    for name, results in baselines.items():
        for field in ("gain", "reward"):
            ours = np.mean([[getattr(r, field) for r in run] for run, _ in runs], axis=0)
            diff = ours - [getattr(r, field) for r in results]
            half = 1.96 * np.std(diff) / np.sqrt(len(diff))
            print(f"  {name:<18}{field:<8}{diff.mean():+.3f}  [{diff.mean() - half:+.3f}, {diff.mean() + half:+.3f}]")

    if args.curve:
        print("\nLearning curve, validation students (mean over training seeds)")
        for i, (done, _) in enumerate(runs[0][1]):
            print_row(f"  after {done}", np.mean([curve[i][1] for _, curve in runs], axis=0))

    shares = [action_shares(results) for results, _ in runs]
    print("\nLinUCB action shares (%)")
    print("  ".join(f"{a}={100 * np.mean([s[a] for s in shares]):.0f}" for a in shares[0]))


if __name__ == "__main__":
    main()
