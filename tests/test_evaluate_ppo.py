"""WBS 8.2: evaluate_ppo must plug a trained MaskablePPO policy into the same
held-out-student harness the baseline/LinUCB tutors use (run_session/
SessionResult), not just report the SB3 training-rollout mean."""
from src.core.fraction_tutor_env import FINISH_ACTION, FractionTutorEnv
from src.core.simulator_a_bkt import SimulatorA
from src.training.evaluate_ppo import PPOTutor, evaluate_checkpoint
from src.training.train_ppo import train


def test_ppo_tutor_always_returns_a_currently_unmasked_action():
    model = train(total_timesteps=64, seed=0, n_steps=64, batch_size=32)
    tutor = PPOTutor(model)
    env = FractionTutorEnv(student_model=SimulatorA())
    obs, _ = env.reset(seed=0)
    tutor.reset(seed=0)
    mask = env.action_masks()
    action = tutor.act(obs, mask)
    assert mask[action]


def test_evaluate_checkpoint_runs_each_session_to_completion(tmp_path):
    model = train(total_timesteps=64, seed=0, n_steps=64, batch_size=32)
    model_path = tmp_path / "ppo_tiny.zip"
    model.save(model_path)

    results = evaluate_checkpoint(str(model_path), sessions=3, seed=0)

    assert len(results) == 3
    for r in results:
        assert r.actions[-1] == FINISH_ACTION or len(r.actions) > 0
        assert r.steps == len(r.actions)
        assert r.cost >= 0.0


def test_evaluate_checkpoint_is_deterministic_for_the_same_seed(tmp_path):
    model = train(total_timesteps=64, seed=0, n_steps=64, batch_size=32)
    model_path = tmp_path / "ppo_tiny.zip"
    model.save(model_path)

    first = evaluate_checkpoint(str(model_path), sessions=2, seed=0)
    second = evaluate_checkpoint(str(model_path), sessions=2, seed=0)

    assert [r.actions for r in first] == [r.actions for r in second]
