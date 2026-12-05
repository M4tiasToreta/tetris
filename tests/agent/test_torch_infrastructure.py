import numpy as np
import pytest

from tetris.agent.infrastructure.model_store import FileModelStore
from tetris.agent.infrastructure.torch_value_network import TorchValueNetwork


def test_fitting_moves_predictions_towards_the_targets():
    rng = np.random.default_rng(0)
    features = rng.normal(size=(256, 6)).astype(np.float32)
    targets = (features @ np.arange(6, dtype=np.float32)).astype(np.float32)
    network = TorchValueNetwork(feature_count=6, seed=0)
    first = network.fit(features, targets)
    for _ in range(300):
        last = network.fit(features, targets)
    assert last < first / 10


def test_the_target_copy_only_changes_when_synced():
    network = TorchValueNetwork(feature_count=3, seed=0)
    features = np.ones((4, 3), dtype=np.float32)
    before = network.predict_target(features)
    network.fit(features, np.full(4, 10.0, dtype=np.float32))
    assert np.allclose(network.predict_target(features), before)
    network.sync_target()
    assert np.allclose(network.predict_target(features), network.predict(features))


def test_predictions_have_one_value_per_afterstate():
    network = TorchValueNetwork(feature_count=5, seed=0)
    assert network.predict(np.zeros((7, 5), dtype=np.float32)).shape == (7,)


def test_saved_models_load_with_the_same_predictions_and_metadata(tmp_path):
    store = FileModelStore(tmp_path)
    network = TorchValueNetwork(feature_count=4, hidden=(16, 8), seed=1)
    network.fit(np.ones((8, 4), dtype=np.float32), np.ones(8, dtype=np.float32))
    store.save("modern-v1", network, {"ruleset": "modern", "episodes": 3})
    loaded, metadata = store.load("modern-v1")
    features = np.random.default_rng(2).normal(size=(5, 4)).astype(np.float32)
    assert np.allclose(loaded.predict(features), network.predict(features))
    assert metadata == {"ruleset": "modern", "episodes": 3}
    assert store.names() == ["modern-v1"]


def test_loading_a_missing_model_fails_clearly(tmp_path):
    with pytest.raises(FileNotFoundError, match="no-such"):
        FileModelStore(tmp_path).load("no-such")


def test_model_names_cannot_escape_the_store_folder(tmp_path):
    with pytest.raises(ValueError):
        FileModelStore(tmp_path).save("../evil", TorchValueNetwork(feature_count=2), {})
