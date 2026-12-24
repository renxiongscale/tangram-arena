"""Tangram geometry checker (stdlib only).

Piece set is the one that tiles a 4x4 square (total area 16):
  L1, L2  large right isosceles triangles, legs 2*sqrt2, hypotenuse 4, area 4
  M       medium right isosceles triangle, legs 2, hypotenuse 2*sqrt2, area 2
  S1, S2  small right isosceles triangles, legs sqrt2, hypotenuse 2, area 1
  SQ      square, side sqrt2, area 2
  P       parallelogram, sides 2 and sqrt2, angles 45/135, area 2 (may be flipped)

Answer format:
  {"pieces": [{"id": "L1", "vertices": [[x, y], ...]}, ...]}
Coordinates are numbers or strings such as "2+sqrt(2)/2".

check(answer) -> dict(valid: bool, errors: [...], stats: {...})
"""
from __future__ import annotations

import ast
import json
import math
import re

R2 = math.sqrt(2.0)
LEN_TOL = 0.02
ANG_TOL = 1.0  # degrees
OVERLAP_TOL = 0.01
TOUCH_TOL = 0.02

# canonical (side lengths in vertex order, interior angles in vertex order)
SPEC = {
    "L": ([4.0, 2 * R2, 2 * R2], [45.0, 45.0, 90.0]),
    "M": ([2.0, 2 * R2, 2.0], [90.0, 45.0, 45.0]),
    "S": ([2.0, R2, R2], [45.0, 45.0, 90.0]),
    "SQ": ([R2] * 4, [90.0] * 4),
    "P": ([2.0, R2, 2.0, R2], [45.0, 135.0, 45.0, 135.0]),
}
PIECE_TYPE = {"L1": "L", "L2": "L", "M": "M", "S1": "S", "S2": "S", "SQ": "SQ", "P": "P"}
IDS = list(PIECE_TYPE)


# ---------------------------------------------------------------- parsing
_ALLOWED = (ast.Expression, ast.BinOp, ast.UnaryOp, ast.Constant, ast.Call, ast.Name,
            ast.Add, ast.Sub, ast.Mult, ast.Div, ast.USub, ast.UAdd, ast.Pow, ast.Load)


_FUNCS = {"sqrt": math.sqrt, "sin": math.sin, "cos": math.cos, "tan": math.tan, "radians": math.radians}
_NAMES = {**_FUNCS, "pi": math.pi}


def eval_coord(v) -> float:
    if isinstance(v, bool):
        raise ValueError("boolean coordinate")
    if isinstance(v, (int, float)):
        x = float(v)
    elif isinstance(v, str):
        s = v.strip().replace("√", "sqrt").replace("^", "**")
        if len(s) > 160:
            raise ValueError("coordinate expression too long")
        tree = ast.parse(s, mode="eval")
        for node in ast.walk(tree):
            if not isinstance(node, _ALLOWED):
                raise ValueError(f"disallowed token in {v!r}")
            if isinstance(node, ast.Name) and node.id not in _NAMES:
                raise ValueError(f"unknown name {node.id!r}")
            if isinstance(node, ast.Call) and not (isinstance(node.func, ast.Name) and node.func.id in _FUNCS and len(node.args) == 1):
                raise ValueError("only sqrt/sin/cos/tan/radians(x) calls allowed")
        x = float(eval(compile(tree, "<c>", "eval"), {"__builtins__": {}}, dict(_NAMES)))
    else:
        raise ValueError(f"bad coordinate type {type(v).__name__}")
    if not math.isfinite(x) or abs(x) > 1e4:
        raise ValueError("coordinate not finite or too large")
    return x


def extract_answer(text: str):
    """Return the last JSON object in text that has a 'pieces' key."""
    text = text.strip()
    try:
        obj = json.loads(text)
        if isinstance(obj, dict) and "pieces" in obj:
            return obj
    except Exception:
        pass
    blocks = re.findall(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.S)
    for b in reversed(blocks):
        try:
            obj = json.loads(b)
            if isinstance(obj, dict) and "pieces" in obj:
                return obj
        except Exception:
            continue
    raise ValueError("no JSON object with a 'pieces' key found")


# ---------------------------------------------------------------- geometry
def area_signed(p):
    return 0.5 * sum(p[i][0] * p[(i + 1) % len(p)][1] - p[(i + 1) % len(p)][0] * p[i][1] for i in range(len(p)))


