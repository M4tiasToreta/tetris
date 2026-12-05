import io

import pytest

from tetris.agent.domain.features import FEATURE_NAMES
from tetris.agent.infrastructure.model_store import FileModelStore
from tetris.interfaces.cli.train import default_epsilon_decay, main

TINY = ["--episodes", "2", "--max-pieces", "15", "--warmup", "10", "--batch-size", "8",
        "--hidden", "8", "--save-every", "1"]


def run(*args: str) -> str:
    out = io.StringIO()
    assert main(list(args), out=out) == 0
    return out.getvalue()


def test_training_saves_a_model_with_its_metadata(tmp_path):
    output = run("--name", "tiny", "--models-dir", str(tmp_path), *TINY)
    assert "episode" in output and "APP" in output
    _, metadata = FileModelStore(tmp_path).load("tiny")
    assert metadata["ruleset"] == "modern"
    assert metadata["episodes"] == 2
    assert metadata["feature_names"] == list(FEATURE_NAMES)


def test_resuming_continues_the_episode_count(tmp_path):
    run("--name", "tiny", "--models-dir", str(tmp_path), *TINY)
    run("--name", "tiny", "--models-dir", str(tmp_path), "--resume", *TINY)
    _, metadata = FileModelStore(tmp_path).load("tiny")
    assert metadata["episodes"] == 4


def test_evaluation_reports_greedy_play(tmp_path):
    run("--name", "tiny", "--models-dir", str(tmp_path), *TINY)
    output = run("--name", "tiny", "--models-dir", str(tmp_path), "--evaluate", "2",
                 "--max-pieces", "15")
    assert "evaluation" in output.lower()
    assert "attack per piece" in output.lower()


def test_classic_models_can_be_trained_too(tmp_path):
    run("--name", "old", "--ruleset", "classic", "--models-dir", str(tmp_path), *TINY)
    assert FileModelStore(tmp_path).load("old")[1]["ruleset"] == "classic"


def test_unknown_rulesets_are_rejected(tmp_path):
    with pytest.raises(SystemExit):
        main(["--name", "x", "--ruleset", "zen", "--models-dir", str(tmp_path)], out=io.StringIO())


def test_reward_weights_are_chosen_on_the_command_line_and_recorded(tmp_path):
    run("--name", "tiny", "--models-dir", str(tmp_path), "--attack-reward", "2",
        "--survival-reward", "0.5", "--line-reward", "0", "--top-out-penalty", "-9", *TINY)
    _, metadata = FileModelStore(tmp_path).load("tiny")
    assert metadata["reward"] == {"attack": 2.0, "line": 0.0, "survival": 0.5, "top_out": -9.0}


def test_exploration_decays_within_a_few_hundred_episodes_by_default():
    assert default_epsilon_decay(3000) == 300
    assert default_epsilon_decay(90) == 30
    assert default_epsilon_decay(1) == 1
