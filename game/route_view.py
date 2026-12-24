"""Route overlay: computes shortest / safest / longest routes for the current game state and draws them.
Press F3 in the game to take a snapshot (the routes do not update while you move)."""
import pygame

from ai import routes
from game.world import TILE, WALKABLE

# draw order: biggest dot first, so all three routes stay visible where they overlap
STYLE = {
    "longest":  {"color": (255, 170, 60),  "radius": 8, "label": "Longest"},
    "safest":   {"color": (90, 230, 120),  "radius": 5, "label": "Safest"},
    "shortest": {"color": (80, 200, 255),  "radius": 3, "label": "Shortest"},
}
_font = None


def _cell(obj):
    """(col, row) of an object that has a pygame rect or pixel centre x, y."""
    if hasattr(obj, "rect"):
        cx, cy = obj.rect.center
    else:
        cx, cy = obj.x, obj.y
    return int(cx // TILE), int(cy // TILE)

def _route_grid(world):
    """World -> grid of '.' and '#' for ai.routes. The gate counts as walkable here: it is our goal."""
    return ["".join("." if world.tile_at(c, r) in WALKABLE or world.tile_at(c, r) == "E" else "#"
                    for c in range(world.cols)) for r in range(world.rows)]


def compute(world, player, hunters, longest_seconds=0.5):
    """Routes from the player to the gate. Returns None if the map has no gate or no route."""
    goal = next(((c, r) for r in range(world.rows) for c in range(world.cols)
                 if world.tile_at(c, r) == "E"), None)
    if goal is None:
        return None
    grid, start = _route_grid(world), _cell(player)
    danger_cells = [_cell(h) for h in hunters]

    paths = {"shortest": routes.shortest_path(grid, start, goal),
             "safest": routes.safest_path(grid, start, goal, danger_cells)}
    if paths["shortest"] is None:
        return None
    paths["longest"], complete = routes.longest_simple_path(grid, start, goal, time_limit=longest_seconds)

    lines = []
    for name in ("shortest", "safest", "longest"):
        p = paths[name]
        note = "" if name != "longest" or complete else " (best in time limit)"
        lines.append((name, f"{STYLE[name]['label']}: {len(p) - 1} steps, danger {routes.path_risk(p, danger_cells):.1f}{note}"))
    return {"paths": paths, "lines": lines}


def draw(screen, overlay):
    """Draw the dots for each route and a small legend in the top-left corner."""
    global _font
    if not overlay:
        return
    if _font is None:
        _font = pygame.font.SysFont(None, 22)
    for name in ("longest", "safest", "shortest"):
        st = STYLE[name]
        for c, r in overlay["paths"][name]:
            pygame.draw.circle(screen, st["color"], (c * TILE + TILE // 2, r * TILE + TILE // 2), st["radius"])
    pygame.draw.rect(screen, (20, 20, 20), (6, 6, 330, 12 + 22 * len(overlay["lines"])))
    for i, (name, text) in enumerate(overlay["lines"]):
        screen.blit(_font.render(text, True, STYLE[name]["color"]), (12, 12 + 22 * i))