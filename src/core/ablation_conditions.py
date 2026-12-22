"""2x2 ablation of hint and worked example, conditions K0-K3 (WBS 6.4, FR-EXP-12).

    condition   hint   worked example
    K0          off    off
    K1          on     off
    K2          off    on
    K3          on     on      (= the simulator default)

The GP-1 work plan fixes the 2x2 design and K0 = no effect. Which single action
is K1 and which is K2 is our own numbering, not stated in the plan.

"Off" means the action teaches nothing (multiplier 0). It stays in the action
space, still costs its price and still uses a step, so the action mask and the
observation are the same in all four conditions and every tutor (baseline,
LinUCB, PPO) runs unchanged. A tutor that learns should stop choosing it.

"On" means the assumed multiplier: 1.0 for training, 0.5 and 2.0 for the
wrong-assumption test (H5). These values are assumptions, not findings. The
short lecture is not part of the 2x2: it is on in all four conditions.
"""
from __future__ import annotations

from dataclasses import dataclass

from .fraction_tutor_env import FractionTutorEnv
from .simulator_a_bkt import TRACKER_BKT_PARAMS, SimulatorA


@dataclass(frozen=True)
class Condition:
    hint: bool
    worked_example: bool


CONDITIONS: dict[str, Condition] = {
    "K0": Condition(hint=False, worked_example=False),
    "K1": Condition(hint=True, worked_example=False),
    "K2": Condition(hint=False, worked_example=True),
    "K3": Condition(hint=True, worked_example=True),
}


def condition_effects(name: str, multiplier: float = 1.0) -> dict[str, float]:
    """`action_effects` for SimulatorA. `multiplier` is used for every action that is on."""
    if name not in CONDITIONS:
        raise ValueError(f"unknown condition {name!r}, expected one of {sorted(CONDITIONS)}")
    if multiplier <= 0:
        raise ValueError("multiplier must be positive; use K0-K2 to switch an action off")
    condition = CONDITIONS[name]
    return {
        "hint": multiplier if condition.hint else 0.0,
        "worked_example": multiplier if condition.worked_example else 0.0,
        "short_lecture": multiplier,
    }


def make_condition_env(
    name: str, multiplier: float = 1.0, profile: str | None = None, **env_kwargs
) -> FractionTutorEnv:
    """Same environment as simulator_a_bkt.make_env(), under condition `name`."""
    return FractionTutorEnv(
        student_model=SimulatorA(profile=profile, action_effects=condition_effects(name, multiplier)),
        bkt_params=TRACKER_BKT_PARAMS,
        **env_kwargs,
    )
