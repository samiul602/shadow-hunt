"""Fuzzy-logic decision making (Mamdani inference), a drop-in alternative to ai/utility.py.

Pipeline:  crisp inputs -> fuzzification -> IF-THEN rules (min = AND, max = OR)
           -> clip each rule's output set, combine with max -> centroid defuzzification
The result is one score (0..1) per action, same format as utility.score_actions().
"""
from ai import utility
from config import CFG

CHASE, INVESTIGATE, SEARCH, PATROL = utility.CHASE, utility.INVESTIGATE, utility.SEARCH, utility.PATROL
COMMIT_BONUS = CFG["utility"]["commit_bonus"]   # same "stay with the current action" bonus as utility


# ---------------------------------------------------------------- membership functions
def trap(x, a, b, c, d):
    """Trapezoid: 0 below a, rises to 1 at b, stays 1 until c, falls to 0 at d (a==b or c==d gives a shoulder)."""
    if x < a or x > d:
        return 0.0
    if x < b:
        return (x - a) / (b - a)
    if x <= c:
        return 1.0
    return (d - x) / (d - c)


def tri(x, a, b, c):
    return trap(x, a, b, b, c)


# three sets over 0..1 shared by all four inputs (names differ per variable)
def _low(x):  return trap(x, 0.0, 0.0, 0.15, 0.45)
def _mid(x):  return tri(x, 0.20, 0.50, 0.80)
def _high(x): return trap(x, 0.55, 0.85, 1.0, 1.0)


INPUT_SETS = {                                   # variable -> {set name: membership function}
    "proximity":  {"Far": _low,   "Medium": _mid,    "Near": _high},
    "sound":      {"Quiet": _low, "Moderate": _mid,  "Loud": _high},
    "memory":     {"Stale": _low, "Fading": _mid,    "Fresh": _high},
    "suspicion":  {"Low": _low,   "Medium": _mid,    "High": _high},
}

# output sets over the score axis 0..1
OUTPUT_SETS = {
    "Low":      lambda x: trap(x, 0.00, 0.00, 0.05, 0.20),
    "Slight":   lambda x: tri(x, 0.10, 0.20, 0.30),
    "Mild":     lambda x: tri(x, 0.15, 0.30, 0.45),
    "Medium":   lambda x: tri(x, 0.35, 0.50, 0.65),
    "High":     lambda x: tri(x, 0.55, 0.70, 0.85),
    "VeryHigh": lambda x: trap(x, 0.80, 0.92, 1.00, 1.00),
}


