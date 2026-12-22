"""Membuat gambar khusus laporan (Gambar 1, 2, dan 5) ke hasil/gambar/.
Jalankan dari folder proyek:  python eksperimen/buat_gambar_laporan.py
(Gambar 3, 4, dan 6 dibuat oleh jalankan_eksperimen.py)"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import copy
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

from dcpatrol import visual
from dcpatrol.environment import Environment
from dcpatrol.fuzzy import FuzzySystem
from dcpatrol.pipeline import plan_mission

FIG = ROOT / "hasil" / "gambar"
FIG.mkdir(parents=True, exist_ok=True)
env = Environment()
fz = FuzzySystem(env.cfg)
P = env.cfg["ga"]

# ---------- Gambar 1: peta lingkungan ----------
fig, ax = plt.subplots(figsize=(3.4, 3.4))
visual._draw_map(ax, env)
visual._markers(ax, env)
for t in ax.texts:
    t.set_fontsize(6)
ax.tick_params(labelsize=4.5)
fig.tight_layout()
fig.savefig(FIG / "gambar1_peta.png", dpi=250)
plt.close(fig)

# ---------- Gambar 2: alur sistem ----------
fig, ax = plt.subplots(figsize=(7.0, 1.9))
ax.set_xlim(0, 100); ax.set_ylim(0, 28); ax.axis("off")


def box(x, y, w, h, txt, fc):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.4,rounding_size=1.5", fc=fc, ec="#333", lw=.9))
    ax.text(x + w / 2, y + h / 2, txt, ha="center", va="center", fontsize=6.6, linespacing=1.25)


def arr(x1, y1, x2, y2):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>", mutation_scale=9, lw=1, color="#333"))


box(1, 9, 17, 11, "config.json\npeta, biaya sel,\nsensor, parameter", "#e8e8e8")
box(25, 16, 22, 11, "FUZZY (Mamdani)\nsuhu + beban CPU\n-> prioritas rak 0-100", "#d6e9f8")
box(25, 1, 22, 12, "PENCARIAN JALUR\nBFS | Greedy | A*\n-> matriks biaya 11x11", "#fde9c9")
box(55, 8, 22, 13, "GENETIC ALGORITHM\npermutasi 10 rak\nmin F = a.T + b.sum(p.t)", "#d9f2d9")
box(84, 9, 15, 11, "Rute lengkap\n+ visualisasi\n(Matplotlib)", "#e8e8e8")
arr(18.5, 16, 24.5, 20); arr(18.5, 13, 24.5, 8)
arr(47.5, 21, 54.5, 17); arr(47.5, 7, 54.5, 12); arr(77.5, 14.5, 83.5, 14.5)
ax.text(51.5, 25.5, "prioritas p", fontsize=6, ha="center", color="#555")
ax.text(51.5, 1.0, "biaya c", fontsize=6, ha="center", color="#555")
fig.savefig(FIG / "gambar2_alur_sistem.png", dpi=300, bbox_inches="tight")
plt.close(fig)

# ---------- Gambar 5: rute A* + GA pada dua skenario ----------
fig, axes = plt.subplots(1, 2, figsize=(7.0, 3.75))
for ax, sc, ttl in zip(axes, ["normal", "darurat_panas"], ["(a) Skenario normal", "(b) Skenario darurat_panas"]):
    res = plan_mission(env, fz, "ASTAR", copy.deepcopy(env.scenario(sc)), P, 0)
    visual._draw_map(ax, env)
    legs = list(zip(["S"] + res["order"][:-1], res["order"]))
    cm = plt.get_cmap("viridis")
    for i, key in enumerate(legs):
        p = res["paths"][key]
        ax.plot([q[1] for q in p], [q[0] for q in p], color=cm(i / 9), lw=1.8, alpha=.95, zorder=3)
    visual._markers(ax, env, res["order"])
    for t in ax.texts:
        t.set_fontsize(6)
    ax.tick_params(labelsize=4.5)
    ax.set_title(f"{ttl}\nurutan {''.join(res['order'])}, biaya {res['cost']}", fontsize=7.5)
    print(f"{sc}: urutan {''.join(res['order'])}, biaya {res['cost']}")
fig.tight_layout()
fig.savefig(FIG / "gambar5_perbandingan_rute.png", dpi=250)
plt.close(fig)
print("Gambar 1, 2, dan 5 tersimpan di hasil/gambar/")
