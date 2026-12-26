"""Pack Beijing Subway timetables (Mick235711/Beijing-Subway-Tools, MIT) into subway.json.

Usage: python src/build_subway.py path/to/Beijing-Subway-Tools   (only its data files are read)
"""
import math, collections, copy, json, sys
from pathlib import Path
import pyjson5

SRC = Path(sys.argv[1]) / "data/beijing"; ROOT = Path(__file__).resolve().parents[1]
WEEK = ["2026-12-28", "2026-12-29", "2026-12-30", "2026-12-31", "2027-01-01", "2027-01-02", "2027-01-03"]  # Monday to Sunday; holidays ignored
hm = lambda s: int(s.split(":")[0]) * 60 + int(s.split(":")[1])

def deltas(a):
    for x in a:
        if isinstance(x, list):
            for _ in range(x[0]): yield from deltas(x[1])
        else: yield x

def own(spec, base):
    """{departure minute: tuple of route names} for the trains written out in this entry"""
    ts = []
    for s in spec.get("schedule", []):
        if "trains" in s: ts += map(hm, s["trains"])
        else:
            t = hm(s["first_train"]); ts.append(t)
            for d in deltas(s["delta"]): t += d; ts.append(t)
    ts = sorted(set(ts)); plan = {t: [] for t in ts}
    for f in spec.get("filters", []):
        if "trains" in f: pick = [hm(x) for x in f["trains"]]
        elif not ts: pick = []
        else:
            lo = hm(f["first_train"]) if "first_train" in f else ts[0]; hi = hm(f["until"]) if "until" in f else 10**6
            c = [t for t in ts if t >= lo][:: f.get("skip_trains", 0) + 1]
            pick = c[: f["count"]] if "count" in f else [t for t in c if t <= hi]
        for t in pick:
            if t in plan: plan[t].append(f["plan"])
            else: warn["filter time not in schedule"] += 1
    return {t: tuple(sorted(p)) or (base,) for t, p in plan.items()}

def shift(src, ref):
    o, ex = ref.get("offset", 0), set(ref.get("exclude", []))
    return {t + o: p for t, p in src.items() if not ex & set(p)}

warn = collections.Counter(); META = {"aliases", "icon", "reversed", "end_circle", "end_circle_split_dist", "end_circle_start"}

