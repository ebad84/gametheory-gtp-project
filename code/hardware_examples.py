#!/usr/bin/env python3
"""Game-theory examples drawn from hardware communication protocols (UART, SPI, I2C, CAN, shared bus).
All payoffs are illustrative model parameters (not measured), every equilibrium is verified by exhaustive deviation checks."""
import itertools, json
from pathlib import Path
import numpy as np

out = {}
root = Path(__file__).resolve().parents[1] / "outputs"

def pure_ne(payoff, strat_sizes):
    """payoff(profile)->tuple of utilities; returns all pure NE by exhaustive unilateral-deviation check."""
    ne = []
    for prof in itertools.product(*[range(k) for k in strat_sizes]):
        u = payoff(prof); ok = True
        for i, k in enumerate(strat_sizes):
            for a in range(k):
                alt = prof[:i] + (a,) + prof[i + 1:]
                if payoff(alt)[i] > u[i] + 1e-9: ok = False
        if ok: ne.append(prof)
    return ne

# ---- H1 UART baud-rate agreement (2 players TX/RX, coordination with line-noise loss) ----
rates = [9600, 57600, 115200, 230400]
ber = lambda b: min(1.0, b / 2e5)                      # loss grows with baud (cable/noise), illustrative
goodput = lambda b: b * (1 - ber(b)) / 1000            # kbps
def u_uart(p): return (goodput(rates[p[0]]),) * 2 if p[0] == p[1] else (0.0, 0.0)
ne = pure_ne(u_uart, [4, 4])
out["H1_UART"] = {"rates": rates, "goodput_kbps_if_match": [round(goodput(b), 2) for b in rates],
                  "pure_NE": [[rates[i], rates[j]] for i, j in ne], "payoff_dominant": [115200, 115200]}

# ---- H2 CAN arbitration: urgent (priority-bit) vs normal frames; lowest node index wins ties ----
v, cu = (3.0, 2.0, 2.5), 1.0
def u_can(p):
    senders = list(range(3)); urg = [i for i in senders if p[i] == 1]
    win = min(urg) if urg else min(senders)
    return tuple((v[i] if i == win else 0.0) - (cu if p[i] == 1 else 0.0) for i in range(3))
ne = pure_ne(u_can, [2, 2, 2])
# no pure NE (best-response cycle) -> mixed NE: q_i = P(urgent); solve indifference equations
from scipy.optimize import fsolve
def exp_u(i, a, q):
    tot = 0.0
    others = [j for j in range(3) if j != i]
    for oa in itertools.product((0, 1), repeat=2):
        pr = np.prod([q[j] if x == 1 else 1 - q[j] for j, x in zip(others, oa)])
        prof = [0, 0, 0]; prof[i] = a
        for j, x in zip(others, oa): prof[j] = x
        tot += pr * u_can(tuple(prof))[i]
    return tot
sol = None
for st in itertools.product((0.2, 0.5, 0.8), repeat=3):
    q, info, ier, _ = fsolve(lambda q: [exp_u(i, 1, q) - exp_u(i, 0, q) for i in range(3)], st, full_output=True)
    if ier == 1 and all(-1e-9 <= x <= 1 + 1e-9 for x in q):
        sol = q; break
mixed = {"P_urgent": [round(float(x), 4) for x in sol],
         "max_indifference_error": float(max(abs(exp_u(i, 1, sol) - exp_u(i, 0, sol)) for i in range(3))),
         "expected_payoffs": [round(float(exp_u(i, 0, sol)), 4) for i in range(3)]} if sol is not None else None
# best-response cycle starting from all-normal
cyc, p = [], (0, 0, 0)
for _ in range(8):
    cyc.append("".join("UN"[1 - s_] for s_ in p))
    moved = False
    for i in range(3):
        best = max((0, 1), key=lambda a: u_can(p[:i] + (a,) + p[i + 1:])[i])
        if u_can(p[:i] + (best,) + p[i + 1:])[i] > u_can(p)[i] + 1e-9:
            p = p[:i] + (best,) + p[i + 1:]; moved = True; break
    if not moved: break
out["H2_CAN"] = {"mixed_NE": mixed, "best_response_path_from_all_normal": cyc, "values": v, "urgent_cost": cu, "pure_NE": ["".join("UN"[1 - s] for s in p) for p in ne],
                 "NE_payoffs": [u_can(p) for p in ne], "all_normal_payoffs": u_can((0, 0, 0))}

# ---- H3 I2C clock stretching: n-player commons dilemma + timeout penalty ----
n, b, c = 4, 3.0, 1.0
def u_i2c(tau):
    return lambda p: tuple(b * p[i] - c * sum(p) - tau * p[i] for i in range(n))
