"""Route analyzer: three different answers to "how do I get from A to B?".

  shortest_path       - fewest steps (Dijkstra with equal costs)
  safest_path         - Dijkstra where cells near hunters cost more (risk-weighted)
  longest_simple_path - longest route that never visits a cell twice (DFS + backtracking)

A "grid" is a list of strings or a 2D list; a cell is blocked if its char is '#'.
Cells are (x, y) = (column, row). Moves are 4-directional so all three routes are comparable.
No Pygame in here, same as the rest of ai/.
"""
import heapq
import math
import time

MOVES = ((1, 0), (-1, 0), (0, 1), (0, -1))


def _free(grid, x, y):
    return 0 <= y < len(grid) and 0 <= x < len(grid[0]) and grid[y][x] != "#"


def _neighbors(grid, x, y):
    return [(x + dx, y + dy) for dx, dy in MOVES if _free(grid, x + dx, y + dy)]


# ---------------------------------------------------------------- shortest / safest
def dijkstra(grid, start, goal, cell_cost=None):
    """Cheapest path start->goal. cell_cost(x, y) = cost of stepping INTO that cell (default 1).
    Returns the path as a list of cells, or None if there is no route."""
    cost_of = cell_cost or (lambda x, y: 1.0)
    best = {start: 0.0}
    came = {}
    heap = [(0.0, start)]
    while heap:
        g, cur = heapq.heappop(heap)
        if cur == goal:
            path = [cur]
            while cur in came:
                cur = came[cur]
                path.append(cur)
            return path[::-1]
        if g > best.get(cur, math.inf):
            continue
        for nxt in _neighbors(grid, *cur):
            ng = g + cost_of(*nxt)
            if ng < best.get(nxt, math.inf):
                best[nxt] = ng
                came[nxt] = cur
                heapq.heappush(heap, (ng, nxt))
    return None


def shortest_path(grid, start, goal):
    return dijkstra(grid, start, goal)


def risk_at(x, y, hunters, radius):
    """0..1 danger of a cell: 1 on a hunter, falling to 0 at `radius` cells away (nearest hunter counts)."""
    d = min((math.hypot(x - hx, y - hy) for hx, hy in hunters), default=math.inf)
    return max(0.0, 1.0 - d / radius)


def safest_path(grid, start, goal, hunters, radius=6.0, weight=8.0):
    """Like shortest_path, but a cell costs 1 + weight * risk. Higher weight = takes bigger detours."""
    return dijkstra(grid, start, goal, lambda x, y: 1.0 + weight * risk_at(x, y, hunters, radius))


def path_risk(path, hunters, radius=6.0):
    """Total danger collected along a path (sum of cell risks), for comparing routes."""
    return sum(risk_at(x, y, hunters, radius) for x, y in path)


# ---------------------------------------------------------------- longest simple path
def _reachable(grid, start, goal, visited):
    """Cells reachable from `start` through unvisited cells, and whether the goal is among them."""
    seen = {start}
    stack = [start]
    while stack:
        cx, cy = stack.pop()
        for nxt in _neighbors(grid, cx, cy):
            if nxt not in seen and nxt not in visited:
                seen.add(nxt)
                stack.append(nxt)
    return len(seen), goal in seen


def longest_simple_path(grid, start, goal, time_limit=1.0):
    """Longest route start->goal that never repeats a cell. This problem is NP-hard, so this is a
    depth-first search with backtracking and two prunings, stopped after `time_limit` seconds.
    Returns (path, complete). complete=True means the search finished, so the path is the true longest."""
    deadline = time.perf_counter() + time_limit
    best = shortest_path(grid, start, goal)          # a valid fallback so we always return something
    if best is None:
        return None, True
    best = list(best)
    path, visited = [start], {start}
    state = {"complete": True}

    def dfs(cur):
        nonlocal best
        if time.perf_counter() > deadline:
            state["complete"] = False
            return
        if cur == goal:
            if len(path) > len(best):
                best = list(path)
            return
        count, goal_ok = _reachable(grid, cur, goal, visited)
        if not goal_ok or len(path) + count - 1 <= len(best):     # cannot beat the best -> prune
            return
        options = [n for n in _neighbors(grid, *cur) if n not in visited]
        options.sort(key=lambda n: -(abs(n[0] - goal[0]) + abs(n[1] - goal[1])))   # wander away first
        for nxt in options:
            visited.add(nxt)
            path.append(nxt)
            dfs(nxt)
            path.pop()
            visited.discard(nxt)
            if not state["complete"]:
                return

    dfs(start)
    return best, state["complete"]