import random

from tetris.domain.seven_bag import SevenBag
from tetris.domain.tetromino import Tetromino


def test_every_bag_of_seven_holds_each_tetromino_once():
    bag = SevenBag(random.Random(1))
    for _ in range(5):
        assert sorted(bag.take().name for _ in range(7)) == sorted(t.name for t in Tetromino)


def test_preview_shows_upcoming_pieces_without_taking_them():
    bag = SevenBag(random.Random(2))
    preview = bag.preview(10)
    assert len(preview) == 10
    assert bag.preview(10) == preview
    assert [bag.take() for _ in range(10)] == preview


def test_the_same_seed_deals_the_same_sequence():
    first = SevenBag(random.Random(42))
    second = SevenBag(random.Random(42))
    assert [first.take() for _ in range(21)] == [second.take() for _ in range(21)]