# ---------------------------------------------------------------- rule base
# (action, readable text, strength function of the fuzzified inputs m, output set)
def _rules():
    AND, OR, NOT = min, max, (lambda v: 1.0 - v)
    return [
        # ---- CHASE
        (CHASE, "IF visible AND proximity is Near THEN chase is VeryHigh",
         lambda m: AND(m["visible"], m["proximity"]["Near"]), "VeryHigh"),
        (CHASE, "IF visible AND proximity is Medium THEN chase is High",
         lambda m: AND(m["visible"], m["proximity"]["Medium"]), "High"),
        (CHASE, "IF visible AND proximity is Far THEN chase is High",
         lambda m: AND(m["visible"], m["proximity"]["Far"]), "High"),
        (CHASE, "IF just lost sight (recent contact) THEN chase is High",
         lambda m: AND(m["recent"], NOT(m["visible"])), "High"),
        (CHASE, "IF not visible AND no recent contact THEN chase is Low",
         lambda m: AND(NOT(m["visible"]), NOT(m["recent"])), "Low"),
        # ---- INVESTIGATE (a noise)
        (INVESTIGATE, "IF noise heard AND sound is Loud THEN investigate is High",
         lambda m: AND(m["heard"], m["sound"]["Loud"]), "High"),
        (INVESTIGATE, "IF noise heard AND sound is Moderate THEN investigate is Medium",
         lambda m: AND(m["heard"], m["sound"]["Moderate"]), "Medium"),
        (INVESTIGATE, "IF noise heard AND sound is Quiet THEN investigate is Low",
         lambda m: AND(m["heard"], m["sound"]["Quiet"]), "Low"),
        (INVESTIGATE, "IF sound is Moderate AND suspicion is High THEN investigate is High",
         lambda m: AND(m["heard"], m["sound"]["Moderate"], m["suspicion"]["High"]), "High"),
        (INVESTIGATE, "IF already checking a noise spot THEN investigate is Medium",
         lambda m: m["pending"], "Medium"),
        (INVESTIGATE, "IF player visible THEN investigate is Low",
         lambda m: m["visible"], "Low"),
        # ---- SEARCH (memory of where the player was)
        (SEARCH, "IF memory is Fresh AND suspicion is High THEN search is High",
         lambda m: AND(m["memory"]["Fresh"], m["suspicion"]["High"]), "High"),
        (SEARCH, "IF memory is Fresh AND suspicion is Medium THEN search is Medium",
         lambda m: AND(m["memory"]["Fresh"], m["suspicion"]["Medium"]), "Medium"),
        (SEARCH, "IF memory is Fresh AND suspicion is Low THEN search is Mild",
         lambda m: AND(m["memory"]["Fresh"], m["suspicion"]["Low"]), "Mild"),
        (SEARCH, "IF memory is Fading AND suspicion is High THEN search is Medium",
         lambda m: AND(m["memory"]["Fading"], m["suspicion"]["High"]), "Medium"),
        (SEARCH, "IF memory is Fading AND suspicion is not High THEN search is Low",
         lambda m: AND(m["memory"]["Fading"], NOT(m["suspicion"]["High"])), "Low"),
        (SEARCH, "IF memory is Stale THEN search is Low",
         lambda m: m["memory"]["Stale"], "Low"),
        (SEARCH, "IF player visible THEN search is Low",
         lambda m: m["visible"], "Low"),
        # ---- PATROL (the calm default)
        (PATROL, "IF suspicion is Low THEN patrol is Mild",
         lambda m: m["suspicion"]["Low"], "Mild"),
        (PATROL, "IF suspicion is Medium THEN patrol is Mild",
         lambda m: m["suspicion"]["Medium"], "Mild"),
        (PATROL, "IF suspicion is High THEN patrol is Slight",
         lambda m: m["suspicion"]["High"], "Slight"),
    ]


RULES = _rules()
_XS = [i / 100 for i in range(101)]               # sample points for defuzzification


# ---------------------------------------------------------------- inference
def fuzzify(inp):
    """Crisp inputs -> membership degrees. Yes/no facts stay 0 or 1."""
    m = {name: {label: f(inp[name]) for label, f in sets.items()} for name, sets in INPUT_SETS.items()}
    m["visible"] = 1.0 if inp["visible"] else 0.0
    m["recent"] = 1.0 if inp["recent_contact"] else 0.0
    m["pending"] = 1.0 if inp["pending_investigation"] else 0.0
    m["heard"] = 1.0 if inp["sound"] > 0 else 0.0
    return m


def defuzzify(clipped):
    """Centroid of the combined (max) output sets. clipped = [(output set name, strength), ...]."""
    area = moment = 0.0
    for x in _XS:
        mu = max(min(s, OUTPUT_SETS[name](x)) for name, s in clipped)
        area += mu
        moment += x * mu
    return moment / area if area > 0 else 0.0


def evaluate(inp):
    """Returns (raw scores per action, trace). trace has the memberships and every rule that fired."""
    m = fuzzify(inp)
    per_action = {CHASE: [], INVESTIGATE: [], SEARCH: [], PATROL: []}
    fired = []
    for action, text, strength_fn, out in RULES:
        s = strength_fn(m)
        if s > 0:
            per_action[action].append((out, s))
            fired.append((action, text, s))
    raw = {a: (defuzzify(c) if c else 0.0) for a, c in per_action.items()}
    return raw, {"memberships": m, "fired": fired}


def score_actions(inp, current_action):
    """Same signature as utility.score_actions. PATROL comes first, so a tie goes to the safe default."""
    raw, _ = evaluate(inp)
    scores = {PATROL: raw[PATROL], CHASE: raw[CHASE], INVESTIGATE: raw[INVESTIGATE], SEARCH: raw[SEARCH]}
    scores[current_action] += COMMIT_BONUS
    return scores

def top_rules(inp, n=3):
    """The n strongest fired rules, skipping the 'is Low' background ones. Returns [(strength, text), ...]."""
    _, trace = evaluate(inp)
    shown = [(s, t) for _, t, s in trace["fired"] if not t.endswith("is Low")]
    shown.sort(key=lambda x: -x[0])
    return shown[:n]