Color = tuple[int, int, int]

BLOCK_COLORS: dict[str, Color] = {
    "I": (0, 240, 240),
    "O": (255, 255, 0),
    "T": (160, 0, 240),
    "S": (0, 240, 0),
    "Z": (240, 0, 0),
    "J": (0, 0, 240),
    "L": (240, 160, 0),
    "G": (110, 110, 110),
}
BACKGROUND: Color = (0, 0, 0)
GRID_LINE: Color = (40, 40, 40)
OUTLINE: Color = (200, 200, 200)
TEXT: Color = (230, 230, 230)
DISABLED: Color = (90, 90, 90)
HIGHLIGHT: Color = (255, 255, 0)
WARNING: Color = BLOCK_COLORS["Z"]
