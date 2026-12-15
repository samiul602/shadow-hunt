import csv
import math
from datetime import datetime
from pathlib import Path

FIELDS = ["round", "t", "event", "hunter", "detail", "hunter_state", "distance",
          "suspicion", "u_chase", "u_investigate", "u_search", "u_patrol",
          "hidden", "sprinting", "player_x", "player_y"]


class EventLogger:
    """Writes one CSV row per game event so runs can be analysed afterwards."""

    def __init__(self):
        folder = Path(__file__).parent / "logs"
        folder.mkdir(exist_ok=True)
        name = datetime.now().strftime("session_%Y%m%d_%H%M%S.csv")
        self.file = open(folder / name, "w", newline="", encoding="utf-8")
        self.writer = csv.DictWriter(self.file, fieldnames=FIELDS)
        self.writer.writeheader()
        self.t = 0.0      # game time in seconds (only counts while the game is running)
        self.round = 1    # every restart (R) starts a new round

    def tick(self, dt):
        self.t += dt

    def new_round(self):
        self.round += 1
        self.t = 0.0

    def log(self, event, player, detail="", hunter=None, hunter_id=""):
        row = {
            "round": self.round, "t": round(self.t, 2), "event": event,
            "hunter": hunter_id, "detail": detail,
            "hidden": int(player.hidden), "sprinting": int(player.sprinting),
            "player_x": round(player.pos.x), "player_y": round(player.pos.y),
        }
        if hunter is not None:
            s = hunter.scores
            row.update({
                "hunter_state": hunter.state,
                "distance": round(math.hypot(hunter.x - player.pos.x, hunter.y - player.pos.y)),
                "suspicion": round(hunter.suspicion, 2),
                "u_chase": round(s["CHASE"], 2),
                "u_investigate": round(s["INVESTIGATE"], 2),
                "u_search": round(s["SEARCH"], 2),
                "u_patrol": round(s["PATROL"], 2),
            })
        self.writer.writerow(row)
        self.file.flush()   # written immediately, nothing is lost if the game crashes

    def close(self):
        self.file.close()