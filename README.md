# Shadow Hunt

A 2D top-down stealth survival game with an AI-controlled hunter, built for the CSE440 Artificial Intelligence course at North South University.

![Screenshot](docs/Screenshot 2026-12-15 162457.png)
![Screenshot](docs/Screenshot 2026-12-15 162513.png)
Collect three keys, avoid the hunters, and escape through the gate. The hunters don't just follow you: they see, hear, remember, and decide.

## Play

**Windows (no Python needed):** download `ShadowHunt.zip` from the [Releases](../../releases) page, unzip it, and run `ShadowHunt.exe`. Windows may show a SmartScreen warning because the app is unsigned: click *More info* → *Run anyway*.

**From source (any OS):**

git clone https://github.com/samiul602/shadow-hunt.git
cd shadow-hunt
pip install -r requirements.txt
python main.py

Python 3.11 is recommended.

## Controls

| Key | Action |
|---|---|
| WASD / arrow keys | Move |
| Shift | Sprint (uses stamina, makes noise) |
| E | Hide in a bush / come out |
| Left-click | Throw a stone to distract the hunters |
| Tab | Switch which hunter the AI panel shows |
| F1 | Show / hide the debug overlay |
| R | Restart after winning or being caught |

## The AI

- **A\* search** (f(n) = g(n) + h(n), octile heuristic, 8-direction movement) for patrolling, chasing, investigating and returning.
- **Perception:** vision range and field of view, line of sight with Bresenham's algorithm, hearing with sound intensity, and memory of the player's last known position.
- **Finite state machine:** Patrol, Alert, Chase, Search, Return.
- **Utility-based decision making:** every frame the hunter scores Chase, Investigate, Search and Patrol from visibility, distance, sound, memory and suspicion, and picks the highest.
- **AI activity panel** (right side) shows the state, the reasoning, and the live utility scores.
- All tuning values are in `config.json`. Gameplay events are logged to `logs/` and `analyze_logs.py` turns them into evaluation numbers.

## Project structure

main.py game loop
config.json all tuning values
game/ world, player, rendering, sprites (Pygame)
ai/ A*, perception, utility, hunter FSM (no Pygame)
maps/ forest.txt
assets/ Kenney sprite sheets


## Credits

- Graphics: Kenney [Tiny Town](https://kenney.nl/assets/tiny-town) and [Tiny Dungeon](https://kenney.nl/assets/tiny-dungeon) (CC0).