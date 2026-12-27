"""Compare BFS, Dijkstra and A* on the game map.  Run:  python benchmark_pathfinding.py
For many random start/goal pairs it reports nodes expanded, path length and time per search.
All three use 4-directional moves with cost 1 per step, so path lengths must match (all are optimal)."""
import heapq
import random
import statistics
import time
from collections import deque
from pathlib import Path

MAP_FILE = Path(__file__).parent / "maps" / "forest.txt"
WALKABLE = set(".BSDKE")        # grass, bush, spawn, door, key, gate
PAIRS = 300                     # random start/goal pairs
SEED = 440                      # fixed seed -> the same pairs every run


def load_grid():
    rows = []
    for line in MAP_FILE.read_text(encoding="utf-8").splitlines():
        line = line.strip().replace(" ", "")
        if line:
            rows.append(line)
    return rows


def neighbors(grid, cell):
    x, y = cell
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        nx, ny = x + dx, y + dy
        if 0 <= ny < len(grid) and 0 <= nx < len(grid[0]) and grid[ny][nx] in WALKABLE:
            yield (nx, ny)


def bfs(grid, start, goal):
    """Explores in rings of equal distance. Returns (path length in steps, nodes expanded)."""
    dist, queue, expanded = {start: 0}, deque([start]), 0
    while queue:
        cur = queue.popleft()
        expanded += 1
        if cur == goal:
            return dist[cur], expanded
        for nxt in neighbors(grid, cur):
            if nxt not in dist:
                dist[nxt] = dist[cur] + 1
                queue.append(nxt)
    return None, expanded


def dijkstra(grid, start, goal):
    """Always expands the cheapest known cell (same cost for every step here)."""
    best, heap, expanded = {start: 0}, [(0, start)], 0
    while heap:
        g, cur = heapq.heappop(heap)
        if g > best[cur]:
            continue
        expanded += 1
        if cur == goal:
            return g, expanded
        for nxt in neighbors(grid, cur):
            if g + 1 < best.get(nxt, 1e9):
                best[nxt] = g + 1
                heapq.heappush(heap, (g + 1, nxt))
    return None, expanded


def astar(grid, start, goal):
    """Like Dijkstra, but orders cells by f = g + h with the Manhattan distance as heuristic h."""
    h = lambda c: abs(c[0] - goal[0]) + abs(c[1] - goal[1])
    best, heap, expanded = {start: 0}, [(h(start), 0, start)], 0
    while heap:
        _, g, cur = heapq.heappop(heap)
        if g > best[cur]:
            continue
        expanded += 1
        if cur == goal:
            return g, expanded
        for nxt in neighbors(grid, cur):
            if g + 1 < best.get(nxt, 1e9):
                best[nxt] = g + 1
                heapq.heappush(heap, (g + 1 + h(nxt), g + 1, nxt))
    return None, expanded


def main():
    grid = load_grid()
    cells = [(x, y) for y, row in enumerate(grid) for x, ch in enumerate(row) if ch in WALKABLE]
    rng = random.Random(SEED)
    pairs = [(rng.choice(cells), rng.choice(cells)) for _ in range(PAIRS)]
    algos = {"BFS": bfs, "Dijkstra": dijkstra, "A*": astar}

    results = {name: {"nodes": [], "ms": [], "len": []} for name in algos}
    for start, goal in pairs:
        lengths = set()
        for name, fn in algos.items():
            t = time.perf_counter()
            length, expanded = fn(grid, start, goal)
            results[name]["ms"].append((time.perf_counter() - t) * 1000)
            results[name]["nodes"].append(expanded)
            results[name]["len"].append(length)
            lengths.add(length)
        assert len(lengths) == 1, f"algorithms disagree on {start} -> {goal}: {lengths}"

    print(f"Map {len(grid[0])}x{len(grid)}, {len(cells)} walkable cells, {PAIRS} random start/goal pairs")
    print(f"All three found the same (optimal) length for every pair. Mean path length: "
          f"{statistics.mean(results['BFS']['len']):.1f} steps\n")
    print(f"{'Algorithm':<10}{'Nodes expanded':>16}{'Time (ms)':>12}")
    for name, r in results.items():
        print(f"{name:<10}{statistics.mean(r['nodes']):>16.1f}{statistics.mean(r['ms']):>12.3f}")
    saved = 1 - statistics.mean(results["A*"]["nodes"]) / statistics.mean(results["BFS"]["nodes"])
    print(f"\nA* expands {saved:.0%} fewer nodes than BFS on average.")


if __name__ == "__main__":
    main()