def ccw(p):
    return p if area_signed(p) > 0 else p[::-1]


def sides_angles(p):
    n = len(p)
    sides = [math.dist(p[i], p[(i + 1) % n]) for i in range(n)]
    angs = []
    for i in range(n):
        a, b, c = p[i - 1], p[i], p[(i + 1) % n]
        v1 = (a[0] - b[0], a[1] - b[1])
        v2 = (c[0] - b[0], c[1] - b[1])
        d = (v1[0] * v2[0] + v1[1] * v2[1]) / (math.hypot(*v1) * math.hypot(*v2) + 1e-12)
        angs.append(math.degrees(math.acos(max(-1, min(1, d)))))
    return sides, angs


def congruent(p, kind):
    """Sides/angles match spec up to cyclic shift and reversal (rotation + flip)."""
    exp_s, exp_a = SPEC[kind]
    n = len(exp_s)
    if len(p) != n:
        return False, f"has {len(p)} vertices, expected {n}"
    q = ccw(p)
    if abs(area_signed(q)) < 1e-6:
        return False, "degenerate polygon"
    s, a = sides_angles(q)
    # convexity: all interior angles < 180 and sum matches
    if abs(sum(a) - 180.0 * (n - 2)) > 0.5:
        return False, "not a simple convex polygon"
    # try all cyclic shifts of both vertex orders (covers rotation and flip)
    orders = [q, q[::-1]]
    for o in orders:
        ss, aa = sides_angles(o)
        for k in range(n):
            s2 = ss[k:] + ss[:k]
            a2 = aa[k:] + aa[:k]
            if all(abs(x - y) <= LEN_TOL for x, y in zip(s2, exp_s)) and all(abs(x - y) <= ANG_TOL for x, y in zip(a2, exp_a)):
                return True, ""
    return False, "side lengths " + ", ".join(f"{x:.3f}" for x in s) + " do not match"


def clip(subject, clipper):
    """Sutherland-Hodgman: subject clipped by convex CCW clipper."""
    out = subject
    n = len(clipper)
    for i in range(n):
        a, b = clipper[i], clipper[(i + 1) % n]
        inp, out = out, []
        if not inp:
            break

        def inside(p):
            return (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0]) >= -1e-12

        def inter(p, q):
            x1, y1, x2, y2 = p[0], p[1], q[0], q[1]
            x3, y3, x4, y4 = a[0], a[1], b[0], b[1]
            den = (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4)
            if abs(den) < 1e-15:
                return q
            t = ((x1 - x3) * (y3 - y4) - (y1 - y3) * (x3 - x4)) / den
            return (x1 + t * (x2 - x1), y1 + t * (y2 - y1))

        for j in range(len(inp)):
            cur, prev = inp[j], inp[j - 1]
            if inside(cur):
                if not inside(prev):
                    out.append(inter(prev, cur))
                out.append(cur)
            elif inside(prev):
                out.append(inter(prev, cur))
    return out


def overlap_area(p, q):
    c = clip(ccw(p), ccw(q))
    return abs(area_signed(c)) if len(c) >= 3 else 0.0


def seg_point_dist(p, a, b):
    ax, ay, bx, by = a[0], a[1], b[0], b[1]
    dx, dy = bx - ax, by - ay
    L2 = dx * dx + dy * dy
    t = 0.0 if L2 == 0 else max(0.0, min(1.0, ((p[0] - ax) * dx + (p[1] - ay) * dy) / L2))
    return math.hypot(p[0] - ax - t * dx, p[1] - ay - t * dy)


def shared_edge_len(p, q, tol=None):
    """Total collinear overlap length between edges of p and q."""
    tot = 0.0
    for i in range(len(p)):
        a, b = p[i], p[(i + 1) % len(p)]
        L = math.dist(a, b)
        ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
        for j in range(len(q)):
            c, d = q[j], q[(j + 1) % len(q)]
            # both endpoints of cd must lie on the line ab
            def off(pt):
                return abs((pt[0] - a[0]) * uy - (pt[1] - a[1]) * ux)
            if off(c) > (tol or TOUCH_TOL) or off(d) > (tol or TOUCH_TOL):
                continue
            t1 = (c[0] - a[0]) * ux + (c[1] - a[1]) * uy
            t2 = (d[0] - a[0]) * ux + (d[1] - a[1]) * uy
            lo, hi = max(0.0, min(t1, t2)), min(L, max(t1, t2))
            if hi - lo > 0:
                tot += hi - lo
    return tot


