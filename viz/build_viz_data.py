"""Export the data the raylib visualization plays back.

Runs the project's own code (sbse_core.py and allocators.py, the files the main
notebook writes with %%writefile) on three game scenarios and records, pod by pod,
where each allocator put each spot:

  * "Normal game"   : the notebook's quiet, close game
  * "Blowout"       : the notebook's second-half blowout with a late audience drop
  * "Search found"  : the believable scenario from the cached results pickle where the
                      greedy allocator left the most money on the table

For each scenario it stores the greedy plan (naive), the CP-SAT plan, and the exact
optimum plan (same MILP as sbse_core.exact_optimum, but returning the spots).

Usage:  python build_viz_data.py            -> writes viz_data.json next to this file
"""
import json, os, pickle, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
NB_DIR = os.path.dirname(HERE)
NOTEBOOK = os.path.join(NB_DIR, "SBSE_ad_allocation.ipynb")
PICKLE = os.path.join(NB_DIR, "results_superbowl_DEMO_real.pkl")


def ensure_modules():
    """Use sbse_core.py / allocators.py if they exist, else pull them out of the notebook."""
    for d in (NB_DIR, HERE):
        if all(os.path.exists(os.path.join(d, f)) for f in ("sbse_core.py", "allocators.py")):
            sys.path.insert(0, d)
            return
    nb = json.load(open(NOTEBOOK))
    for cell in nb["cells"]:
        src = "".join(cell["source"])
        first, _, body = src.partition("\n")
        if first.startswith("%%writefile") and first.split()[-1] in ("sbse_core.py", "allocators.py"):
            open(os.path.join(HERE, first.split()[-1]), "w").write(body)
    sys.path.insert(0, HERE)


ensure_modules()
import sbse_core as core          # noqa: E402
import allocators                 # noqa: E402
from scipy.optimize import milp, LinearConstraint, Bounds   # noqa: E402
from scipy.sparse import coo_matrix                         # noqa: E402

core.set_event("superbowl")


def optimum_plan(sc):
    """Same model as sbse_core.exact_optimum, but returns the list of (advertiser_id, pod)."""
    advs, n_pods = sc.advertisers, len(sc.capacity)
    keys = [(a, p) for a in advs for p in range(n_pods) if a.first_pod <= p <= a.last_pod]
    gadv = [a for a in advs if a.guaranteed]
    gpos = {a.id: k for k, a in enumerate(gadv)}
    nx, ns = len(keys), len(gadv)
    cats = sorted(set(a.category for a in advs))
    aidx = {a.id: i for i, a in enumerate(advs)}
    r_excl0, r_lim0 = n_pods, n_pods + n_pods * len(cats)
    r_sf0 = r_lim0 + len(advs)
    R, C, V = [], [], []
    for j, (a, p) in enumerate(keys):
        R += [p, r_excl0 + p * len(cats) + cats.index(a.category), r_lim0 + aidx[a.id]]
        C += [j, j, j]
        V += [a.length, 1, 1]
        if a.guaranteed:
            R.append(r_sf0 + gpos[a.id]); C.append(j); V.append(sc.audience[p])
    for k in range(ns):
        R.append(r_sf0 + k); C.append(nx + k); V.append(1.0)
    A = coo_matrix((V, (R, C)), shape=(r_sf0 + ns, nx + ns)).tocsr()
    lb = np.r_[np.full(r_sf0, -np.inf), [a.guarantee for a in gadv]]
    ub = np.r_[sc.capacity, np.ones(n_pods * len(cats)), [a.n_spots for a in advs], np.full(ns, np.inf)]
    c = np.r_[[-a.price for a, p in keys], [a.price * a.n_spots / a.guarantee for a in gadv]]
    bounds = Bounds(np.zeros(nx + ns), np.r_[np.ones(nx), [a.guarantee for a in gadv]])
    res = milp(c, constraints=LinearConstraint(A, lb, ub),
               integrality=np.r_[np.ones(nx), np.zeros(ns)], bounds=bounds,
               options=dict(time_limit=10, mip_rel_gap=1e-4))
    if not res.success:
        return []
    return [(a.id, p) for (a, p), v in zip(keys, res.x[:nx]) if v > 0.5]


def search_found_scenario():
    """Believable greedy scenario with the largest revenue gap in the cached results."""
    from scipy.stats import chi2
    believable = float(np.sqrt(chi2.ppf(0.95, core.D)))
    runs = pickle.load(open(PICKLE, "rb"))
    best, best_gap, algo = None, -1.0, None
    for r in runs:
        if r["subject"] != "greedy":
            continue
        for x, f in zip(r["X"], r["F"]):
            if f[2] <= believable and f[1] > best_gap:
                best, best_gap, algo = x, f[1], r["algo"]
    return best, algo


def describe(sc, plan):
    rep = core.assess(sc, plan)
    return dict(
        spots=[dict(adv=int(a), pod=int(p)) for a, p in sorted(plan, key=lambda t: (t[1], t[0]))],
        gross=round(rep["gross"], 2), makegood=round(rep["makegood"], 2), net=round(rep["net"], 2),
        excl=int(rep["excl"]), overrun=int(rep["overrun"]), shortfall=round(rep["shortfall"], 3))


def scenario_json(name, blurb, x):
    sc = core.decode(x)
    g = dict(zip(core.GENE_NAMES, core.repair(x)))
    return dict(
        name=name, blurb=blurb,
        margins=[round(float(g[k]), 1) for k in ("margin_q1", "margin_q2", "margin_q3", "margin_q4")],
        overtime=bool(g["overtime"] > 0.5),
        pods=[dict(quarter=int(q), audience=round(float(a), 2), capacity=int(c))
              for q, a, c in zip(sc.quarter_of_pod, sc.audience, sc.capacity)],
        advertisers=[dict(id=a.id, category=a.category, length=a.length, price=round(a.price, 2),
                          n_spots=a.n_spots, guaranteed=a.guaranteed, guarantee=round(a.guarantee, 1),
                          first_pod=a.first_pod, last_pod=min(a.last_pod, len(sc.capacity) - 1))
                     for a in sc.advertisers],
        plans=dict(greedy=describe(sc, allocators.greedy_allocate(sc)),
                   cpsat=describe(sc, allocators.cpsat_allocate(sc)),
                   optimum=describe(sc, optimum_plan(sc))))


if __name__ == "__main__":
    normal = [3, 7, 4, 3, 0.1, 0.03, 0.42, 0, 0.5, 1, 0.1, 0.25, 0.0]
    blowout = [7, 17, 27, 31, 0.1, 0.03, 0.42, 1, 0.6, 2, 0.1, 0.25, 0.12]
    found, algo = search_found_scenario()
    out = dict(
        price30=list(core.EVENT["price30"]),
        scenarios=[
            scenario_json("Close game", "A tight game: viewers stay all night and the 4th quarter peaks.", normal),
            scenario_json("Blowout", "One team runs away with it: viewers leave in the 2nd half and one advertiser cancels.", blowout),
            scenario_json("Found by search", f"The believable game {algo} search found where greedy placement loses the most.", found),
        ])
    path = os.path.join(HERE, "viz_data.json")
    json.dump(out, open(path, "w"), indent=1)
    for s in out["scenarios"]:
        print(f"{s['name']:16s}", "  ".join(f"{k}: net ${v['net']:6.1f}M (make-good ${v['makegood']:5.1f}M, excl {v['excl']})"
                                         for k, v in s["plans"].items()))
    print("wrote", path)
