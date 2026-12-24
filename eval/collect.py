"""Gather one agent's Harbor results into results/<agent>/<task>/ (details.json, answer.json, silhouette.png).
Usage: python eval/collect.py --jobs <harbor jobs dir> --agent <name> [--out results]"""
import argparse, glob, json, os, shutil
ap = argparse.ArgumentParser(); ap.add_argument("--jobs", required=True); ap.add_argument("--agent", required=True)
ap.add_argument("--out", default="results"); a = ap.parse_args()
n = 0
for det in glob.glob(os.path.join(a.jobs, "**", "verifier", "details.json"), recursive=True):
    trial = os.path.dirname(os.path.dirname(det))
    cfg = os.path.join(trial, "config.json")
    task = None
    if os.path.exists(cfg):
        c = json.load(open(cfg)); task = os.path.basename(((c.get("task") or {}).get("path") or "").rstrip("/")) or None
    task = task or os.path.basename(trial).rsplit("__", 1)[0]
    d = os.path.join(a.out, a.agent, task); os.makedirs(d, exist_ok=True)
    for f in ("details.json", "answer.json", "silhouette.png", "pieces.png"):
        p = os.path.join(os.path.dirname(det), f)
        if os.path.exists(p): shutil.copy(p, d)
    n += 1
print("collected", n, "trials for", a.agent)
