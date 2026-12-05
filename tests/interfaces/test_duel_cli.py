import io

import pytest

from tetris.agent.domain.features import FEATURE_NAMES
from tetris.agent.infrastructure.model_store import FileModelStore
from tetris.agent.infrastructure.torch_value_network import TorchValueNetwork
from tetris.interfaces.cli.duel import main


@pytest.fixture
def models(tmp_path):
    store = FileModelStore(tmp_path)
    for name, seed in (("alpha", 1), ("beta", 2)):
        store.save(name, TorchValueNetwork(len(FEATURE_NAMES), (8,), seed=seed),
                   {"ruleset": "modern", "episodes": 1, "feature_names": list(FEATURE_NAMES)})
    store.save("old", TorchValueNetwork(3, (4,)), {"feature_names": ["a", "b", "c"]})
    return tmp_path


def run(*args: str) -> str:
    out = io.StringIO()
    assert main(list(args), out=out) == 0
    return out.getvalue()


def test_a_duel_reports_every_match_and_the_totals(models):
    output = run("alpha", "beta", "--matches", "3", "--max-pieces", "20",
                 "--models-dir", str(models))
    assert output.count("match ") == 3
    assert "alpha" in output.splitlines()[-1] and "beta" in output.splitlines()[-1]
    assert "draws" in output


def test_a_model_can_duel_itself(models):
    assert "draws" in run("alpha", "alpha", "--matches", "1", "--max-pieces", "10",
                          "--models-dir", str(models))


def test_models_trained_on_other_features_are_refused(models):
    with pytest.raises(SystemExit, match="different features"):
        main(["alpha", "old", "--models-dir", str(models)], out=io.StringIO())
