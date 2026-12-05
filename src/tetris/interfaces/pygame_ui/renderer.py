import pygame as pg

from tetris.application.play_session import GameView, SessionView
from tetris.domain.tetromino import Tetromino
from tetris.interfaces.pygame_ui import colors
from tetris.interfaces.pygame_ui.layout import Layout, Rect, layouts_for
from tetris.interfaces.pygame_ui.menu import Menu


class Renderer:
    """Draws the menu and one or two boards onto a pygame surface."""

    def __init__(self, surface: pg.Surface) -> None:
        if not pg.font.get_init():
            pg.font.init()
        self._surface = surface
        self._font = pg.font.Font(None, 30)
        self._small_font = pg.font.Font(None, 24)
        self._big_font = pg.font.Font(None, 64)

    # --- menu ------------------------------------------------------------

    def draw_menu(self, menu: Menu) -> None:
        self._surface.fill(colors.BACKGROUND)
        width = self._surface.get_width()
        self._centered(self._big_font, "TETRIS", (width // 2, 150), colors.TEXT)
        for i, (label, value, selected) in enumerate(menu.rows()):
            y = 280 + i * 60
            color = colors.HIGHLIGHT if selected else colors.TEXT
            marker = ">" if selected else " "
            self._text(f"{marker} {label}", (width // 2 - 320, y), color)
            self._text(f"<  {value}  >" if selected else value, (width // 2 - 20, y), color)
        if menu.message:
            self._centered(self._font, menu.message, (width // 2, 620), colors.WARNING)
        hint = "Up/Down choose   Left/Right change   Enter start   Esc quit"
        self._centered(self._small_font, hint, (width // 2, 700), colors.DISABLED)

    # --- game ------------------------------------------------------------

    def draw(self, view: SessionView) -> None:
        self._surface.fill(colors.BACKGROUND)
        for board, layout in zip(view.boards, layouts_for(len(view.boards))):
            self._draw_board(board, layout, view)
        hint = "P pause   R restart   Esc menu"
        width, height = self._surface.get_size()
        self._centered(self._small_font, f"{view.ruleset.upper()} RULES   {hint}",
                       (width // 2, height - 40), colors.DISABLED)

    def _draw_board(self, board: GameView, layout: Layout, view: SessionView) -> None:
        self._draw_grid(layout)
        color = colors.BLOCK_COLORS[board.active_tetromino]
        for row, col in board.ghost - board.active:
            if row >= 0:
                pg.draw.rect(self._surface, color, layout.cell_rect(row, col), 2)
        for (row, col), block in board.locked.items():
            self._block(layout.cell_rect(row, col), colors.BLOCK_COLORS[block])
        if not board.is_over:
            for row, col in board.active:
                if row >= 0:
                    self._block(layout.cell_rect(row, col), color)
        if board.pending_garbage:
            pg.draw.rect(self._surface, colors.WARNING,
                         layout.garbage_meter_rect(board.pending_garbage))
        self._text(board.title, layout.title_origin, colors.TEXT)
        self._draw_hold(board, layout)
        self._draw_queue(board, layout)
        self._draw_stats(board, layout)
        self._draw_clear_text(board, layout)
        if view.result:
            title = "WINNER" if board.is_winner else (
                "TOPPED OUT" if board.is_over and len(view.boards) > 1 else view.result)
            if len(view.boards) == 1 or board.is_over or board.is_winner:
                self._overlay(layout, title, "R to play again")
        elif view.is_paused:
            self._overlay(layout, "PAUSED", "P to resume")

    def _draw_grid(self, layout: Layout) -> None:
        for row in range(layout.rows):
            for col in range(layout.columns):
                pg.draw.rect(self._surface, colors.GRID_LINE, layout.cell_rect(row, col), 1)
        pg.draw.rect(self._surface, colors.OUTLINE, layout.board_rect, 1)
        x, y, w, _ = layout.board_rect
        pg.draw.line(self._surface, colors.GRID_LINE, (x, y), (x + w - 1, y))  # open top

    def _block(self, rect: Rect, color: colors.Color) -> None:
        pg.draw.rect(self._surface, color, rect)
        pg.draw.rect(self._surface, colors.BACKGROUND, rect, 1)

    def _draw_hold(self, board: GameView, layout: Layout) -> None:
        self._box(layout.hold_rect, "HOLD")
        if board.held:
            color = colors.BLOCK_COLORS[board.held] if board.can_hold else colors.DISABLED
            self._preview(Tetromino(board.held), layout, layout.hold_slot, color)

    def _draw_queue(self, board: GameView, layout: Layout) -> None:
        self._box(layout.queue_rect, "NEXT")
        for name, slot in zip(board.next_pieces, layout.queue_slots(len(board.next_pieces))):
            self._preview(Tetromino(name), layout, slot, colors.BLOCK_COLORS[name])

    def _draw_stats(self, board: GameView, layout: Layout) -> None:
        x, y = layout.stats_origin
        app = board.attack_sent / board.pieces if board.pieces else 0.0
        stats = (("SCORE", board.points), ("LINES", board.lines), ("LEVEL", board.level),
                 ("ATTACK", board.attack_sent), ("APP", f"{app:.2f}"))
        for i, (label, value) in enumerate(stats):
            self._text(label, (x, y + i * 62), colors.DISABLED)
            self._text(str(value), (x, y + i * 62 + 24), colors.TEXT)

    def _draw_clear_text(self, board: GameView, layout: Layout) -> None:
        parts = [board.last_clear]
        if board.back_to_back >= 1:
            parts.append(f"B2B x{board.back_to_back}")
        if board.combo >= 1:
            parts.append(f"COMBO {board.combo}")
        text = "   ".join(part for part in parts if part)
        if text:
            self._text(text, layout.clear_text_origin, colors.HIGHLIGHT)

    def _box(self, rect: Rect, title: str) -> None:
        pg.draw.rect(self._surface, colors.OUTLINE, rect, 1)
        self._text(title, (rect[0] + 10, rect[1] + 8), colors.TEXT)

    def _preview(self, tetromino: Tetromino, layout: Layout, slot: Rect,
                 color: colors.Color) -> None:
        for rect in layout.preview_cell_rects(tetromino, slot):
            self._block(rect, color)

    def _text(self, text: str, position: tuple[int, int], color: colors.Color) -> None:
        self._surface.blit(self._font.render(text, True, color), position)

    def _centered(self, font: pg.font.Font, text: str, center: tuple[int, int],
                  color: colors.Color) -> None:
        image = font.render(text, True, color)
        self._surface.blit(image, image.get_rect(center=center))

    def _overlay(self, layout: Layout, title: str, hint: str) -> None:
        x, y, w, h = layout.board_rect
        shade = pg.Surface((w, h), pg.SRCALPHA)
        shade.fill((0, 0, 0, 180))
        self._surface.blit(shade, (x, y))
        self._centered(self._big_font, title, (x + w // 2, y + h // 2 - 30), colors.TEXT)
        self._centered(self._font, hint, (x + w // 2, y + h // 2 + 25), colors.TEXT)
