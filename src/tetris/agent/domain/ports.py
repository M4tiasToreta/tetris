from typing import Protocol

import numpy as np


class ValueFunction(Protocol):
    """Estimates how good an afterstate is: the reward still to come from it."""

    def predict(self, features: np.ndarray) -> np.ndarray:
        """Values of a (N, F) feature batch, shaped (N,)."""
        ...

    def predict_target(self, features: np.ndarray) -> np.ndarray:
        """Values from the slowly updated target copy, used for training targets."""
        ...

    def fit(self, features: np.ndarray, targets: np.ndarray) -> float:
        """One gradient step towards the targets; returns the loss."""
        ...

    def sync_target(self) -> None: ...


class ModelStore(Protocol):
    """Where trained value functions are kept."""

    def save(self, name: str, value: ValueFunction, metadata: dict) -> None: ...

    def load(self, name: str) -> tuple[ValueFunction, dict]: ...

    def names(self) -> list[str]: ...
