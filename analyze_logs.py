"""Turns the CSV logs in logs/ into the numbers for the report.   Run:  python analyze_logs.py"""
import csv
from collections import defaultdict
from pathlib import Path
from config import CFG

LOGS = Path(__file__).parent / "logs"
STATES = ["PATROL", "ALERT", "CHASE", "SEARCH", "RETURN"]
N_HUNTERS = len(CFG["hunters"])


def load_rounds():
    """Returns [(file name, round number, rows)] for every round in every session file."""
    rounds = []
    for path in sorted(LOGS.glob("session_*.csv")):
        by_round = defaultdict(list)
        with open(path, newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                by_round[int(row["round"])].append(row)
        for num in sorted(by_round):
            rounds.append((path.name, num, by_round[num]))
    return rounds


def transition(row):
    """'PATROL->CHASE: Player visible'  ->  ('PATROL', 'CHASE')"""
    frm, to = row["detail"].split(":")[0].split("->")
    return frm.strip(), to.strip()


def analyse(rows):
    duration = max(float(x["t"]) for x in rows)
    out = {"duration": duration, "outcome": "QUIT", "end_t": None, "first_chase": None,
           "time_to_end": None, "chases": 0, "lost_player": 0,
           "search_found": 0, "search_gave_up": 0, "alert_found": 0, "alert_gave_up": 0,
           "hides": 0, "stones": 0, "keys": 0}
    time_in = {s: 0.0 for s in STATES}
    last = {}    # hunter id -> (current state, time it entered it)

    for x in rows:
        t, ev = float(x["t"]), x["event"]
        if ev == "STATE":
            h = x["hunter"]
            frm, to = transition(x)
            prev_state, since = last.get(h, ("PATROL", 0.0))
            time_in[prev_state] += t - since
            last[h] = (to, t)
            if to == "CHASE":
                out["chases"] += 1
                if out["first_chase"] is None:
                    out["first_chase"] = t
            if frm == "CHASE" and to == "SEARCH":
                out["lost_player"] += 1
            if frm == "SEARCH" and to == "CHASE":
                out["search_found"] += 1
            if frm == "SEARCH" and to == "RETURN":
                out["search_gave_up"] += 1
            if frm == "ALERT" and to == "CHASE":
                out["alert_found"] += 1
            if frm == "ALERT" and to == "RETURN":
                out["alert_gave_up"] += 1
        elif ev == "HIDE":
            out["hides"] += 1
        elif ev == "STONE":
            out["stones"] += 1
        elif ev == "KEY":
            out["keys"] = max(out["keys"], int(x["detail"].split("/")[0]))
        elif ev in ("WIN", "CAUGHT") and out["outcome"] == "QUIT":
            out["outcome"], out["end_t"] = ev, t

    # close each hunter's last state at the end of the round
    for state, since in last.values():
        time_in[state] += duration - since
    # hunters that never changed state were patrolling the whole round
    for h in range(1, N_HUNTERS + 1):
        if str(h) not in last:
            time_in["PATROL"] += duration

    if out["first_chase"] is not None and out["end_t"] is not None:
        out["time_to_end"] = out["end_t"] - out["first_chase"]
    out["time_in"] = time_in
    return out


def mean(values):
    vals = [v for v in values if v is not None]
    return sum(vals) / len(vals) if vals else None


def fmt(v, digits=1):
    return "-" if v is None else f"{v:.{digits}f}"


def pct(a, b):
    return f"{100 * a / b:.0f}% ({a}/{b})" if b else "n/a"


def main():
    results = []
    for name, num, rows in load_rounds():
        r = analyse(rows)
        if r["duration"] < 1:       # ignore rounds opened and left immediately
            continue
        r["session"], r["round"] = name, num
        results.append(r)

    if not results:
        print("No usable rounds in logs/. Play a game first (close the window properly).")
        return

    header = ["session", "round", "outcome", "duration", "first_chase", "chase_to_end",
              "chases", "lost_player", "search_found", "search_gave_up",
              "alert_found", "alert_gave_up", "hides", "stones", "keys"]
    table = [[r["session"], r["round"], r["outcome"], fmt(r["duration"]), fmt(r["first_chase"]),
              fmt(r["time_to_end"]), r["chases"], r["lost_player"], r["search_found"],
              r["search_gave_up"], r["alert_found"], r["alert_gave_up"], r["hides"],
              r["stones"], r["keys"]] for r in results]

    print("\n=== PER ROUND ===")
    print(f"{'session':<28}{'rnd':>4} {'outcome':<8}{'dur(s)':>8}{'1st chase':>10}"
          f"{'chase>end':>10}{'chases':>7}{'lost':>6}{'found':>6}{'gave up':>8}")
    for r in results:
        print(f"{r['session']:<28}{r['round']:>4} {r['outcome']:<8}{fmt(r['duration']):>8}"
              f"{fmt(r['first_chase']):>10}{fmt(r['time_to_end']):>10}{r['chases']:>7}"
              f"{r['lost_player']:>6}{r['search_found']:>6}{r['search_gave_up']:>8}")

    n = len(results)
    wins = sum(r["outcome"] == "WIN" for r in results)
    caught = sum(r["outcome"] == "CAUGHT" for r in results)
    sf = sum(r["search_found"] for r in results)
    sg = sum(r["search_gave_up"] for r in results)
    af = sum(r["alert_found"] for r in results)
    ag = sum(r["alert_gave_up"] for r in results)
    total_time = sum(sum(r["time_in"].values()) for r in results)

    print("\n=== SUMMARY ===")
    print(f"Rounds analysed:              {n}  (win {wins}, caught {caught}, quit {n - wins - caught})")
    print(f"Escape (win) rate:            {pct(wins, n)}")
    print(f"Avg time to first detection:  {fmt(mean(r['first_chase'] for r in results))} s")
    print(f"Avg first detection -> caught:{fmt(mean(r['time_to_end'] for r in results if r['outcome'] == 'CAUGHT')):>6} s")
    print(f"Avg first detection -> win:   {fmt(mean(r['time_to_end'] for r in results if r['outcome'] == 'WIN'))} s")
    print(f"Times hunter lost the player: {sum(r['lost_player'] for r in results)}  (Chase -> Search)")
    print(f"Search success rate:          {pct(sf, sf + sg)}  (found the player again vs gave up)")
    print(f"Noise investigation success:  {pct(af, af + ag)}  (Alert led to a chase vs gave up)")
    print(f"Hides used: {sum(r['hides'] for r in results)}   Stones thrown: {sum(r['stones'] for r in results)}")
    print("Share of hunter time per state: " + ", ".join(
        f"{s} {100 * sum(r['time_in'][s] for r in results) / total_time:.0f}%" for s in STATES))

    with open(LOGS / "summary_rounds.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(table)
    print(f"\nSaved per-round table to {LOGS / 'summary_rounds.csv'}")


if __name__ == "__main__":
    main()