"""Turn a saved model into an AI player; shared by the game and the CLIs."""

from tetris.agent.application.agent_player import AgentPlayer
from tetris.agent.application.autopilot import AgentAutopilot
from tetris.agent.domain.features import FEATURE_NAMES
from tetris.agent.domain.reward import RewardPolicy
from tetris.agent.infrastructure.model_store import FileModelStore


def load_autopilot(store: FileModelStore, name: str) -> AgentAutopilot:
    network, metadata = store.load(name)
    if metadata.get("feature_names") != list(FEATURE_NAMES):
        raise ValueError(f"{name} was trained on different features; train a new model")
    reward = RewardPolicy(**metadata["reward"]) if "reward" in metadata else RewardPolicy()
    return AgentAutopilot(AgentPlayer(network, reward))