class Line:
    def __init__(s, d):
        s.d, s.name = d, d["name"]; s.names = [x["name"] for x in d["stations"]] if "stations" in d else d["station_names"]
        s.dirs = list(d["train_routes"]); s.memo = {}; s.routes = {}; s.base = {}
        for k, v in d["train_routes"].items():
            order = s.names[::-1] if v.get("reversed") else s.names
            rs = {n: r for n, r in v.items() if n not in META}; s.base[k] = next(iter(rs)); s.routes[k] = {}
            for n, r in rs.items():
                st = r.get("stations")
                if st is None:
                    a = order.index(r["starts_with"]) if "starts_with" in r else 0
                    b = len(order) - 1 - order[::-1].index(r["ends_with"]) if "ends_with" in r else len(order) - 1
                    st = order[a:b + 1]
                sk = set(r.get("skip", []))
                if "real_start" in r: sk |= set(st[: st.index(r["real_start"])])
                if "real_end" in r: sk |= set(st[st.index(r["real_end"]) + 1:])
                s.routes[k][n] = (st, sk, r.get("loop", d.get("loop", False)) and st[-1] == order[-1], r.get("stopping_times", {}))
    def raw(s, *k):
        x = s.d["timetable"]
        for i in k: x = (x or {}).get(i)
        return x
    def table(s, st, di, g):
        """Departures for a station, direction and date group, following derive_from at each level"""
        key = (st, di, g)
        if key in s.memo: return s.memo[key]
        out = {}; S = s.raw(st) or {}; D = S.get(di) or {}; G = D.get(g) or {}
        if "derive_from" in S:
            r = S["derive_from"]; out |= shift(s.table(r.get("name", st), di, g), r)
        if "derive_from" in D:
            r = D["derive_from"]; out |= shift(s.table(r.get("station", st), r.get("name", di), g), r)
        if "derive_from" in G:
            r = G["derive_from"]; out |= shift(s.table(r.get("station", st), r.get("direction", di), r.get("name", g)), r)
        out |= own(G, s.base[di]); s.memo[key] = out; return out
    def group(s, i):
        for n, g in s.d["date_groups"].items():
            if "dates" in g:
                if WEEK[i] in g["dates"]: return n
        for n, g in s.d["date_groups"].items():
            if "dates" not in g and i + 1 in g.get("weekday", range(1, 8)) and g.get("from", "") <= WEEK[i] <= g.get("until", "9"): return n
        raise ValueError((s.name, i))
    def trains(s, di, g):
        """Join departures into trains. Trains of one kind never overtake each other, so equal counts join in order.
        Where the source labels the same train differently along the way, those kinds are pooled and matched by time."""
        by = collections.defaultdict(lambda: collections.defaultdict(list))
        for st in s.names:
            for t, p in s.table(st, di, g).items(): by[p][st].append(t)
        out, pool, kinds = [], collections.defaultdict(list), s.routes[di]
        for p, at in by.items():
            rs = [kinds[n] for n in p]; seq = [x for x in max((r[0] for r in rs), key=len) if all(x in r[0] for r in rs)]
            skip = set().union(*(r[1] for r in rs)); stop = {k: v for r in rs for k, v in r[3].items()}
            timed = [x for x in seq if x in at]; loop = all(r[2] for r in rs)
            if len({len(at[x]) for x in timed}) == 1 and timed[-1] == seq[-1] and timed[0] == seq[0]:
                for ts in zip(*(sorted(at[x]) for x in timed)):
                    if any(y <= x - 1 or y - x > 45 for x, y in zip(ts, ts[1:])): warn["odd leg"] += 1
                    out.append(([[a, t - stop.get(a, 0), t] for a, t in zip(timed, ts) if a not in skip], loop))
            else:
                for x in at: pool[x] += [(t, x in skip) for t in at[x]]
        if pool:
            order = max((r[0] for r in kinds.values()), key=len); full = s.d.get("loop", False); live = []; prev = None
            for st in [x for x in order if x in pool]:
                q = sorted(pool[st]); on = sorted((x for x in live if x[-1][0] == prev), key=lambda x: x[-1][1]); prev = st
                typ = collections.Counter(b[0] - x[-1][1] for x in on for b in q if 0 < b[0] - x[-1][1] <= 9)
                typ = typ.most_common(1)[0][0] if typ else 0; n, m = len(on), len(q); C = [[4 * (n - i + m - j) for j in range(m + 1)] for i in range(n + 1)]
                fit = lambda i, j: abs(q[j][0] - on[i][-1][1] - typ) if 0 < q[j][0] - on[i][-1][1] <= typ + 7 else 99
                for i in range(n - 1, -1, -1):
                    for j in range(m - 1, -1, -1): C[i][j] = min(C[i + 1][j] + 4, C[i][j + 1] + 4, C[i + 1][j + 1] + fit(i, j))
                i = j = 0
                while j < m:
                    if i < n and C[i][j] == C[i + 1][j + 1] + fit(i, j): on[i].append([st, *q[j]]); i += 1; j += 1
                    elif i < n and C[i][j] == C[i + 1][j] + 4: ends[s.name, di, on[i][-1][0]] += 1; i += 1
                    else: starts[s.name, di, st] += 1; live.append([[st, *q[j]]]); j += 1
                for x in on[i:]: ends[s.name, di, x[-1][0]] += 1
            for x in live:
                y = [[a, t, t] for a, t, sk in x if not sk]
                if len(y) > 1: out.append((y, full and x[-1][0] == order[-1]))
                else: warn["one-stop train dropped"] += 1
        return out

starts, ends = collections.Counter(), collections.Counter()
lines = [Line(pyjson5.decode(f.read_text())) for f in sorted(SRC.glob("*.json5")) if "train_routes" in f.read_text()]
meta = pyjson5.decode((SRC / "metadata.json5").read_text())
lines = [l for l in lines if l.name != "首都机场线"]  # runs a loop between terminals; left out of this version
ld = {(l.name, d): i for i, (l, d) in enumerate((l, d) for l in lines for d in l.dirs)}

def walk(r):
    """Minutes to change trains at an ordinary pace. The source times assume the best door and a fast walk, so use its distance and steps."""
    d, s = r["distance"], r["stairs"]
    if s == 0 and d <= 20: return 1  # across the platform
    return max(math.ceil((40 + d) / 66 + s / 80 + 1), math.ceil(r["minutes"]))  # 40 m along the platform, 66 m/min, 80 steps/min, 1 min of crowding

def transfers():
    """station -> {(from line+direction, to line+direction): whole minutes}, without the time-limited shortcuts"""
    out = {}
    for st, rows in meta["transfers"].items():
        m = {}
        for rev in (False, True):  # an explicit time always beats one implied by the opposite direction
            for r in rows:
                if "apply_time" in r: continue
                F = [i for (n, d), i in ld.items() if n == r["from"] and r.get("from_direction", d) == d]
                T = [i for (n, d), i in ld.items() if n == r["to"] and r.get("to_direction", d) == d]
                for f in F:
                    for t in T: m.setdefault((t, f) if rev else (f, t), walk(r))
        out[st] = m
    return out

