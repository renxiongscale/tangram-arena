"""Leaderboard from results/ and scores/: per agent, legal rate, acceptance and design score with 95% bootstrap CIs.
Design score: mean over judges of the rubric 'overall' (1-10) for a legal answer; an illegal or missing answer scores 0.
Identical silhouettes (IoU >= 0.97 after cropping and scaling to a common box) within a task share one rubric score
per judge: the group mean, so a judge's noise on duplicates does not separate agents.
Acceptance: per task, the share of (judge, shuffle) votes that mark the agent's answer acceptable; illegal/missing = 0.
Usage: python eval/aggregate.py [--results results] [--scores scores] [--tasks tasks.jsonl]"""
import argparse, glob, itertools, json, os, random, statistics as S
import numpy as np
from PIL import Image
ap = argparse.ArgumentParser(); ap.add_argument("--results", default="results"); ap.add_argument("--scores", default="scores")
ap.add_argument("--tasks", default="tasks.jsonl"); a = ap.parse_args()
T = [json.loads(l)["id"] for l in open(a.tasks)]
agents = sorted(os.path.basename(p.rstrip(os.sep)) for p in glob.glob(os.path.join(a.results, "*", "")))
valid = {}
for m in agents:
    for t in T:
        f = os.path.join(a.results, m, t, "details.json"); valid[(t, m)] = bool(os.path.exists(f) and json.load(open(f)).get("valid"))
rub = {}
for f in glob.glob(os.path.join(a.scores, "rubric", "*.json")):
    r = json.load(open(f))
    if isinstance(r.get("overall"), (int, float)): rub.setdefault((r["task"], r["agent"]), {})[r["judge"]] = r["overall"]
judges = sorted({j for d in rub.values() for j in d})
def sil(f):
    x = np.array(Image.open(f).convert("L")) < 128; ys, xs = np.nonzero(x)
    if not len(ys): return None
    return np.array(Image.fromarray(x[ys.min():ys.max() + 1, xs.min():xs.max() + 1]).resize((160, 160))) > 0
for t in T:
    Sx = {m: sil(os.path.join(a.results, m, t, "silhouette.png")) for m in agents if valid[(t, m)] and os.path.exists(os.path.join(a.results, m, t, "silhouette.png"))}
    Sx = {m: v for m, v in Sx.items() if v is not None}; par = {m: m for m in Sx}
    def find(x):
        while par[x] != x: x = par[x]
        return x
    for p_, q_ in itertools.combinations(sorted(Sx), 2):
        if (Sx[p_] & Sx[q_]).sum() / (Sx[p_] | Sx[q_]).sum() >= 0.97: par[find(p_)] = find(q_)
    groups = {}
    for m in Sx: groups.setdefault(find(m), []).append(m)
    for g in (g for g in groups.values() if len(g) > 1):
        for j in judges:
            v = [rub[(t, m)][j] for m in g if j in rub.get((t, m), {})]
            for m in g:
                if j in rub.get((t, m), {}): rub[(t, m)][j] = S.mean(v)
votes = {}
for f in glob.glob(os.path.join(a.scores, "accept", "*.json")):
    r = json.load(open(f))
    if r.get("acceptable") is None: continue
    for m in r["labels"].values(): votes.setdefault((r["task"], m), []).append(m in r["acceptable"])
def score(t, m): return S.mean(rub[(t, m)][j] for j in judges if j in rub.get((t, m), {})) if valid[(t, m)] and rub.get((t, m)) else 0.0
def acc(t, m): return S.mean(votes[(t, m)]) if valid[(t, m)] and votes.get((t, m)) else 0.0
def ci(f, m, n=2000):
    rng = random.Random(0); xs = [f(t, m) for t in T]; bs = sorted(S.mean(rng.choices(xs, k=len(xs))) for _ in range(n))
    return S.mean(xs), bs[int(.025 * n)], bs[int(.975 * n)]
rows = []
for m in agents:
    s, slo, shi = ci(score, m); c, clo, chi = ci(acc, m)
    rows.append((s, m, sum(valid[(t, m)] for t in T), c, clo, chi, slo, shi))
print(f"{'agent':24s} {'legal':>7s} {'accepted (95% CI)':>22s} {'design score (95% CI)':>24s}")
for s, m, lg, c, clo, chi, slo, shi in sorted(rows, reverse=True):
    print(f"{m:24s} {lg:4d}/{len(T):<3d} {100*c:6.1f}% ({100*clo:4.1f}-{100*chi:4.1f}) {s:8.2f} ({slo:.2f}-{shi:.2f})")
