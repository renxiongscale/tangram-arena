"""Score legal silhouettes with vision judges, as in the paper.
  rubric : each legal silhouette alone, rubric prompt -> features (0/1/2 each), proportion, aesthetics, overall (1-10)
  accept : per task, all agents' legal silhouettes together, anonymised and shuffled (two shuffles, seeds 1 and 2);
           the judge marks which are acceptable pictures of the concept and ranks those.
Usage: python eval/judge.py {rubric|accept} --judge-name NAME --model MODEL_ID [--results results] [--tasks tasks.jsonl]
The paper used three judges (Gemini 4 Neon, Claude Fable 5.2, GPT-6.3 Astra) and averages them."""
import argparse, glob, json, os, random, re, string, sys
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from llm import chat, image_part
P = lambda f: open(os.path.join(HERE, "..", "prompts", f)).read()
ap = argparse.ArgumentParser(); ap.add_argument("mode", choices=["rubric", "accept"]); ap.add_argument("--judge-name", required=True)
ap.add_argument("--model", required=True); ap.add_argument("--results", default="results"); ap.add_argument("--tasks", default="tasks.jsonl")
ap.add_argument("--out", default="scores"); ap.add_argument("--workers", type=int, default=8)
ap.add_argument("--reasoning-effort", default=None); a = ap.parse_args()
KW = {"reasoning_effort": a.reasoning_effort} if a.reasoning_effort else {}
T = {r["id"]: r for r in map(json.loads, open(a.tasks))}
def lastjson(txt):
    for s in reversed(re.findall(r"\{[\s\S]*\}", txt or "")):
        try: return json.loads(s)
        except Exception: pass  # noqa: BLE001
        j = s.rfind("{")
        while j >= 0:
            try: return json.loads(s[j:])
            except Exception: j = s.rfind("{", 0, j)  # noqa: BLE001
    return None
def ctx(t):
    r = T[t]; gl = f" ({r['gloss']})" if r.get("gloss") else ""
    return r["word"], gl, "\n".join(f"{i+1}. {f}" for i, f in enumerate(r["judge_features"]))
legal = {}
for det in glob.glob(os.path.join(a.results, "*", "*", "details.json")):
    agent, t = det.split(os.sep)[-3:-1]; png = os.path.join(os.path.dirname(det), "silhouette.png")
    if t in T and json.load(open(det)).get("valid") and os.path.exists(png): legal[(t, agent)] = png
agents = sorted({m for _, m in legal} | {p.split(os.sep)[-2] for p in glob.glob(os.path.join(a.results, "*", ""))})
def rubric(t, m):
    p = os.path.join(a.out, "rubric", f"{t}__{m}__{a.judge_name}.json")
    if os.path.exists(p): return
    w, gl, feats = ctx(t)
    msg = [{"role": "user", "content": [image_part(legal[(t, m)]), {"type": "text", "text": P("rubric.txt").format(word=w, gloss=gl, feats=feats)}]}]
    try: r = chat(a.model, msg, **KW)
    except Exception as e: r = "ERR " + str(e)  # noqa: BLE001
    j = lastjson(r) or {}
    os.makedirs(os.path.dirname(p), exist_ok=True)
    json.dump({"task": t, "agent": m, "judge": a.judge_name, "raw": r[-2000:], **{k: j.get(k) for k in ("features", "proportion", "aesthetics", "overall")}}, open(p, "w"), indent=1)
def accept(t, seed):
    p = os.path.join(a.out, "accept", f"{t}__{a.judge_name}__{seed}.json")
    if os.path.exists(p): return
    ms = sorted(m for m in agents if (t, m) in legal)
    if not ms: return
    random.Random(f"{t}|{seed}").shuffle(ms); lab = dict(zip(string.ascii_uppercase, ms))
    w, gl, feats = ctx(t); content = []
    for L, m in lab.items(): content += [{"type": "text", "text": f"Design {L}:"}, image_part(legal[(t, m)])]
    content.append({"type": "text", "text": P("accept_and_rank.txt").format(word=w, gloss=gl, n=len(ms), feats=feats)})
    try: r = chat(a.model, [{"role": "user", "content": content}], **KW)
    except Exception as e: r = "ERR " + str(e)  # noqa: BLE001
    j = lastjson(r) or {}; cl = lambda xs: [x.strip().replace("Design ", "") for x in xs or [] if isinstance(x, str)]
    acc, order = cl(j.get("acceptable")), cl(j.get("ranking")); ok = set(acc) <= set(lab) and sorted(order) == sorted(acc)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    json.dump({"task": t, "judge": a.judge_name, "seed": seed, "labels": lab, "acceptable": [lab[x] for x in acc] if ok else None,
               "ranking": [lab[x] for x in order] if ok else None, "raw": r[-2500:]}, open(p, "w"), indent=1)
jobs = [(t, m) for (t, m) in legal] if a.mode == "rubric" else [(t, s) for t in T for s in (1, 2)]
with ThreadPoolExecutor(a.workers) as ex: list(ex.map(lambda j: (rubric if a.mode == "rubric" else accept)(*j), jobs))
print(a.mode, a.judge_name, len(jobs), "jobs")