def boundary_dist(p, q):
    best = float("inf")
    for P, Q in ((p, q), (q, p)):
        for v in P:
            for j in range(len(Q)):
                best = min(best, seg_point_dist(v, Q[j], Q[(j + 1) % len(Q)]))
    return best


# ---------------------------------------------------------------- free-angle mode (tight tolerances)
# Distances in tangram units (large-triangle hypotenuse = 4). The renderer draws a figure about 8 units
# across at 512 px, so 1 px is about 0.016 units: every tolerance below is under a third of a pixel, so
# nothing it lets through can change the silhouette the judge sees.
FREE_SHAPE_TOL = 0.005   # max vertex distance after the best rigid (or mirrored) fit to the true piece
FREE_DEPTH_TOL = 0.005   # an overlap is ignored only if the shared region is thinner than this
FREE_TOUCH_TOL = 0.005   # pieces closer than this touch
CANON = {
    "L": [(0, 0), (4, 0), (2, 2)],
    "M": [(0, 0), (2, 0), (0, 2)],
    "S": [(0, 0), (2, 0), (1, 1)],
    "SQ": [(0, 0), (R2, 0), (R2, R2), (0, R2)],
    "P": [(0, 0), (2, 0), (3, 1), (1, 1)],
}


def _fit(src, dst):
    """Best rotation+translation taking src onto dst (same vertex order); returns max vertex residual."""
    n = len(src)
    cs = (sum(x for x, _ in src) / n, sum(y for _, y in src) / n)
    cd = (sum(x for x, _ in dst) / n, sum(y for _, y in dst) / n)
    a = b = 0.0
    for (x1, y1), (x2, y2) in zip(src, dst):
        x1 -= cs[0]; y1 -= cs[1]; x2 -= cd[0]; y2 -= cd[1]
        a += x1 * x2 + y1 * y2; b += x1 * y2 - y1 * x2
    t = math.atan2(b, a); c, s_ = math.cos(t), math.sin(t)
    return max(math.dist((c * (x - cs[0]) - s_ * (y - cs[1]) + cd[0], s_ * (x - cs[0]) + c * (y - cs[1]) + cd[1]), q)
               for (x, y), q in zip(src, dst))


def congruent_rigid(p, kind):
    canon = CANON[kind]; n = len(canon)
    if len(p) != n:
        return False, f"has {len(p)} vertices, expected {n}"
    if abs(area_signed(p)) < 1e-6:
        return False, "degenerate polygon"
    q = ccw(p)
    mirror = ccw([(-x, y) for x, y in canon])
    best = min(_fit(c[k:] + c[:k], q) for c in (canon, mirror) for k in range(n))
    if best <= FREE_SHAPE_TOL:
        return True, ""
    s_, _ = sides_angles(q)
    return False, f"is not the true piece (off by {best:.4f}); side lengths " + ", ".join(f"{x:.4f}" for x in s_)


def min_width(poly):
    """Smallest width of a convex polygon (thinnest strip that contains it)."""
    n = len(poly); best = float("inf")
    for i in range(n):
        a, b = poly[i], poly[(i + 1) % n]
        L = math.dist(a, b)
        if L < 1e-12:
            continue
        w = max(abs((b[0] - a[0]) * (v[1] - a[1]) - (b[1] - a[1]) * (v[0] - a[0])) / L for v in poly)
        best = min(best, w)
    return 0.0 if best == float("inf") else best


def overlap_depth(p, q):
    c = clip(ccw(p), ccw(q))
    if len(c) < 3 or abs(area_signed(c)) < 1e-12:
        return 0.0, 0.0
    return min_width(c), abs(area_signed(c))


