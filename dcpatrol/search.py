"""Tahap 2 - Algoritma pencarian jalur (ditulis sendiri): BFS, Greedy Best-First, A*.

Definisi metrik:
  steps    = jumlah langkah (panjang jalur - 1)
  cost     = total biaya jalur (jumlah biaya sel yang dimasuki)
  examined = jumlah simpul yang DIEKSPANSI (diambil dari frontier lalu diproses)
  time_ms  = waktu eksekusi rata-rata (milidetik)
"""
import heapq
import itertools
import time
from collections import deque


def manhattan(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def heuristic(env, a, b):
    """Manhattan x biaya langkah terkecil -> admissible (tidak pernah melebihi biaya sebenarnya)."""
    return manhattan(a, b) * env.min_cost


def _build_path(parent, goal):
    path, node = [], goal
    while node is not None:
        path.append(node)
        node = parent[node]
    return path[::-1]


def path_cost(env, path):
    return sum(env.cell_cost(p) for p in path[1:])


def _result(env, name, path, examined):
    return {"algo": name, "path": path,
            "steps": len(path) - 1 if path else None,
            "cost": path_cost(env, path) if path else None,
            "examined": examined}


def bfs(env, start, goal):
    parent = {start: None}
    frontier = deque([start])
    examined = 0
    while frontier:
        cur = frontier.popleft()
        examined += 1
        if cur == goal:
            return _result(env, "BFS", _build_path(parent, goal), examined)
        for nxt, _ in env.neighbors(cur):
            if nxt not in parent:
                parent[nxt] = cur
                frontier.append(nxt)
    return _result(env, "BFS", None, examined)


def greedy(env, start, goal):
    tie = itertools.count()
    parent = {start: None}
    frontier = [(heuristic(env, start, goal), next(tie), start)]
    closed, examined = set(), 0
    while frontier:
        _, _, cur = heapq.heappop(frontier)
        if cur in closed:
            continue
        closed.add(cur)
        examined += 1
        if cur == goal:
            return _result(env, "GREEDY", _build_path(parent, goal), examined)
        for nxt, _ in env.neighbors(cur):
            if nxt not in parent:
                parent[nxt] = cur
                heapq.heappush(frontier, (heuristic(env, nxt, goal), next(tie), nxt))
    return _result(env, "GREEDY", None, examined)


def astar(env, start, goal):
    tie = itertools.count()
    g = {start: 0}
    parent = {start: None}
    frontier = [(heuristic(env, start, goal), next(tie), start)]
    closed, examined = set(), 0
    while frontier:
        _, _, cur = heapq.heappop(frontier)
        if cur in closed:
            continue
        closed.add(cur)
        examined += 1
        if cur == goal:
            return _result(env, "ASTAR", _build_path(parent, goal), examined)
        for nxt, c in env.neighbors(cur):
            ng = g[cur] + c
            if nxt not in g or ng < g[nxt]:
                g[nxt] = ng
                parent[nxt] = cur
                heapq.heappush(frontier, (ng + heuristic(env, nxt, goal), next(tie), nxt))
    return _result(env, "ASTAR", None, examined)


ALGOS = {"BFS": bfs, "GREEDY": greedy, "ASTAR": astar}


def run(env, algo, start, goal, repeats=1):
    """Jalankan algoritma 'repeats' kali; kembalikan hasil + waktu rata-rata (ms)."""
    fn = ALGOS[algo.upper()]
    t0 = time.perf_counter()
    for _ in range(repeats):
        res = fn(env, start, goal)
    res["time_ms"] = (time.perf_counter() - t0) / repeats * 1000
    return res
