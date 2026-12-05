import numpy as np


class ReplayBuffer:
    """Fixed-size memory of afterstate transitions (features, reward, next features, done)."""

    def __init__(self, capacity: int, feature_count: int) -> None:
        self._states = np.zeros((capacity, feature_count), dtype=np.float32)
        self._next_states = np.zeros((capacity, feature_count), dtype=np.float32)
        self._rewards = np.zeros(capacity, dtype=np.float32)
        self._dones = np.zeros(capacity, dtype=bool)
        self._capacity = capacity
        self._size = 0
        self._cursor = 0

    def __len__(self) -> int:
        return self._size

    def add(self, state, reward: float, next_state, done: bool) -> None:
        i = self._cursor
        self._states[i], self._rewards[i] = state, reward
        self._next_states[i], self._dones[i] = next_state, done
        self._cursor = (i + 1) % self._capacity
        self._size = min(self._size + 1, self._capacity)

    def sample(self, count: int, rng: np.random.Generator):
        index = rng.integers(0, self._size, size=count)
        return self._states[index], self._rewards[index], self._next_states[index], self._dones[index]
