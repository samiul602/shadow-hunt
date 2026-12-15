import pygame
from pathlib import Path
from config import CFG
from game.world import TILE

ASSETS = Path(__file__).resolve().parent.parent / "assets"
TOWN_SHEET = ASSETS / "kenney_tiny-town" / "Tilemap" / "tilemap_packed.png"
DUNGEON_SHEET = ASSETS / "kenney_tiny-dungeon" / "Tilemap" / "tilemap_packed.png"
SRC = 16          # tile size inside the Kenney sheets
SHEET_COLS = 12   # both sheets are 12 tiles wide


def _make_rock():
    """The packs have no plain rock, so draw a small boulder in a matching style."""
    s = pygame.Surface((16, 16), pygame.SRCALPHA)
    pygame.draw.ellipse(s, (52, 34, 48), (1, 4, 14, 11))      # dark outline
    pygame.draw.ellipse(s, (110, 110, 125), (2, 5, 12, 9))    # shadow side
    pygame.draw.ellipse(s, (150, 152, 165), (3, 5, 9, 6))     # body
    pygame.draw.ellipse(s, (190, 192, 205), (4, 6, 4, 2))     # highlight
    return s


class Sprites:
    """Loads and scales every image the game uses. Create it after the display exists."""

    def __init__(self):
        self.town = pygame.image.load(str(TOWN_SHEET)).convert_alpha()
        self.dungeon = pygame.image.load(str(DUNGEON_SHEET)).convert_alpha()
        T = CFG["tiles"]

        self.grass = [self._cut(self.town, i) for i in T["grass"]]
        self.trees = [self._cut(self.town, i) for i in T["tree"]]
        self.bush = self._cut(self.town, T["bush"])
        self.roof = [self._cut(self.town, i) for i in T["roof"]]     # left, middle, right
        self.wall = [self._cut(self.town, i) for i in T["wall"]]
        self.floor = self._cut(self.town, T["floor"])
        self.door = self._cut(self.town, T["door"])
        self.gate_closed = self._cut(self.town, T["gate_closed"])
        self.gate_open = self._cut(self.town, T["gate_open"])
        self.key = self._cut(self.town, T["key"])
        self.rock = pygame.transform.scale(_make_rock(), (TILE, TILE))

        # characters: [facing right, facing left]
        player = self._cut(self.dungeon, T["player"])
        self.player = [player, pygame.transform.flip(player, True, False)]
        self.hunters = []
        for i in T["hunters"]:
            img = self._cut(self.dungeon, i)
            self.hunters.append([img, pygame.transform.flip(img, True, False)])

    @staticmethod
    def _cut(sheet, index):
        col, row = index % SHEET_COLS, index // SHEET_COLS
        rect = pygame.Rect(col * SRC, row * SRC, SRC, SRC)
        return pygame.transform.scale(sheet.subsurface(rect), (TILE, TILE))

    def draw_tile(self, screen, world, c, r):
        ch = world.grid[r][c]
        pos = (c * TILE, r * TILE)
        left = world.tile_at(c - 1, r)
        right = world.tile_at(c + 1, r)
        above = world.tile_at(c, r - 1)

        if ch == "C":                                   # cabin
            if above != "C":                            # top row = roof
                i = 0 if left != "C" else (2 if right != "C" else 1)
                screen.blit(self.roof[i], pos)
            else:                                       # lower rows = walls
                screen.blit(self.wall[(c + r) % len(self.wall)], pos)
        elif ch == "D":                                 # door sits on the cabin floor
            screen.blit(self.floor, pos)
            screen.blit(self.door, pos)
        elif ch == "." and left == "C" and right == "C":
            screen.blit(self.floor, pos)                # cabin interior (where key #1 lies)
        else:
            screen.blit(self.grass[(c * 31 + r * 17) % len(self.grass)], pos)
            if ch == "T":
                screen.blit(self.trees[(c * 7 + r * 13) % len(self.trees)], pos)
            elif ch == "R":
                screen.blit(self.rock, pos)
            elif ch == "B":
                screen.blit(self.bush, pos)
            elif ch == "E":
                screen.blit(self.gate_open if world.gate_open else self.gate_closed, pos)