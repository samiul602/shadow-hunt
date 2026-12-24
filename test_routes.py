"""Check the route analyzer on a small test map.  Run:  python test_routes.py"""
from ai import routes

MAP = [
    "####################",
    "#..................#",
    "#.####.######.####.#",
    "#.#..........#...#.#",
    "#.#.########.#.#.#.#",
    "#...#......#...#...#",
    "#.###.####.#####.###",
    "#.....#..........#.#",
    "#.#####.########...#",
    "#..................#",
    "####################",
]
START, GOAL = (1, 1), (18, 9)
HUNTERS = [(10, 3), (9, 9)]


def show(name, path):
    print(f"{name:<9} {len(path) - 1:>3} steps   danger {routes.path_risk(path, HUNTERS):5.2f}")


def draw(path, label):
    rows = [list(r) for r in MAP]
    for x, y in path[1:-1]:
        rows[y][x] = "o"
    for hx, hy in HUNTERS:
        rows[hy][hx] = "H"
    rows[START[1]][START[0]], rows[GOAL[1]][GOAL[0]] = "S", "G"
    print(f"\n{label}")
    print("\n".join("".join(r) for r in rows))


short = routes.shortest_path(MAP, START, GOAL)
safe = routes.safest_path(MAP, START, GOAL, HUNTERS)
long_, complete = routes.longest_simple_path(MAP, START, GOAL, time_limit=1.0)

show("Shortest", short)
show("Safest", safe)
show("Longest", long_)
print("longest search finished completely:", complete)
for p, label in ((short, "SHORTEST"), (safe, "SAFEST"), (long_, "LONGEST")):
    draw(p, label)