"""Seluruh eksperimen Bagian V dalam satu skrip.  Jalankan dari folder proyek:  python eksperimen/jalankan_eksperimen.py
Keluaran: hasil/tabel/*.csv, hasil/gambar/*.png, dan hasil/log_eksperimen.txt (salinan semua keluaran konsol)."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import copy
import csv
import math
import os
import statistics as st
import sys
import time

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from dcpatrol.environment import Environment
from dcpatrol.fuzzy import FuzzySystem, membership
from dcpatrol.ga import (brute_force, build_cost_matrix, dp_optimal, evaluate,
                nearest_neighbor, priority_first, run_ga)
from dcpatrol.pipeline import plan_mission
from dcpatrol.search import run as run_search

OUT = ROOT / "hasil"
TAB, FIG = OUT / "tabel", OUT / "gambar"
TAB.mkdir(parents=True, exist_ok=True)
FIG.mkdir(parents=True, exist_ok=True)
J = lambda o: "".join(o)


class Tee:
    def __init__(self, path):
        self.f, self.o = open(path, "w", encoding="utf-8"), sys.stdout
    def write(self, s):
        self.o.write(s); self.f.write(s)
    def flush(self):
        self.o.flush(); self.f.flush()


sys.stdout = Tee(OUT / "log_eksperimen.txt")


def save_csv(name, header, rows):
    with open(TAB / name, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(header); w.writerows(rows)


env = Environment()
fz = FuzzySystem(env.cfg)
P = env.cfg["ga"]
labels = sorted(env.targets)
SCEN = list(env.cfg["scenarios"])
prio = {sc: fz.priorities(env.scenario(sc)) for sc in SCEN}
cost_astar, _ = build_cost_matrix(env, "ASTAR")
SEEDS = [0, 1, 2, 3, 4]
ALGS = ["BFS", "GREEDY", "ASTAR"]
nodes = {"S": env.start, **env.targets}


# =====================================================================================
def exp_search():
    print("\n" + "=" * 90 + "\nV.1 PENCARIAN JALUR (8 pasang titik, waktu = rata-rata 30 eksekusi)\n" + "=" * 90)
    pairs = [("S", "J"), ("S", "E"), ("B", "H"), ("A", "J"), ("D", "G"), ("C", "F"), ("I", "B"), ("G", "F")]
    rows = []
    print(f"{'Pasangan':9}{'Algo':8}{'Langkah':>8}{'Biaya':>7}{'Diperiksa':>10}{'Waktu(ms)':>11}")
    for a, b in pairs:
        for al in ALGS:
            r = run_search(env, al, nodes[a], nodes[b], repeats=30)
            rows.append([f"{a}->{b}", al, r["steps"], r["cost"], r["examined"], round(r["time_ms"], 4)])
            print(f"{a+'->'+b:9}{al:8}{r['steps']:>8}{r['cost']:>7}{r['examined']:>10}{r['time_ms']:>11.4f}")
        print()
    save_csv("tabel4_pencarian.csv", ["pasangan", "algoritma", "langkah", "biaya", "diperiksa", "waktu_ms"], rows)
    print("Ringkasan per algoritma (rata-rata 8 pasangan):")
    for al in ALGS:
        rs = [r for r in rows if r[1] == al]
        worse = [r[0] for r in rows if r[1] == al and r[3] > next(x[3] for x in rows if x[0] == r[0] and x[1] == "ASTAR")]
        print(f"  {al:7} biaya={st.mean(r[3] for r in rs):6.2f}  diperiksa={st.mean(r[4] for r in rs):7.1f}  "
              f"waktu={st.mean(r[5] for r in rs):.4f} ms  | biaya > A* pada {len(worse)}/8 pasang: {', '.join(worse) or '-'}")
    fig, ax = plt.subplots(1, 2, figsize=(13, 4))
    pl = [f"{a}->{b}" for a, b in pairs]; x = np.arange(len(pl)); w = .27
    for i, al in enumerate(ALGS):
        ax[0].bar(x + (i - 1) * w, [r[3] for r in rows if r[1] == al], w, label=al)
        ax[1].bar(x + (i - 1) * w, [r[4] for r in rows if r[1] == al], w, label=al)
    for a_, t in zip(ax, ["Total biaya jalur", "Simpul diperiksa"]):
        a_.set_xticks(x); a_.set_xticklabels(pl, fontsize=8); a_.set_title(t); a_.legend(); a_.grid(axis="y", alpha=.3)
    fig.tight_layout(); fig.savefig(FIG / "gambar3_pencarian.png", dpi=130); plt.close(fig)


# =====================================================================================
def exp_fuzzy():
    print("\n" + "=" * 90 + "\nV.2 FUZZY (8 kombinasi termasuk nilai batas)\n" + "=" * 90)
    cases = [("Pojok minimum", 18, 0), ("Pojok maksimum", 50, 100), ("Titik tengah", 34, 50),
             ("Batas Dingin/Normal", 27, 50), ("Batas Normal/Panas", 41, 50), ("Batas Rendah/Sedang", 34, 35),
             ("Panas + beban rendah", 44, 25), ("Dingin + beban tinggi", 24, 100)]
    rows = []
    for nm, t, b in cases:
        sc_, d = fz.infer(t, b, detail=True)
        act = "; ".join(f"{a}&{c}->{o}({w})" for a, c, o, w in d["aturan_aktif"])
        rows.append([nm, t, b, round(sc_, 2), act]); print(f"{nm:24}{t:>5}{b:>6}{sc_:>9.2f}   {act}")
    save_csv("tabel5_fuzzy.csv", ["kasus", "suhu", "beban", "prioritas", "aturan_aktif"], rows)
    print("\nPrioritas tiap rak per skenario:")
    for sc in SCEN:
        print(f"  {sc:14}", " ".join(f"{k}={prio[sc][k]:.0f}" for k in labels))
    save_csv("tabel1_prioritas.csv", ["skenario"] + labels, [[sc] + [round(prio[sc][k], 2) for k in labels] for sc in SCEN])
    fig, axes = plt.subplots(1, 3, figsize=(13, 3.4))
    for ax, spec in zip(axes, [fz.inputs["suhu"], fz.inputs["beban"], fz.output]):
        xs = np.linspace(*spec["range"], 500)
        for k, v in spec["sets"].items():
            ax.plot(xs, membership(v, xs), lw=2, label=k)
        ax.set_title(spec["label"], fontsize=10); ax.set_ylim(-.02, 1.05); ax.set_ylabel("derajat keanggotaan"); ax.legend(fontsize=8); ax.grid(alpha=.3)
    fig.tight_layout(); fig.savefig(FIG / "gambar4_fuzzy_keanggotaan.png", dpi=130); plt.close(fig)
    ts, bs = np.linspace(18, 50, 33), np.linspace(0, 100, 41)
    Z = np.array([[fz.infer(t, b) for t in ts] for b in bs])
    fig, ax = plt.subplots(figsize=(6, 4.6))
    im = ax.imshow(Z, origin="lower", aspect="auto", extent=[18, 50, 0, 100], cmap="RdYlGn_r")
    ax.set_xlabel("Suhu (C)"); ax.set_ylabel("Beban CPU (%)"); ax.set_title("Permukaan kontrol: prioritas")
    fig.colorbar(im, label="prioritas"); fig.tight_layout(); fig.savefig(FIG / "tambahan_fuzzy_permukaan.png", dpi=130); plt.close(fig)


# =====================================================================================
def exp_ga_params():
    print("\n" + "=" * 90 + "\nV.3 GA: 4 KOMBINASI PARAMETER x 5 SEED (10 rak)\n" + "=" * 90)
    combos = {
        "K1 pop30 g100 pc0.8 pm0.05 e1": dict(populasi=30, generasi=100, p_crossover=0.8, p_mutasi=0.05, elitism=1),
        "K2 pop60 g150 pc0.9 pm0.2 e2": dict(populasi=60, generasi=150, p_crossover=0.9, p_mutasi=0.2, elitism=2),
        "K3 pop100 g200 pc0.9 pm0.2 e2": dict(populasi=100, generasi=200, p_crossover=0.9, p_mutasi=0.2, elitism=2),
        "K4 pop60 g150 pc0.6 pm0.5 e0": dict(populasi=60, generasi=150, p_crossover=0.6, p_mutasi=0.5, elitism=0)}
    rows, curves, opt = [], {}, {}
    for sc in SCEN:
        opt[sc] = dp_optimal(labels, cost_astar, prio[sc], P["alpha"], P["beta"])["fitness"]
        print(f"\nSkenario {sc} | optimum eksak (DP) = {opt[sc]:.2f}")
        print(f"{'Konfigurasi':33}{'Terbaik':>8}{'Rata2':>8}{'Std':>7}{'Terburuk':>9}{'Waktu(s)':>9}{'#opt':>6}")
        for nm, ov in combos.items():
            res = [run_ga(labels, cost_astar, prio[sc], {**P, **ov}, seed=s) for s in SEEDS]
            f_ = [r["fitness"] for r in res]; hit = sum(abs(v - opt[sc]) < 1e-9 for v in f_)
            curves[(sc, nm)] = np.array([r["hist_best"] for r in res]); t = st.mean(r["time_s"] for r in res)
            print(f"{nm:33}{min(f_):8.2f}{st.mean(f_):8.2f}{st.pstdev(f_):7.2f}{max(f_):9.2f}{t:9.3f}{hit:>4}/5")
            rows.append([sc, nm, round(min(f_), 2), round(st.mean(f_), 2), round(st.pstdev(f_), 3), round(max(f_), 2), round(t, 3), hit, round(opt[sc], 2)])
    save_csv("tabel7_ga_parameter.csv", ["skenario", "konfigurasi", "terbaik", "rata2", "std", "terburuk", "waktu_s", "seed_optimum_dari_5", "optimum_eksak"], rows)
    fig, axes = plt.subplots(1, len(SCEN), figsize=(5.8 * len(SCEN), 4.2))
    for ax, sc in zip(np.atleast_1d(axes), SCEN):
        for nm in combos:
            c = curves[(sc, nm)]; m, s_ = c.mean(0), c.std(0)
            ax.plot(m, lw=1.8, label=nm); ax.fill_between(range(len(m)), m - s_, m + s_, alpha=.15)
        ax.axhline(opt[sc], color="k", ls=":", lw=1, label="optimum eksak")
        ax.set_title(f"Konvergensi GA - {sc}", fontsize=10); ax.set_xlabel("generasi"); ax.set_ylabel("fitness terbaik (rata-rata 5 seed)")
        ax.grid(alpha=.3); ax.legend(fontsize=7)
    fig.tight_layout(); fig.savefig(FIG / "gambar6_ga_konvergensi.png", dpi=130); plt.close(fig)
    # tambahan: 30 seed agar perbandingan antar konfigurasi tidak bergantung pada 5 seed saja
    print("\nTambahan: 30 seed (100-129) per konfigurasi, untuk perbandingan yang lebih andal")
    rows2 = []
    print(f"{'Skenario':15}{'Konfigurasi':33}{'Rata2':>8}{'Std':>7}{'#opt':>7}")
    for sc in SCEN:
        for nm, ov in combos.items():
            f_ = [run_ga(labels, cost_astar, prio[sc], {**P, **ov}, seed=s)["fitness"] for s in range(100, 130)]
            hit = sum(abs(v - opt[sc]) < 1e-9 for v in f_)
            print(f"{sc:15}{nm:33}{st.mean(f_):8.2f}{st.pstdev(f_):7.2f}{hit:>5}/30")
            rows2.append([sc, nm, round(st.mean(f_), 2), round(st.pstdev(f_), 3), hit])
    save_csv("tabel8a_ga_30seed.csv", ["skenario", "konfigurasi", "rata2", "std", "seed_optimum_dari_30"], rows2)
    # ablasi: ubah SATU parameter dari K2 (K4 mengubah tiga parameter sekaligus sehingga tidak bisa dipisahkan)
    print("\nAblasi (30 seed): K2 dengan HANYA satu parameter diubah")
    abl = {"K2 (acuan)": {}, "K2 tanpa elitism (e0)": dict(elitism=0),
           "K2 mutasi 0.5": dict(p_mutasi=0.5), "K2 crossover 0.6": dict(p_crossover=0.6)}
    rows3 = []
    print(f"{'Skenario':15}{'Varian':26}{'Rata2':>8}{'Std':>7}{'#opt':>7}")
    base = combos["K2 pop60 g150 pc0.9 pm0.2 e2"]
    for sc in SCEN:
        for nm, ov in abl.items():
            f_ = [run_ga(labels, cost_astar, prio[sc], {**P, **base, **ov}, seed=s)["fitness"] for s in range(100, 130)]
            hit = sum(abs(v - opt[sc]) < 1e-9 for v in f_)
            print(f"{sc:15}{nm:26}{st.mean(f_):8.2f}{st.pstdev(f_):7.2f}{hit:>5}/30")
            rows3.append([sc, nm, round(st.mean(f_), 2), round(st.pstdev(f_), 3), hit])
    save_csv("tabel8b_ga_ablasi.csv", ["skenario", "varian", "rata2", "std", "seed_optimum_dari_30"], rows3)


# =====================================================================================
def exp_ga_bf():
    n = P["jumlah_tujuan_brute_force"]; sub = labels[:n]
    print("\n" + "=" * 90 + f"\nV.4 GA vs BRUTE FORCE ({n} tujuan: {J(sub)}, {math.factorial(n)} permutasi)\n" + "=" * 90)
    rows = []
    for sc in SCEN:
        bf = brute_force(sub, cost_astar, prio[sc], P["alpha"], P["beta"])
        gas = [run_ga(sub, cost_astar, prio[sc], P, seed=s) for s in SEEDS]
        hit = sum(abs(g["fitness"] - bf["fitness"]) < 1e-9 for g in gas); gb = min(gas, key=lambda r: r["fitness"])
        gap = (st.mean(g["fitness"] for g in gas) - bf["fitness"]) / bf["fitness"] * 100; tga = st.mean(g["time_s"] for g in gas)
        print(f"{sc:14} brute: {J(bf['order'])} F={bf['fitness']:.2f} ({bf['time_s']:.3f}s) | GA terbaik: {J(gb['order'])} F={gb['fitness']:.2f} "
              f"| optimum {hit}/5 seed | selisih rata2 {gap:.2f}% | GA {tga:.3f}s/run")
        rows.append([sc, J(bf["order"]), round(bf["fitness"], 2), round(bf["time_s"], 3), J(gb["order"]), round(gb["fitness"], 2), hit, round(gap, 3), round(tga, 3)])
    save_csv("tabel9_ga_vs_bruteforce.csv", ["skenario", "urutan_bf", "fitness_bf", "waktu_bf_s", "urutan_ga", "fitness_ga", "seed_optimum_dari_5", "selisih_rata2_persen", "waktu_ga_s"], rows)
    print("\nPembanding aturan sederhana (10 rak, fitness):")
    rows = []
    for sc in SCEN:
        g = min((run_ga(labels, cost_astar, prio[sc], P, seed=s) for s in SEEDS), key=lambda r: r["fitness"])
        for nm, od in {"GA (terbaik 5 seed)": g["order"], "Tujuan terdekat": nearest_neighbor(labels, cost_astar), "Prioritas tertinggi": priority_first(labels, prio[sc])}.items():
            fv, tot, wd = evaluate(od, cost_astar, prio[sc], P["alpha"], P["beta"])
            rows.append([sc, nm, J(od), round(fv, 2), tot, round(wd, 2)]); print(f"  {sc:14}{nm:22}{J(od):12} F={fv:7.2f} biaya={tot:>4} ket.berbobot={wd:7.2f}")
    save_csv("tabel10_ga_vs_aturan_sederhana.csv", ["skenario", "metode", "urutan", "fitness", "biaya", "keterlambatan_berbobot"], rows)


# =====================================================================================
def exp_planner():
    print("\n" + "=" * 90 + "\nPERBANDINGAN PLANNER PADA LEVEL MISI PENUH (fuzzy + GA seed 0)\n" + "=" * 90)
    rows = []
    print(f"{'Skenario':15}{'Planner':8}{'Biaya':>6}{'Langkah':>8}{'Diperiksa':>10}  Urutan")
    for sc in SCEN:
        for al in ALGS:
            r = plan_mission(env, fz, al, copy.deepcopy(env.scenario(sc)), P, 0)
            steps, exm = sum(l["langkah"] for l in r["legs"]), sum(l["diperiksa"] for l in r["legs"])
            rows.append([sc, al, r["cost"], steps, exm, J(r["order"])]); print(f"{sc:15}{al:8}{r['cost']:>6}{steps:>8}{exm:>10}  {J(r['order'])}")
    save_csv("tabel11_planner_misi.csv", ["skenario", "planner", "biaya", "langkah", "diperiksa_total", "urutan"], rows)
    fig, ax = plt.subplots(1, 2, figsize=(11, 3.8)); x = np.arange(len(SCEN)); w = .27
    for i, al in enumerate(ALGS):
        ax[0].bar(x + (i - 1) * w, [r[2] for r in rows if r[1] == al], w, label=al)
        ax[1].bar(x + (i - 1) * w, [r[4] for r in rows if r[1] == al], w, label=al)
    for a_, t in zip(ax, ["Total biaya misi", "Total simpul diperiksa"]):
        a_.set_xticks(x); a_.set_xticklabels(SCEN); a_.set_title(t); a_.legend(); a_.grid(axis="y", alpha=.3)
    fig.tight_layout(); fig.savefig(FIG / "tambahan_planner_misi.png", dpi=130); plt.close(fig)


# =====================================================================================
def exp_beta():
    print("\n" + "=" * 90 + "\nPENGARUH FUZZY & SENSITIVITAS BOBOT beta (optimum eksak DP, 10 rak)\n" + "=" * 90)
    betas = [0, 0.25, 0.5, 1, 2, 5, 10]; rows = []; base = {}
    print(f"{'Skenario':15}{'beta':>6}{'Biaya':>6}{'Ket.berbobot':>14}  {'Urutan':12}beda dari beta=0?")
    for sc in SCEN:
        for b in betas:
            d = dp_optimal(labels, cost_astar, prio[sc], P["alpha"], b)
            base.setdefault(sc, J(d["order"])) if b == 0 else None
            diff = J(d["order"]) != base[sc]
            rows.append([sc, b, d["cost"], round(d["wdelay"], 2), J(d["order"]), diff])
            print(f"{sc:15}{b:>6}{d['cost']:>6}{d['wdelay']:>14.2f}  {J(d['order']):12}{'YA' if diff else '-'}")
    ordb = {b: {sc: next(r[4] for r in rows if r[0] == sc and r[1] == b) for sc in SCEN} for b in betas}
    print("\nUrutan kedua skenario berbeda satu sama lain pada beta:", [b for b in betas if len(set(ordb[b].values())) > 1])
    save_csv("tabel6_sensitivitas_beta.csv", ["skenario", "beta", "biaya", "keterlambatan_berbobot", "urutan_optimum", "beda_dari_beta0"], rows)
    fig, ax = plt.subplots(1, 2, figsize=(11, 3.8)); xs = range(len(betas))
    for sc in SCEN:
        ax[0].plot(xs, [r[2] for r in rows if r[0] == sc], "o-", label=sc)
        ax[1].plot(xs, [r[3] for r in rows if r[0] == sc], "o-", label=sc)
    for a_, t in zip(ax, ["Biaya perjalanan total", "Keterlambatan berbobot prioritas"]):
        a_.set_xticks(list(xs)); a_.set_xticklabels(betas); a_.set_xlabel("beta"); a_.set_title(t); a_.legend(); a_.grid(alpha=.3)
    fig.tight_layout(); fig.savefig(FIG / "tambahan_sensitivitas_beta.png", dpi=130); plt.close(fig)


if __name__ == "__main__":
    t0 = time.perf_counter()
    for fn in (exp_search, exp_fuzzy, exp_ga_params, exp_ga_bf, exp_planner, exp_beta):
        fn()
    print(f"\nSelesai dalam {time.perf_counter() - t0:.1f} detik. Hasil tersimpan di folder hasil/:")
    for d in (TAB, FIG):
        for f in sorted(os.listdir(d)):
            print(f"  - {d.name}/{f}")
    print("  - log_eksperimen.txt")
