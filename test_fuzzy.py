"""Quick check of the fuzzy engine (no game needed).  Run:  python test_fuzzy.py"""
from ai import fuzzy, utility


def case(visible=False, proximity=0.0, sound=0.0, memory=0.0, recent=False, suspicion=0.0, pending=False):
    return dict(visible=visible, proximity=proximity, sound=sound, memory=memory,
                recent_contact=recent, suspicion=suspicion, pending_investigation=pending)


SCENARIOS = {
    "Calm patrol":               case(),
    "Faint footstep":            case(sound=0.15),
    "Moderate noise":            case(sound=0.40),
    "Loud sprint nearby":        case(sound=0.80),
    "Player seen, close":        case(visible=True, proximity=0.8, memory=1.0, recent=True, suspicion=1.0),
    "Player seen, far":          case(visible=True, proximity=0.1, memory=1.0, recent=True, suspicion=1.0),
    "Just lost sight":           case(memory=0.95, recent=True, suspicion=1.0),
    "Searching (fresh memory)":  case(memory=0.80, suspicion=0.8),
    "Searching (fading memory)": case(memory=0.40, suspicion=0.4),
    "Memory gone":               case(suspicion=0.3),
}

print(f"{'Scenario':<27}{'Utility':<14}{'Fuzzy':<14}fuzzy scores  chase/investigate/search/patrol")
for name, inp in SCENARIOS.items():
    u = utility.score_actions(inp, "PATROL")
    f = fuzzy.score_actions(inp, "PATROL")
    print(f"{name:<27}{utility.choose_action(u):<14}{utility.choose_action(f):<14}"
          f"{f['CHASE']:.2f} / {f['INVESTIGATE']:.2f} / {f['SEARCH']:.2f} / {f['PATROL']:.2f}")

print("\nRules that fire for 'Loud sprint nearby':")
_, trace = fuzzy.evaluate(SCENARIOS["Loud sprint nearby"])
for action, text, strength in trace["fired"]:
    print(f"  {strength:.2f}  {text}")