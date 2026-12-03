from tetris.domain.active_piece import ActivePiece
from tetris.domain.board import Board
from tetris.domain.game import Game
from tetris.domain.position import Position
from tetris.domain.tetromino import Rotation, Tetromino


class FixedSequence:
    """Deals the given tetrominoes in order, then O pieces forever."""

    def __init__(self, *tetrominoes: Tetromino) -> None:
        self._queue = list(tetrominoes)

    def take(self) -> Tetromino:
        return self._queue.pop(0) if self._queue else Tetromino.O

    def preview(self, count: int) -> list[Tetromino]:
        return (self._queue + [Tetromino.O] * count)[:count]


def game_with(*tetrominoes: Tetromino, board: Board | None = None) -> Game:
    return Game(FixedSequence(*tetrominoes), board)


def bottom_row_with_gap(cols: range) -> Board:
    board = Board()
    board.lock({Position(21, c) for c in range(10) if c not in cols}, Tetromino.Z)
    return board


def test_a_new_game_spawns_the_first_piece_from_the_queue():
    game = game_with(Tetromino.T, Tetromino.I)
    assert game.active == ActivePiece.spawn(Tetromino.T, 10)
    assert game.next_pieces(2) == [Tetromino.I, Tetromino.O]
    assert not game.is_over


def test_the_active_piece_moves_sideways_until_it_hits_the_wall():
    game = game_with(Tetromino.O)
    assert game.move_left()
    for _ in range(3):
        game.move_left()
    assert not game.move_left()
    assert min(c.col for c in game.active.cells()) == 0
    assert game.move_right()


def test_rotation_is_refused_when_the_rotated_piece_would_not_fit():
    game = game_with(Tetromino.I)
    assert game.rotate_clockwise()
    while game.move_right():
        pass
    before = game.active
    assert not game.rotate_counterclockwise()
    assert game.active == before


def test_rotating_counterclockwise_turns_the_piece_left():
    game = game_with(Tetromino.T)
    assert game.rotate_counterclockwise()
    assert game.active.rotation is Rotation.LEFT


def test_gravity_moves_the_piece_down_one_row_per_interval():
    game = game_with(Tetromino.O)
    start = game.active.origin.row
    game.advance(999)
    assert game.active.origin.row == start
    game.advance(1)
    assert game.active.origin.row == start + 1
    game.advance(3000)
    assert game.active.origin.row == start + 4


def test_a_piece_locks_when_gravity_cannot_move_it_and_the_next_one_spawns():
    game = game_with(Tetromino.O, Tetromino.T)
    game.advance(21 * 1000)  # 20 rows of falling, then one step to lock
    assert set(game.locked_cells()) == {
        Position(20, 4), Position(20, 5), Position(21, 4), Position(21, 5)
    }
    assert game.active == ActivePiece.spawn(Tetromino.T, 10)


def test_hard_drop_locks_the_piece_at_the_bottom_and_scores_two_per_row():
    game = game_with(Tetromino.O, Tetromino.T)
    game.hard_drop()
    assert Position(21, 4) in game.locked_cells()
    assert game.score.points == 2 * 20
    assert game.active.tetromino is Tetromino.T


def test_soft_drop_moves_one_row_and_scores_one_point():
    game = game_with(Tetromino.O)
    row = game.active.origin.row
    assert game.soft_drop()
    assert game.active.origin.row == row + 1
    assert game.score.points == 1


def test_soft_drop_on_the_floor_locks_the_piece():
    game = game_with(Tetromino.O, Tetromino.J)
    for _ in range(20):
        game.soft_drop()
    assert not game.soft_drop()
    assert game.active.tetromino is Tetromino.J
    assert len(game.locked_cells()) == 4


def test_the_ghost_shows_where_a_hard_drop_would_land():
    game = game_with(Tetromino.O)
    assert game.ghost().cells() == {
        Position(20, 4), Position(20, 5), Position(21, 4), Position(21, 5)
    }


def test_completing_a_row_clears_it_and_scores_it():
    game = game_with(Tetromino.I, board=bottom_row_with_gap(range(3, 7)))
    game.hard_drop()
    assert game.locked_cells() == {}
    assert game.score.lines == 1
    assert game.score.points == 100 + 2 * 20


def test_hold_stores_the_active_piece_and_spawns_the_next():
    game = game_with(Tetromino.T, Tetromino.S)
    assert game.hold()
    assert game.held is Tetromino.T
    assert game.active == ActivePiece.spawn(Tetromino.S, 10)


def test_hold_can_be_used_only_once_per_piece():
    game = game_with(Tetromino.T, Tetromino.S)
    game.hold()
    assert not game.can_hold
    assert not game.hold()
    assert game.held is Tetromino.T


def test_after_a_lock_hold_swaps_the_held_piece_back_in_at_spawn():
    game = game_with(Tetromino.T, Tetromino.S, Tetromino.Z)
    game.hold()
    game.hard_drop()
    assert game.can_hold
    game.rotate_clockwise()
    game.move_left()
    assert game.hold()
    assert game.held is Tetromino.Z
    assert game.active == ActivePiece.spawn(Tetromino.T, 10)


def test_the_game_is_over_when_a_new_piece_cannot_spawn():
    board = Board()
    board.lock({Position(1, 4)}, Tetromino.I)
    game = game_with(Tetromino.T, board=board)
    assert game.is_over


def test_the_game_is_over_when_a_piece_locks_entirely_above_the_visible_board():
    board = Board()
    board.lock({Position(row, 4) for row in range(2, 22)}, Tetromino.I)
    game = game_with(Tetromino.O, board=board)
    game.hard_drop()
    assert game.is_over


def test_a_finished_game_ignores_every_command():
    board = Board()
    board.lock({Position(1, 4)}, Tetromino.I)
    game = game_with(Tetromino.T, board=board)
    before = (game.active, game.score, game.locked_cells())
    assert not game.move_left()
    assert not game.rotate_clockwise()
    assert not game.soft_drop()
    assert not game.hold()
    game.hard_drop()
    game.advance(10_000)
    assert (game.active, game.score, game.locked_cells()) == before