# ---------------------------------------------------------------- main check
def check(answer, classic=True, strict_edge=False):
    errors = []
    stats = {}
    if isinstance(answer, str):
        try:
            answer = extract_answer(answer)
        except Exception as e:
            return {"valid": False, "errors": [f"parse: {e}"], "stats": stats, "stage": "parse"}
    if not isinstance(answer, dict) or not isinstance(answer.get("pieces"), list):
        return {"valid": False, "errors": ["parse: top-level object must have a 'pieces' list"], "stats": stats, "stage": "parse"}
    polys = {}
    for item in answer["pieces"]:
        if not isinstance(item, dict):
            errors.append("parse: each piece must be an object"); continue
        pid = item.get("id")
        if pid not in PIECE_TYPE:
            errors.append(f"parse: unknown id {pid!r}"); continue
        if pid in polys:
            errors.append(f"parse: id {pid} appears twice"); continue
        try:
            vs = [(eval_coord(v[0]), eval_coord(v[1])) for v in item["vertices"]]
            if any(len(v) != 2 for v in item["vertices"]):
                raise ValueError("vertex must be [x, y]")
        except Exception as e:
            errors.append(f"parse: {pid}: {e}"); continue
        polys[pid] = vs
    missing = [i for i in IDS if i not in polys]
    if missing:
        errors.append("parse: missing pieces " + ", ".join(missing))
    if errors:
        return {"valid": False, "errors": errors, "stats": stats, "stage": "parse"}

    free = not classic
    touch = FREE_TOUCH_TOL if free else TOUCH_TOL
    for pid, p in polys.items():
        ok, why = (congruent_rigid if free else congruent)(p, PIECE_TYPE[pid])
        if not ok:
            errors.append(f"shape: {pid} {why}")
    if errors:
        return {"valid": False, "errors": errors, "stats": stats, "stage": "shape"}

    if classic:
        for pid, p in polys.items():
            for i in range(len(p)):
                a, b = p[i], p[(i + 1) % len(p)]
                ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])) % 45.0
                if min(ang, 45.0 - ang) > ANG_TOL:
                    errors.append(f"angle: {pid} edge {i} is not at a multiple of 45 degrees")
                    break
        if errors:
            return {"valid": False, "errors": errors, "stats": stats, "stage": "angle"}

    for i, a in enumerate(IDS):
        for b in IDS[i + 1:]:
            if free:
                dep, ar = overlap_depth(polys[a], polys[b])
                if dep > FREE_DEPTH_TOL:
                    errors.append(f"overlap: {a} and {b} overlap by area {ar:.4f} (depth {dep:.4f})")
                continue
            ov = overlap_area(polys[a], polys[b])
            if ov > OVERLAP_TOL:
                errors.append(f"overlap: {a} and {b} overlap by area {ov:.3f}")
    if errors:
        return {"valid": False, "errors": errors, "stats": stats, "stage": "overlap"}

    adj = {i: set() for i in IDS}
    edge_pairs = 0
    for i, a in enumerate(IDS):
        for b in IDS[i + 1:]:
            e = shared_edge_len(polys[a], polys[b], touch) > touch
            edge_pairs += e
            if e or (not strict_edge and boundary_dist(polys[a], polys[b]) <= touch):
                adj[a].add(b); adj[b].add(a)
    seen, stack = {IDS[0]}, [IDS[0]]
    while stack:
        for n in adj[stack.pop()]:
            if n not in seen:
                seen.add(n); stack.append(n)
    xs = [x for p in polys.values() for x, _ in p]
    ys = [y for p in polys.values() for _, y in p]
    w, h = max(xs) - min(xs), max(ys) - min(ys)
    stats = {"bbox_w": round(w, 4), "bbox_h": round(h, 4), "fill": round(16.0 / (w * h), 4) if w * h > 0 else 0,
             "edge_contact_pairs": edge_pairs}
    if len(seen) != len(IDS):
        rest = [i for i in IDS if i not in seen]
        errors.append("connect: pieces " + ", ".join(rest) + " are not connected to " + ", ".join(sorted(seen)))
        return {"valid": False, "errors": errors, "stats": stats, "stage": "connect"}
    return {"valid": True, "errors": [], "stats": stats, "stage": "ok", "polys": polys}


if __name__ == "__main__":
    import sys
    src = open(sys.argv[1]).read() if len(sys.argv) > 1 else sys.stdin.read()
    r = check(src, classic="--classic" in sys.argv, strict_edge="--strict" in sys.argv)
    r.pop("polys", None)
    print(json.dumps(r, indent=2))
    sys.exit(0 if r["valid"] else 1)
