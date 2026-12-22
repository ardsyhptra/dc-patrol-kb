"""Tahap 3 - Logika fuzzy (Mamdani) ditulis sendiri.
Masukan : suhu rak (C), beban CPU (%)  ->  Keluaran: prioritas pemeriksaan (0-100)
Alur    : fuzzifikasi -> evaluasi aturan (AND=min) -> agregasi (max) -> defuzzifikasi (centroid)
"""
import numpy as np


def membership(spec, x):
    """spec = ['tri', a, b, c] atau ['trap', a, b, c, d]; x skalar atau array."""
    x = np.asarray(x, dtype=float)
    kind, p = spec[0], spec[1:]
    if kind == "tri":
        a, b, c = p
        left = np.where(b > a, (x - a) / (b - a + 1e-12), (x >= b).astype(float))
        right = np.where(c > b, (c - x) / (c - b + 1e-12), (x <= b).astype(float))
        y = np.minimum(left, right)
    else:
        a, b, c, d = p
        left = np.where(b > a, (x - a) / (b - a + 1e-12), 1.0)
        right = np.where(d > c, (d - x) / (d - c + 1e-12), 1.0)
        y = np.minimum(np.minimum(left, right), 1.0)
    return np.clip(y, 0.0, 1.0)


class FuzzySystem:
    def __init__(self, cfg):
        f = cfg["fuzzy"]
        self.inputs = f["inputs"]
        self.output = f["output"]
        self.rules = f["rules"]
        lo, hi = self.output["range"]
        self.universe = np.linspace(lo, hi, f["resolusi_defuzzifikasi"])
        self.out_mf = {k: membership(v, self.universe) for k, v in self.output["sets"].items()}

    def fuzzify(self, name, value):
        lo, hi = self.inputs[name]["range"]
        value = min(max(value, lo), hi)          # jepit ke rentang semesta
        return {k: float(membership(v, value)) for k, v in self.inputs[name]["sets"].items()}

    def infer(self, suhu, beban, detail=False):
        mu_s, mu_b = self.fuzzify("suhu", suhu), self.fuzzify("beban", beban)
        agg = np.zeros_like(self.universe)
        fired = []
        for s_set, b_set, o_set in self.rules:
            w = min(mu_s[s_set], mu_b[b_set])      # AND = min
            if w > 0:
                fired.append((s_set, b_set, o_set, round(w, 3)))
                agg = np.maximum(agg, np.minimum(w, self.out_mf[o_set]))  # klip + agregasi max
        total = agg.sum()
        score = float((agg * self.universe).sum() / total) if total > 0 else 50.0  # centroid
        if detail:
            return score, {"suhu": mu_s, "beban": mu_b, "aturan_aktif": fired}
        return score

    def priorities(self, readings):
        """readings: {'A': {'suhu':..,'beban':..}, ...} -> {'A': prioritas, ...}"""
        return {k: self.infer(v["suhu"], v["beban"]) for k, v in readings.items()}
