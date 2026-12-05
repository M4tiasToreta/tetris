from tetris.agent.domain.reward import RewardPolicy
from tetris.domain.clearing import LineClear, SpinKind


def test_attack_is_what_pays_most():
    policy = RewardPolicy()
    quad = policy.reward(LineClear(4), attack=4, tops_out=False)
    four_singles = 4 * policy.reward(LineClear(1), attack=0, tops_out=False)
    assert quad > four_singles


def test_every_surviving_piece_earns_a_little():
    assert RewardPolicy().reward(LineClear(0), attack=0, tops_out=False) > 0


def test_topping_out_is_punished():
    assert RewardPolicy().reward(LineClear(0), attack=0, tops_out=True) < -1


def test_weights_are_configurable():
    policy = RewardPolicy(attack=2.0, line=0.0, survival=0.0, top_out=0.0)
    assert policy.reward(LineClear(2, SpinKind.FULL), attack=4, tops_out=False) == 8.0
