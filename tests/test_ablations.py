from src.core.simulator_a_bkt import SimulatorA
from src.training.ablations import (
    HINT_WORKED_EXAMPLE_CONDITIONS,
    ONE_AT_A_TIME_CONDITIONS,
    REWARD_MODE_CONDITIONS,
    AblationCondition,
    all_conditions,
    run_condition,
)


def test_k0_turns_both_actions_off():
    sim = SimulatorA(action_effects=HINT_WORKED_EXAMPLE_CONDITIONS["K0_both_off"])
    assert sim.action_effects["hint"] == 0.0
    assert sim.action_effects["worked_example"] == 0.0


def test_k1_is_hint_only():
    sim = SimulatorA(action_effects=HINT_WORKED_EXAMPLE_CONDITIONS["K1_hint_only"])
    assert sim.action_effects["hint"] > 0.0
    assert sim.action_effects["worked_example"] == 0.0


def test_k2_is_worked_example_only():
    sim = SimulatorA(action_effects=HINT_WORKED_EXAMPLE_CONDITIONS["K2_worked_example_only"])
    assert sim.action_effects["hint"] == 0.0
    assert sim.action_effects["worked_example"] > 0.0


def test_k3_matches_the_project_default():
    from src.core.simulator_a_bkt import DEFAULT_ACTION_EFFECTS

    sim_k3 = SimulatorA(action_effects=HINT_WORKED_EXAMPLE_CONDITIONS["K3_both_on"])
    sim_default = SimulatorA()
    assert sim_k3.action_effects["hint"] == sim_default.action_effects["hint"] == DEFAULT_ACTION_EFFECTS["hint"]
    assert (
        sim_k3.action_effects["worked_example"]
        == sim_default.action_effects["worked_example"]
        == DEFAULT_ACTION_EFFECTS["worked_example"]
    )


def test_one_at_a_time_removes_exactly_one_action_from_k3():
    base = HINT_WORKED_EXAMPLE_CONDITIONS["K3_both_on"]
    for name, effects in ONE_AT_A_TIME_CONDITIONS.items():
        removed = [a for a in effects if effects[a] == 0.0 and base.get(a, 1.0) != 0.0]
        assert len(removed) == 1, f"{name} should zero out exactly one teaching action"


def test_reward_mode_conditions_cover_expected_and_sampled():
    assert set(REWARD_MODE_CONDITIONS.values()) == {"expected", "sampled"}


def test_all_conditions_are_distinct_and_well_formed():
    conditions = all_conditions()
    names = [c.name for c in conditions]
    assert len(names) == len(set(names)), "condition names must be unique"
    for c in conditions:
        assert isinstance(c, AblationCondition)
        assert c.reward_mode in ("expected", "sampled")
        # every action_effects dict must be a valid override (no unknown actions)
        SimulatorA(action_effects=c.action_effects)


def test_run_condition_trains_without_crashing():
    condition = AblationCondition("K0_both_off_smoke", action_effects={"hint": 0.0, "worked_example": 0.0})
    model = run_condition(condition, total_timesteps=64, seed=0, n_steps=64, batch_size=32)
    assert model.num_timesteps >= 64
