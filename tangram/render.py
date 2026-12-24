"""Renderers: black silhouette for judges, coloured labelled view for debugging/feedback."""
from __future__ import annotations

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon

COLORS = {"L1": "#e15759", "L2": "#4e79a7", "M": "#59a14f", "S1": "#f28e2b",
          "S2": "#edc948", "SQ": "#b07aa1", "P": "#76b7b2"}


def _frame(polys, ax, pad=0.08):
    xs = [x for p in polys.values() for x, _ in p]
    ys = [y for p in polys.values() for _, y in p]
    cx, cy = (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2
    half = max(max(xs) - min(xs), max(ys) - min(ys)) / 2 * (1 + pad) + 1e-9
    ax.set_xlim(cx - half, cx + half)
    ax.set_ylim(cy - half, cy + half)
    ax.set_aspect("equal")


def silhouette(polys, path, size=512):
    """White background, solid black union, scaled to fill and centred. No seams, no colours."""
    fig = plt.figure(figsize=(size / 100, size / 100), dpi=100)
    ax = fig.add_axes([0, 0, 1, 1])
    for p in polys.values():
        # thin same-colour edge closes hairline gaps between touching pieces
        ax.add_patch(Polygon(p, closed=True, facecolor="black", edgecolor="black", linewidth=0.8, antialiased=True))
    _frame(polys, ax, pad=0.15)
    ax.axis("off")
    fig.savefig(path, facecolor="white")
    plt.close(fig)


def debug(polys, path, title="", labels=True, size=700):
    fig = plt.figure(figsize=(size / 100, size / 100), dpi=100)
    ax = fig.add_axes([0.05, 0.05, 0.9, 0.88])
    for pid, p in polys.items():
        ax.add_patch(Polygon(p, closed=True, facecolor=COLORS.get(pid, "grey"), edgecolor="black", linewidth=1.2, alpha=0.85))
        cx = sum(x for x, _ in p) / len(p)
        cy = sum(y for _, y in p) / len(p)
        ax.text(cx, cy, pid, ha="center", va="center", fontsize=11, weight="bold")
        if labels:
            for k, (x, y) in enumerate(p):
                ax.text(x + (cx - x) * 0.18, y + (cy - y) * 0.18, str(k), fontsize=7, color="black",
                        ha="center", va="center")
    _frame(polys, ax, pad=0.1)
    ax.grid(True, linewidth=0.3, alpha=0.5)
    ax.set_title(title, fontsize=10)
    fig.savefig(path, facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    import sys
    from .check import check
    if len(sys.argv) < 3:
        sys.exit("usage: python3 -m tangram.render ANSWER.json OUT_PREFIX  (writes OUT_PREFIX_silhouette.png and OUT_PREFIX_pieces.png)")
    txt = open(sys.argv[1]).read()
    r = check(txt, classic=False)
    if r.get("polys") is None:
        # still draw what parses, so a broken layout can be inspected
        from .check import extract_answer, eval_coord
        ans = extract_answer(txt)
        polys = {p["id"]: [(eval_coord(x), eval_coord(y)) for x, y in p["vertices"]] for p in ans["pieces"]}
    else:
        polys = r["polys"]
    silhouette(polys, sys.argv[2] + "_silhouette.png")
    debug(polys, sys.argv[2] + "_pieces.png", title=r["stage"])
    print("wrote", sys.argv[2] + "_silhouette.png", sys.argv[2] + "_pieces.png")
