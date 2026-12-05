from tetris.domain.tetromino import Tetromino
from tetris.interfaces.pygame_ui.layout import Layout, layouts_for


def test_the_board_is_centred_horizontally_below_the_top_offset():
    assert Layout().board_rect == (600, 100, 300, 600)


def test_cells_are_thirty_pixel_squares_from_the_board_corner():
    layout = Layout()
    assert layout.cell_rect(0, 0) == (600, 100, 30, 30)
    assert layout.cell_rect(19, 9) == (870, 670, 30, 30)


def test_hold_sits_left_of_the_board_and_the_queue_right_of_it():
    layout = Layout()
    assert layout.hold_rect == (450, 100, 150, 151)
    assert layout.queue_rect == (900, 100, 150, 391)


def test_two_boards_share_the_window_side_by_side():
    left, right = layouts_for(2)
    assert left.board_rect[0] == 225 and right.board_rect[0] == 975
    assert left.queue_rect[0] + left.queue_rect[2] < right.hold_rect[0]
    assert layouts_for(1) == [Layout()]


def test_the_garbage_meter_rises_from_the_bottom_left_of_the_board():
    x, y, w, h = Layout().garbage_meter_rect(3)
    assert (x + w, y + h, h) == (600, 700, 90)
    assert Layout().garbage_meter_rect(50)[3] == 600  # capped at the board height


def test_preview_pieces_are_centred_in_their_slot():
    rects = Layout().preview_cell_rects(Tetromino.O, (0, 0, 100, 60))
    xs = [x for x, _, _, _ in rects]
    ys = [y for _, y, _, _ in rects]
    assert (min(xs), max(xs) + 20) == (30, 70)
    assert (min(ys), max(ys) + 20) == (10, 50)


def test_the_queue_has_one_slot_per_next_piece_inside_its_box():
    layout = Layout()
    slots = layout.queue_slots(5)
    assert len(slots) == 5
    qx, qy, qw, qh = layout.queue_rect
    for x, y, w, h in slots:
        assert qx <= x and x + w <= qx + qw
        assert qy <= y and y + h <= qy + qh
