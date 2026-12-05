from dataclasses import dataclass

from tetris.domain.tetromino import Rotation, Tetromino

Rect = tuple[int, int, int, int]


@dataclass(frozen=True)
class Layout:
    """Screen geometry in pixels: board in the middle, hold on the left, queue on the right."""

    window_width: int = 1500
    window_height: int = 900
    center_x: int = 750
    cell_size: int = 30
    preview_cell_size: int = 20
    top: int = 100
    columns: int = 10
    rows: int = 20
    side_width: int = 150
    hold_height: int = 151
    queue_height: int = 391
    header_height: int = 30

    @property
    def board_left(self) -> int:
        return self.center_x - self.columns * self.cell_size // 2

    @property
    def board_rect(self) -> Rect:
        return (self.board_left, self.top, self.columns * self.cell_size, self.rows * self.cell_size)

    def cell_rect(self, row: int, col: int) -> Rect:
        return (
            self.board_left + col * self.cell_size,
            self.top + row * self.cell_size,
            self.cell_size,
            self.cell_size,
        )

    @property
    def hold_rect(self) -> Rect:
        return (self.board_left - self.side_width, self.top, self.side_width, self.hold_height)

    @property
    def hold_slot(self) -> Rect:
        x, y, w, h = self.hold_rect
        return (x, y + self.header_height, w, h - self.header_height)

    @property
    def stats_origin(self) -> tuple[int, int]:
        x, y, _, h = self.hold_rect
        return (x + 10, y + h + 30)

    @property
    def queue_rect(self) -> Rect:
        x = self.board_left + self.columns * self.cell_size
        return (x, self.top, self.side_width, self.queue_height)

    def queue_slots(self, count: int) -> list[Rect]:
        x, y, w, h = self.queue_rect
        slot_height = (h - self.header_height) // count
        first = y + self.header_height
        return [(x, first + i * slot_height, w, slot_height) for i in range(count)]

    def garbage_meter_rect(self, pending_rows: int) -> Rect:
        height = min(pending_rows, self.rows) * self.cell_size
        bottom = self.top + self.rows * self.cell_size
        return (self.board_left - 8, bottom - height, 8, height)

    @property
    def title_origin(self) -> tuple[int, int]:
        return (self.board_left, self.top - 40)

    @property
    def clear_text_origin(self) -> tuple[int, int]:
        return (self.board_left, self.top + self.rows * self.cell_size + 12)

    def preview_cell_rects(self, tetromino: Tetromino, slot: Rect) -> list[Rect]:
        cells = tetromino.cells(Rotation.SPAWN)
        size = self.preview_cell_size
        min_row, max_row = min(c.row for c in cells), max(c.row for c in cells)
        min_col, max_col = min(c.col for c in cells), max(c.col for c in cells)
        width = (max_col - min_col + 1) * size
        height = (max_row - min_row + 1) * size
        sx, sy, sw, sh = slot
        left = sx + (sw - width) // 2
        top = sy + (sh - height) // 2
        return [
            (left + (c.col - min_col) * size, top + (c.row - min_row) * size, size, size)
            for c in cells
        ]


def layouts_for(boards: int) -> list[Layout]:
    """One board in the middle, or two side by side."""
    if boards == 1:
        return [Layout()]
    width = Layout().window_width
    return [Layout(center_x=width * (2 * i + 1) // (2 * boards)) for i in range(boards)]
