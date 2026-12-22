"""Lingkungan: memuat peta dari config/config.json dan memvalidasinya."""
import json
from collections import deque
from pathlib import Path

DEFAULT_CONFIG = Path(__file__).resolve().parent.parent / "config" / "config.json"

DIRS = [(-1, 0), (1, 0), (0, -1), (0, 1)]  # grid 4 arah


class Environment:
    def __init__(self, config_path=None):
        with open(config_path or DEFAULT_CONFIG, encoding="utf-8") as f:
            self.cfg = json.load(f)
        m = self.cfg["map"]
        self.grid = [list(row) for row in m["grid"]]
        self.height = len(self.grid)
        self.width = len(self.grid[0])
        self.terrain_cost = m["terrain_cost"]
        self.special_cost = m["special_cell_cost"]
        self.blocked = set(m["blocked"])
        self.start = None
        self.targets = {}
        for r, row in enumerate(self.grid):
            for c, ch in enumerate(row):
                if ch == "S":
                    self.start = (r, c)
                elif ch.isupper():
                    self.targets[ch] = (r, c)
        self.min_cost = min(list(self.terrain_cost.values()) + [self.special_cost])
        self.validate()

    # ---- akses peta ----
    def in_bounds(self, p):
        return 0 <= p[0] < self.height and 0 <= p[1] < self.width

    def is_free(self, p):
        return self.in_bounds(p) and self.grid[p[0]][p[1]] not in self.blocked

    def cell_cost(self, p):
        """Biaya masuk ke sebuah sel."""
        ch = self.grid[p[0]][p[1]]
        return self.terrain_cost.get(ch, self.special_cost)

    def neighbors(self, p):
        for dr, dc in DIRS:
            q = (p[0] + dr, p[1] + dc)
            if self.is_free(q):
                yield q, self.cell_cost(q)

    def scenario(self, name=None):
        name = name or self.cfg["active_scenario"]
        return self.cfg["scenarios"][name]

    # ---- validasi sesuai spesifikasi bagian A ----
    def validate(self):
        errs = []
        if any(len(r) != self.width for r in self.grid):
            errs.append("Baris peta tidak sama panjang.")
        if self.height < 15 or self.width < 15:
            errs.append(f"Peta {self.height}x{self.width} kurang dari 15x15.")
        if not any(ch in self.blocked for row in self.grid for ch in row):
            errs.append("Peta harus punya rintangan.")
        if len(set(self.terrain_cost.values()) | {self.special_cost}) < 3:
            errs.append("Minimal 3 tingkat biaya.")
        if self.start is None:
            errs.append("Titik awal 'S' tidak ditemukan.")
        min_t = 8 if self.cfg["modules"].get("ga") else 5
        if len(self.targets) < min_t:
            errs.append(f"Tujuan {len(self.targets)} < minimum {min_t}.")
        if not errs:  # semua tujuan harus terjangkau (BFS sederhana)
            seen, q = {self.start}, deque([self.start])
            while q:
                p = q.popleft()
                for n, _ in self.neighbors(p):
                    if n not in seen:
                        seen.add(n); q.append(n)
            for k, pos in self.targets.items():
                if pos not in seen:
                    errs.append(f"Tujuan {k} {pos} tidak terjangkau.")
        if errs:
            raise ValueError("Konfigurasi tidak valid:\n- " + "\n- ".join(errs))


if __name__ == "__main__":
    env = Environment()
    print(f"Peta {env.height}x{env.width} | start={env.start} | {len(env.targets)} tujuan")
    for k, v in env.targets.items():
        print(f"  {k}: {v}")
    print("Biaya min langkah:", env.min_cost)
    print("Validasi OK.")
