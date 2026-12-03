import pygame as pg

from tetris.application.game_session import GameView
from tetris.domain.tetromino import Tetromino
from tetris.interfaces.pygame_ui import colors
from tetris.interfaces.pygame_ui.layout import Layout, Rect


class Renderer:
    """Draws a GameView onto a pygame surface."""

    def __init__(self, surface: pg.Surface, layout: Layout) -> None:
        if not pg.font.get_init():
            pg.font.init()
        self._surface = surface
        self._layout = layout
        self._font = pg.font.Font(None, 30)
        self._big_font = pg.font.Font(None, 64)

    def draw(self, view: GameView) -> None:
        self._surface.fill(colors.BACKGROUND)
        self._draw_board_grid()
        for row, col in view.ghost - view.active:
            if row >= 0:
                self._cell(row, col, colors.TETROMINO_COLORS[view.active_tetromino], outline=True)
        for (row, col), tetromino in view.locked.items():
            self._cell(row, col, colors.TETROMINO_COLORS[tetromino])
        if not view.is_over:
            for row, col in view.active:
                if row >= 0:
                    self._cell(row, col, colors.TETROMINO_COLORS[view.active_tetromino])
        self._draw_hold(view)
        self._draw_queue(view)
        self._draw_stats(view)
        if view.is_over:
            self._overlay("GAME OVER", "R to play again")
        elif view.is_paused:
            self._overlay("PAUSED", "P to resume")

    def _draw_board_grid(self) -> None:
        layout = self._layout
        for row in range(layout.rows):
            for col in range(layout.columns):
                pg.draw.rect(self._surface, colors.GRID_LINE, layout.cell_rect(row, col), 1)
        pg.draw.rect(self._surface, colors.OUTLINE, layout.board_rect, 1)
        x, y, w, _ = layout.board_rect
        pg.draw.line(self._surface, colors.GRID_LINE, (x, y), (x + w - 1, y))  # open top

    def _cell(self, row: int, col: int, color: colors.Color, outline: bool = False) -> None:
        rect = self._layout.cell_rect(row, col)
        if outline:
            pg.draw.rect(self._surface, color, rect, 2)
        else:
            self._block(rect, color)

    def _block(self, rect: Rect, color: colors.Color) -> None:
        pg.draw.rect(self._surface, color, rect)
        pg.draw.rect(self._surface, colors.BACKGROUND, rect, 1)

    def _draw_hold(self, view: GameView) -> None:
        self._box(self._layout.hold_rect, "HOLD")
        if view.held:
            color = colors.TETROMINO_COLORS[view.held] if view.can_hold else colors.DISABLED
            self._preview(Tetromino(view.held), self._layout.hold_slot, color)

    def _draw_queue(self, view: GameView) -> None:
        self._box(self._layout.queue_rect, "NEXT")
        for name, slot in zip(view.next_pieces, self._layout.queue_slots(len(view.next_pieces))):
            self._preview(Tetromino(name), slot, colors.TETROMINO_COLORS[name])

    def _draw_stats(self, view: GameView) -> None:
        x, y = self._layout.stats_origin
        for i, (label, value) in enumerate(
            (("SCORE", view.points), ("LINES", view.lines), ("LEVEL", view.level))
        ):
            self._text(label, (x, y + i * 70), colors.DISABLED)
            self._text(str(value), (x, y + i * 70 + 26), colors.TEXT)

    def _box(self, rect: Rect, title: str) -> None:
        pg.draw.rect(self._surface, colors.OUTLINE, rect, 1)
        self._text(title, (rect[0] + 10, rect[1] + 8), colors.TEXT)

    def _preview(self, tetromino: Tetromino, slot: Rect, color: colors.Color) -> None:
        for rect in self._layout.preview_cell_rects(tetromino, slot):
            self._block(rect, color)

    def _text(self, text: str, position: tuple[int, int], color: colors.Color) -> None:
        self._surface.blit(self._font.render(text, True, color), position)

    def _overlay(self, title: str, hint: str) -> None:
        x, y, w, h = self._layout.board_rect
        shade = pg.Surface((w, h), pg.SRCALPHA)
        shade.fill((0, 0, 0, 180))
        self._surface.blit(shade, (x, y))
        for font, text, dy in ((self._big_font, title, -30), (self._font, hint, 25)):
            image = font.render(text, True, colors.TEXT)
            self._surface.blit(image, image.get_rect(center=(x + w // 2, y + h // 2 + dy)))
