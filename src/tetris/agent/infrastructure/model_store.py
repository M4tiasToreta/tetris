import re
from pathlib import Path

import torch

from tetris.agent.infrastructure.torch_value_network import TorchValueNetwork

_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]*$")


class FileModelStore:
    """Keeps trained networks as `<name>.pt` files in a folder (models/ by default)."""

    def __init__(self, directory: Path | str = "models") -> None:
        self._directory = Path(directory)

    def save(self, name: str, value: TorchValueNetwork, metadata: dict) -> None:
        path = self._path(name)
        path.parent.mkdir(parents=True, exist_ok=True)
        torch.save(
            {
                "config": {
                    "feature_count": value.feature_count,
                    "hidden": list(value.hidden),
                    "learning_rate": value.learning_rate,
                },
                "state": value.model.state_dict(),
                "metadata": metadata,
            },
            path,
        )

    def load(self, name: str) -> tuple[TorchValueNetwork, dict]:
        path = self._path(name)
        if not path.exists():
            raise FileNotFoundError(f"no model named {name!r} in {self._directory}")
        saved = torch.load(path, weights_only=True)
        config = saved["config"]
        network = TorchValueNetwork(
            config["feature_count"], tuple(config["hidden"]), config["learning_rate"]
        )
        network.model.load_state_dict(saved["state"])
        network.sync_target()
        return network, saved["metadata"]

    def names(self) -> list[str]:
        if not self._directory.exists():
            return []
        return sorted(path.stem for path in self._directory.glob("*.pt"))

    def _path(self, name: str) -> Path:
        if not _NAME.match(name):
            raise ValueError(f"invalid model name {name!r}")
        return self._directory / f"{name}.pt"
