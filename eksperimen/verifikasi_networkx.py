"""Verifikasi algoritma pencarian buatan sendiri terhadap NetworkX (HANYA untuk memeriksa hasil).
Butuh:  pip install networkx      Jalankan:  python eksperimen/verifikasi_networkx.py"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import itertools
import networkx as nx
from dcpatrol.environment import Environment
from dcpatrol.search import ALGOS

env = Environment()
nodes = {"S": env.start, **env.targets}
G = nx.DiGraph()
for r in range(env.height):
    for c in range(env.width):
        if env.is_free((r, c)):
            for n, w in env.neighbors((r, c)):
                G.add_edge((r, c), n, weight=w)


def valid_path(p, a, b):
    return (p[0] == a and p[-1] == b and all(env.is_free(x) for x in p) and
            all(abs(x[0] - y[0]) + abs(x[1] - y[1]) == 1 for x, y in zip(p, p[1:])))


bad = n = 0
for (ka, a), (kb, b) in itertools.permutations(nodes.items(), 2):
    n += 1
    opt = nx.dijkstra_path_length(G, a, b, weight="weight")
    r = {k: f(env, a, b) for k, f in ALGOS.items()}
    ok = (r["ASTAR"]["cost"] == opt and r["BFS"]["steps"] == nx.shortest_path_length(G, a, b)
          and all(valid_path(x["path"], a, b) for x in r.values()) and all(x["cost"] >= opt for x in r.values()))
    if not ok:
        bad += 1; print("GAGAL:", ka, "->", kb)
print(f"{n} pasangan berurutan diuji terhadap NetworkX: {n - bad} lolos, {bad} gagal.")
