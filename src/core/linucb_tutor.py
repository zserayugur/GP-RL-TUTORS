"""LinUCB tutor (WBS 8.1, FR-EXP-09, DD-12).

Disjoint LinUCB (Li et al., 2010, Algorithm 1): one ridge regression per action
predicts the *immediate* learning signal from the observation, and the tutor
picks the allowed action with the highest

    theta_a . x  +  alpha * sqrt(x . A_a^-1 . x)
    (predicted signal)  (bonus for actions it knows little about)

It is myopic on purpose: it scores the next step only and never the rest of the
session, so it is the reference point for the session-level learner (PPO).

Same interface as the baselines: `reset(seed)`, then `act(obs, action_mask)`.
It sees only the observation and the mask, never the environment or simulator.
Training is in run_linucb.py; the learning signal is passed to `learn()`.
"""
from __future__ import annotations

import copy
from pathlib import Path

import numpy as np

from .fraction_tutor_env import NUM_ACTIONS, OBS_DIM


class LinUCBTutor:
    name = "linucb"

    def __init__(self, alpha: float = 0.0, ridge: float = 1.0) -> None:
        """alpha: exploration strength (0 = always the best prediction, for evaluation)."""
        if alpha < 0 or ridge <= 0:
            raise ValueError("need alpha >= 0 and ridge > 0")
        self.alpha = alpha
        self.ridge = ridge
        # A_a = ridge * I + sum of x x^T; only its inverse is stored.
        self._a_inv = np.tile(np.eye(OBS_DIM) / ridge, (NUM_ACTIONS, 1, 1))
        self._b = np.zeros((NUM_ACTIONS, OBS_DIM))
        self._theta = np.zeros((NUM_ACTIONS, OBS_DIM))

    def reset(self, seed: int | None = None) -> None:
        pass  # what it learned carries over between students; no per-session state

    def scores(self, obs: np.ndarray) -> np.ndarray:
        x = np.asarray(obs, dtype=np.float64)
        scores = self._theta @ x
        if self.alpha > 0:
            variance = (self._a_inv @ x) @ x
            scores = scores + self.alpha * np.sqrt(np.maximum(variance, 0.0))
        return scores

    def act(self, obs: np.ndarray, action_mask: np.ndarray) -> int:
        return int(np.argmax(np.where(action_mask, self.scores(obs), -np.inf)))

    def learn(self, obs: np.ndarray, action: int, signal: float) -> None:
        """Update the chosen action only. obs is the observation it acted on."""
        x = np.asarray(obs, dtype=np.float64)
        a_inv = self._a_inv[action]
        ax = a_inv @ x
        a_inv -= np.outer(ax, ax) / (1.0 + x @ ax)  # Sherman-Morrison
        self._b[action] += signal * x
        self._theta[action] = a_inv @ self._b[action]

    def frozen(self) -> "LinUCBTutor":
        """Evaluation view: same knowledge, no exploration. Do not call learn() on it."""
        view = copy.copy(self)
        view.alpha = 0.0
        return view

    def save(self, path: str | Path) -> None:
        np.savez_compressed(path, a_inv=self._a_inv, b=self._b, alpha=self.alpha, ridge=self.ridge)

    @classmethod
    def load(cls, path: str | Path) -> "LinUCBTutor":
        with np.load(path) as data:
            tutor = cls(float(data["alpha"]), float(data["ridge"]))
            tutor._a_inv = data["a_inv"]
            tutor._b = data["b"]
        tutor._theta = np.einsum("aij,aj->ai", tutor._a_inv, tutor._b)
        return tutor
