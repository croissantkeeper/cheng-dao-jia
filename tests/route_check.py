"""Second, separately written search for tests/route.test.mjs: repeat over every train until nothing improves, one change at a time."""
import json, random, sys
D = json.load(open("subway.json")); line = [v[0] for v in D["ld"]]
X = {int(s): {(v[i], v[i + 1]): v[i + 2] for i in range(0, len(v), 3)} for s, v in D["transfers"].items()}
def trips(day):
    v = D["trains"][day]
    return [(D["profiles"][p][0], [(q, s + o) for q, o in zip(D["profiles"][p][1::2], D["profiles"][p][2::2])]) for p, s in zip(v[::2], v[1::2])]
def solve(T, a, t0):
    """Lowest arrival + 5 minutes per change, allowing up to 4 changes"""
    score = {}; prev = {}
    for r in range(5):
        best = {}; moved = True
        while moved:
            moved = False
            for l, x in T:
                on = False
                if x[-1][1] < t0: continue
                for s, t in x:
                    if on and t < best.get(s, {}).get(l, 1e9): best.setdefault(s, {})[l] = t; moved = True
                    if not on:
                        on = (r == 0 and s == a and t >= t0) or any(u <= t for f, u in best.get(s, {}).items() if line[f] == line[l]) \
                             or any(u + X.get(s, {}).get((f, l), 1e9) <= t for f, u in prev.get(s, {}).items() if line[f] != line[l])
        for s, v in best.items(): score[s] = min(score.get(s, 1e9), min(v.values()) + 5 * r)
        prev = best
    return score
part, parts = int(sys.argv[1]), int(sys.argv[2]); r = random.Random(part); out = []
for k in range(8):
    day = k % 3; a = r.randrange(len(D["stations"])); t0 = r.choice([350, 480, 540, 720, 1080, 1110, 1290, 1350]) + r.randrange(20)
    R = solve(trips(day), a, t0); out.append([day, a, t0, [R.get(b, -1) if b != a else -2 for b in range(len(D["stations"]))]])
import os; os.makedirs("tests/out", exist_ok=True)
json.dump(out, open(f"tests/out/check{part}.json", "w"))
