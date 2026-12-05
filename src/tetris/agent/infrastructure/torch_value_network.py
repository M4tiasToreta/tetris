import copy

import numpy as np
import torch
from torch import nn


class TorchValueNetwork:
    """A small MLP value function with a target copy, trained with Adam on Huber loss."""

    def __init__(
        self,
        feature_count: int,
        hidden: tuple[int, ...] = (128, 64),
        learning_rate: float = 1e-3,
        seed: int | None = None,
    ) -> None:
        if seed is not None:
            torch.manual_seed(seed)
        self.feature_count = feature_count
        self.hidden = tuple(hidden)
        self.learning_rate = learning_rate
        layers: list[nn.Module] = []
        width = feature_count
        for size in self.hidden:
            layers += [nn.Linear(width, size), nn.ReLU()]
            width = size
        layers.append(nn.Linear(width, 1))
        self.model = nn.Sequential(*layers)
        self.target = copy.deepcopy(self.model)
        self._optimizer = torch.optim.Adam(self.model.parameters(), lr=learning_rate)
        self._loss = nn.SmoothL1Loss()

    def predict(self, features: np.ndarray) -> np.ndarray:
        return self._run(self.model, features)

    def predict_target(self, features: np.ndarray) -> np.ndarray:
        return self._run(self.target, features)

    def fit(self, features: np.ndarray, targets: np.ndarray) -> float:
        self.model.train()
        prediction = self.model(torch.from_numpy(np.asarray(features, dtype=np.float32))).squeeze(1)
        loss = self._loss(prediction, torch.from_numpy(np.asarray(targets, dtype=np.float32)))
        self._optimizer.zero_grad()
        loss.backward()
        self._optimizer.step()
        return float(loss.item())

    def sync_target(self) -> None:
        self.target.load_state_dict(self.model.state_dict())

    @staticmethod
    def _run(model: nn.Module, features: np.ndarray) -> np.ndarray:
        model.eval()
        with torch.no_grad():
            tensor = torch.from_numpy(np.asarray(features, dtype=np.float32))
            return model(tensor).squeeze(1).numpy()