def places(names):
    """Station positions from Overture (OpenStreetMap), as local kilometres; gaps are filled along the line"""
    import pyarrow.parquet as pq
    t = pq.read_table(ROOT / "data/raw/bj/stations_raw.parquet").to_pandas(); pos = collections.defaultdict(list)
    for c in ("stop_position", "platform", "railway_station", "subway_station"):  # later classes win
        got = collections.defaultdict(list)
        for n, b in zip(t.names[t["class"] == c], t.bbox[t["class"] == c]):
            if n and n["primary"]: got[n["primary"].split("(")[0].split("（")[0].removesuffix("地铁站").removesuffix("站")].append((b["xmin"], b["ymin"]))
        for k, v in got.items(): pos[k] = v
    xy = {}
    for n in names:
        v = pos.get(n.split("(")[0].split("（")[0].removesuffix("站"))
        if v: x, y = (sorted(q[i] for q in v)[len(v) // 2] for i in (0, 1)); xy[n] = [round((x - 116.4) * 85.2, 2), round((y - 39.9) * 111, 2)]
    for l in lines:
        for i, n in enumerate(l.names):
            near = [xy[l.names[j]] for j in (i - 1, i + 1) if 0 <= j < len(l.names) and l.names[j] in xy]
            if n not in xy and near: xy[n] = [round(sum(q[k] for q in near) / len(near), 2) for k in (0, 1)]
        for a, b, s in zip(l.names, l.names[1:], l.d["stations"][1:]):
            far = ((xy[a][0] - xy[b][0]) ** 2 + (xy[a][1] - xy[b][1]) ** 2) ** .5
            if far > s["dist"] / 1000 * 1.05 + .4: print("check position:", l.name, a, b, round(far, 1), "km straight,", s["dist"], "m of track")
    return xy

def weather():
    import pandas as pd
    d = pd.read_csv(ROOT / "data/raw/bj/ghcnh.psv", sep="|", usecols=["DATE", "temperature"], low_memory=False).dropna()
    d.index = pd.to_datetime(d.DATE) + pd.Timedelta(hours=8); h = d.temperature.resample("1h").mean()
    w = h.groupby([h.index.date, h.index.hour]).mean().unstack(); w = w[w.notna().sum(axis=1) >= 20].interpolate(axis=1, limit_direction="both")
    hot = w.loc[:, 9:20].mean(axis=1).idxmax()  # hottest on average from 09:00 to 20:00
    jul = w[[x.month == 7 for x in w.index]]
    return {"hot_date": str(hot), "hot": w.loc[hot].round(1).tolist(), "july": jul.median().round(1).tolist(), "months": [w[[x.month == m for x in w.index]].median().round().astype(int).tolist() for m in range(1, 13)]}

if __name__ == "__main__":
    from pypinyin import lazy_pinyin
    names = list(dict.fromkeys(n for l in lines for n in l.names)); ix = {n: i for i, n in enumerate(names)}
    prof, days, raw = {}, [], []
    for i in (0, 5, 6):
        tr = []
        for l in lines:
            for d in l.dirs:
                for x, loop in l.trains(d, l.group(i)):
                    x = [(ix[a], t) for a, _, t in x]
                    if loop: x.append((ix[max((r[0] for r in l.routes[d].values()), key=len)[0]], x[-1][1] + l.d["loop_last_segment"]))
                    key = (ld[l.name, d], tuple(v for a, t in x for v in (a, t - x[0][1]))); tr.append([prof.setdefault(key, len(prof)), x[0][1]])
        raw.append(sorted(tr, key=lambda v: (v[0], v[1])))
    days = [0, 1, 1 if raw[2] == raw[1] else 2]
    X = transfers(); need = {n: {l.name for l in lines if n in l.names} for n in names}
    print("interchanges without times:", [n for n, v in need.items() if len(v) > 1 and any((ld[a, d], ld[b, e]) not in X.get(n, {}) for a in v for b in v if a != b for d in (z for y, z in ld if y == a) for e in (z for y, z in ld if y == b))])
    xy = places(names); print("no position:", [n for n in names if n not in xy])
    out = {"source": "Mick235711/Beijing-Subway-Tools 782734c (2026-12-24), MIT", "stations": [[n, "".join(lazy_pinyin(n)), "".join(p[0] for p in lazy_pinyin(n)), *xy.get(n, [None, None])] for n in names],
           "lines": [[l.name, l.d.get("color", "#888"), [ix[n] for n in l.names], int(l.d.get("loop", False))] for l in lines], "ld": [[next(i for i, l in enumerate(lines) if l.name == n), d] for n, d in ld],
           "profiles": [[k, *v] for k, v in prof], "days": days, "trains": [[v for t in r for v in t] for r in (raw if days[2] == 2 else raw[:2])],
           "transfers": {ix[n]: [v for (f, t), q in m.items() for v in (f, t, q)] for n, m in X.items() if n in ix}, "weather": weather()}
    p = ROOT / "subway.json"; p.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")))
    print(len(names), "stations", len(lines), "lines", len(prof), "profiles", [len(r) for r in raw], days, p.stat().st_size, dict(warn), out["weather"])
