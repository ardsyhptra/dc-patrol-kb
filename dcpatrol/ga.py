"""Tahap 4 - Genetic Algorithm untuk urutan kunjungan rak (ditulis sendiri).

Kromosom : permutasi label rak, mis. ['E','B','H',...]
Fitness  : F = alpha*biaya_total + beta*SUM_i( prioritas_i/100 * biaya_kumulatif_i )  (diminimalkan)
           biaya antar rak = biaya jalur A*; prioritas_i = keluaran fuzzy.
Seleksi  : turnamen | Crossover: Order Crossover (OX) -> selalu permutasi valid
Mutasi   : swap / inversi / insertion | Elitism: n individu terbaik disalin langsung
"""
import itertools
import random
import time
from .search import ALGOS


def build_cost_matrix(env, algo="ASTAR", with_stats=False):
    """Biaya dan jalur antar semua pasangan titik (S + tujuan), memakai algoritma pencarian
    pilihan pengguna (BFS / GREEDY / ASTAR). with_stats=True juga mengembalikan simpul diperiksa."""
    fn = ALGOS[algo.upper()]
    pos = {"S": env.start, **env.targets}
    cost, paths, exam = {}, {}, {}
    for a in pos:
        for b in pos:
            if a != b:
                r = fn(env, pos[a], pos[b])
                cost[(a, b)], paths[(a, b)], exam[(a, b)] = r["cost"], r["path"], r["examined"]
    return (cost, paths, exam) if with_stats else (cost, paths)


def evaluate(order, cost, prio, alpha=1.0, beta=1.0):
    """Kembalikan (fitness, biaya_total, keterlambatan_berbobot)."""
    t, wd, prev = 0, 0.0, "S"
    for k in order:
        t += cost[(prev, k)]
        wd += prio[k] / 100.0 * t
        prev = k
    return alpha * t + beta * wd, t, wd


# ---------- operator GA ----------
def order_crossover(p1, p2, rng):
    n = len(p1)
    a, b = sorted(rng.sample(range(n), 2))
    child = [None] * n
    child[a:b + 1] = p1[a:b + 1]
    taken = set(child[a:b + 1])
    fill = [g for g in p2[b + 1:] + p2[:b + 1] if g not in taken]
    for i, g in zip([(b + 1 + j) % n for j in range(n - (b - a + 1))], fill):
        child[i] = g
    return child


def mutate(ch, rng):
    ch = ch[:]
    i, j = sorted(rng.sample(range(len(ch)), 2))
    r = rng.random()
    if r < 1 / 3:
        ch[i], ch[j] = ch[j], ch[i]                 # swap
    elif r < 2 / 3:
        ch[i:j + 1] = ch[i:j + 1][::-1]             # inversi
    else:
        g = ch.pop(rng.randrange(len(ch)))          # insertion: pindahkan satu gen ke posisi lain
        ch.insert(rng.randrange(len(ch) + 1), g)
    return ch


def tournament(pop, fit, k, rng):
    cand = rng.sample(range(len(pop)), k)
    return pop[min(cand, key=lambda i: fit[i])]


def run_ga(labels, cost, prio, params, seed=None):
    rng = random.Random(params["seed"] if seed is None else seed)
    alpha, beta = params["alpha"], params["beta"]
    f = lambda o: evaluate(o, cost, prio, alpha, beta)[0]
    pop = []
    for _ in range(params["populasi"]):
        ind = list(labels); rng.shuffle(ind); pop.append(ind)
    hist_best, hist_mean = [], []
    t0 = time.perf_counter()
    for _ in range(params["generasi"]):
        fit = [f(ind) for ind in pop]
        ranked = sorted(range(len(pop)), key=lambda i: fit[i])
        hist_best.append(fit[ranked[0]])
        hist_mean.append(sum(fit) / len(fit))
        new = [pop[i][:] for i in ranked[:params["elitism"]]]            # elitism
        while len(new) < params["populasi"]:
            p1 = tournament(pop, fit, params["tournament_k"], rng)
            p2 = tournament(pop, fit, params["tournament_k"], rng)
            child = order_crossover(p1, p2, rng) if rng.random() < params["p_crossover"] else p1[:]
            if rng.random() < params["p_mutasi"]:
                child = mutate(child, rng)
            new.append(child)
        pop = new
    fit = [f(ind) for ind in pop]
    bi = min(range(len(pop)), key=lambda i: fit[i])
    best = pop[bi]
    fb, tot, wd = evaluate(best, cost, prio, alpha, beta)
    hist_best.append(fb)
    return {"order": best, "fitness": fb, "cost": tot, "wdelay": wd,
            "hist_best": hist_best, "hist_mean": hist_mean,
            "time_s": time.perf_counter() - t0}


# ---------- pembanding ----------
def brute_force(labels, cost, prio, alpha=1.0, beta=1.0):
    t0 = time.perf_counter()
    best, bf = None, float("inf")
    for perm in itertools.permutations(labels):
        fv = evaluate(perm, cost, prio, alpha, beta)[0]
        if fv < bf:
            best, bf = list(perm), fv
    fb, tot, wd = evaluate(best, cost, prio, alpha, beta)
    return {"order": best, "fitness": fb, "cost": tot, "wdelay": wd,
            "time_s": time.perf_counter() - t0}


def nearest_neighbor(labels, cost):
    """Aturan sederhana: selalu ke rak terdekat berikutnya."""
    left, cur, order = set(labels), "S", []
    while left:
        nxt = min(left, key=lambda k: cost[(cur, k)])
        order.append(nxt); left.remove(nxt); cur = nxt
    return order


def priority_first(labels, prio):
    """Aturan sederhana: prioritas fuzzy tertinggi dulu."""
    return sorted(labels, key=lambda k: -prio[k])


def dp_optimal(labels, cost, prio, alpha=1.0, beta=1.0):
    """Solusi EKSAK (Held-Karp) sebagai tolok ukur untuk 10 tujuan.
    Menambah langkah dari a ke j menambah waktu semua rak yang belum dikunjungi (termasuk j):
        g(a, R) = min_j  c(a,j) * (alpha + beta * P(R)) + g(j, R - {j}),  P(R) = sum_{i in R} prioritas_i/100
    """
    n = len(labels)
    full = (1 << n) - 1
    pw = [prio[k] / 100.0 for k in labels]
    P = [sum(pw[i] for i in range(n) if m >> i & 1) for m in range(1 << n)]
    names = ["S"] + list(labels)
    c = lambda a, b: cost[(names[a], names[b])]
    memo, nxt = {}, {}
    def g(a, R):                      # a: 0 = S, 1..n = rak; R: bitmask sisa rak
        if R == 0:
            return 0.0
        key = (a, R)
        if key in memo:
            return memo[key]
        best, bj = float("inf"), None
        for j in range(n):
            if R >> j & 1:
                v = c(a, j + 1) * (alpha + beta * P[R]) + g(j + 1, R & ~(1 << j))
                if v < best:
                    best, bj = v, j
        memo[key], nxt[key] = best, bj
        return best
    t0 = time.perf_counter()
    g(0, full)
    order, a, R = [], 0, full
    while R:
        j = nxt[(a, R)]
        order.append(labels[j]); a, R = j + 1, R & ~(1 << j)
    fb, tot, wd = evaluate(order, cost, prio, alpha, beta)
    return {"order": order, "fitness": fb, "cost": tot, "wdelay": wd, "time_s": time.perf_counter() - t0}