ne0 = pure_ne(u_i2c(0), [2] * n); ne1 = pure_ne(u_i2c(2.5), [2] * n)
out["H3_I2C_stretch"] = {"n": n, "b": b, "c": c, "NE_no_penalty": ne0, "payoff_each_at_NE": u_i2c(0)(ne0[0])[0],
                         "payoff_each_if_nobody_stretches": 0.0, "NE_with_timeout_penalty_2.5": ne1, "penalty_threshold": b - c}

# ---- H4 shared-bus random access (collisions), 3 nodes, success iff exactly one transmits ----
n, vv, cc = 3, 1.0, 0.2
def u_alo(p): 
    succ = sum(p) == 1
    return tuple((vv if (succ and p[i] == 1) else 0.0) - (cc if p[i] == 1 else 0.0) for i in range(n))
ne = pure_ne(u_alo, [2] * n)
pstar = 1 - (cc / vv) ** (1 / (n - 1))
tp = lambda p: n * p * (1 - p) ** (n - 1)
indiff = vv * (1 - pstar) ** (n - 1) - cc               # transmit payoff minus 0 must vanish
out["H4_shared_bus"] = {"pure_NE": ne, "mixed_symmetric_p": round(pstar, 4), "indifference_error": abs(indiff),
                        "throughput_at_NE": round(tp(pstar), 4), "throughput_max_at_p=1/n": round(tp(1 / n), 4)}

# ---- H5 protocol choice on a device graph (graph coordination game; exact potential game) ----
names = ["UART", "I2C", "CAN", "SPI"]; B = [1.0, 1.5, 2.0, 3.0]; C = [0.2, 0.3, 1.0, 1.2]
E = [(0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 0), (0, 3)]; N = 6
nb = {i: [j for a, bb in E for i2, j in ((a, bb), (bb, a)) if i2 == i] for i in range(N)}
def u_net(p): return tuple(sum(B[p[i]] for j in nb[i] if p[j] == p[i]) - C[p[i]] for i in range(N))
phi = lambda p: sum(B[p[a]] for a, bb in E if p[a] == p[bb]) - sum(C[x] for x in p)
ne = pure_ne(u_net, [4] * N)
cons = [p for p in ne if len(set(p)) == 1]
best = max(ne, key=phi)
rng = np.random.default_rng(1); ends = {}
for _ in range(400):
    p = list(rng.integers(0, 4, N))
    while True:
        ch = False
        for i in rng.permutation(N):
            u = [sum(B[a] for j in nb[i] if p[j] == a) - C[a] for a in range(4)]
            a = int(np.argmax(u))
            if u[a] > u[p[i]] + 1e-12: p[i] = a; ch = True
        if not ch: break
    k = "".join(names[x][0] if names[x] != "I2C" else "I" for x in p); ends[k] = ends.get(k, 0) + 1
out["H5_protocol_graph"] = {"edges": E, "degrees": {i: len(nb[i]) for i in range(N)}, "n_pure_NE": len(ne), "n_consensus_NE": len(cons),
                            "best_NE": [names[x] for x in best], "potential_best": round(phi(best), 3),
                            "consensus_potentials": {names[p[0]]: round(phi(p), 3) for p in cons},
                            "best_response_end_states(400 starts)": dict(sorted(ends.items(), key=lambda kv: -kv[1])[:6])}

# ---- H6 SPI master picks SCLK without knowing slave speed grade (Bayesian decision / game vs nature) ----
f = [4, 10, 20]; fmax = {"Fast": 20, "Slow": 4}; pen = -5.0
def util(fq, t): return fq if fq <= fmax[t] else pen
def ev(fq, p): return p * util(fq, "Fast") + (1 - p) * util(fq, "Slow")
pstar = 9 / 25
res = {}
for p in (0.2, 0.36, 0.5, 0.8):
    evs = {x: round(ev(x, p), 2) for x in f}; best = max(evs, key=evs.get)
    info = p * 20 + (1 - p) * 4
    res[p] = {"EV": evs, "best_clock_MHz": best, "value_of_knowing_type(WHO_AM_I)": round(info - max(evs.values()), 2)}
out["H6_SPI"] = {"threshold_p_fast": pstar, "check_EV20_minus_EV4_at_threshold": ev(20, pstar) - ev(4, pstar), "table": res}

json.dump(out, open(root / "hardware_examples.json", "w"), indent=1, default=float)
print(json.dumps(out, indent=1, default=float))
