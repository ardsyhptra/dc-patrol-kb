"""DC-Patrol - program utama (Tahap 5).
Menu interaktif:   python main.py
Sekali jalan:      python main.py --run --algo ASTAR --scenario darurat_panas --save hasil.png
Opsi: --set B=45,80 (ubah suhu,beban rak B)  --toggle 9,10 (balik rintangan di sel baris,kolom)  --seed N  --animate
"""
import argparse
import copy
import sys

import matplotlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ap = argparse.ArgumentParser(description="DC-Patrol: BFS/Greedy/A* + Fuzzy + GA")
ap.add_argument("--run", action="store_true", help="jalankan sekali tanpa menu")
ap.add_argument("--config", default=str(ROOT / "config" / "config.json"))
ap.add_argument("--algo", default="ASTAR", choices=["BFS", "GREEDY", "ASTAR"])
ap.add_argument("--scenario", default=None)
ap.add_argument("--set", action="append", default=[], metavar="RAK=SUHU,BEBAN")
ap.add_argument("--toggle", action="append", default=[], metavar="BARIS,KOLOM")
ap.add_argument("--seed", type=int, default=None)
ap.add_argument("--save", default=None, help="simpan gambar (tanpa membuka jendela)")
ap.add_argument("--animate", action="store_true")
args = ap.parse_args()
if args.save:
    matplotlib.use("Agg")

import matplotlib.pyplot as plt
from dcpatrol import visual
from dcpatrol.environment import Environment
from dcpatrol.fuzzy import FuzzySystem
from dcpatrol.pipeline import format_report, plan_mission
from dcpatrol.search import run as run_search


def toggle_obstacle(env, r, c):
    """Balik sel antara rintangan '#' dan lorong '.'; batalkan jika peta jadi tidak valid."""
    if not env.in_bounds((r, c)):
        return "Sel di luar peta."
    ch = env.grid[r][c]
    if ch == "S" or ch.isupper():
        return "Tidak bisa mengubah titik awal/tujuan."
    env.grid[r][c] = "." if ch in env.blocked else "#"
    try:
        env.validate()
    except ValueError as e:
        env.grid[r][c] = ch
        return f"Dibatalkan, peta jadi tidak valid:\n{e}"
    return f"Sel ({r},{c}): '{ch}' -> '{env.grid[r][c]}'"


def apply_set(readings, spec, fz):
    k, v = spec.split("=")
    t, b = (float(x) for x in v.split(","))
    k = k.strip().upper()
    if k not in readings:
        raise ValueError(f"Rak {k} tidak ada.")
    readings[k] = {"suhu": t, "beban": b}
    return k, t, b


def do_run(env, fz, st, animate=False, save=None):
    res = plan_mission(env, fz, st["algo"], st["readings"], env.cfg["ga"], st["seed"])
    print(format_report(res, st["scenario"]))
    fig = visual.draw_mission(env, res, st["scenario"])
    if save:
        fig.savefig(save, dpi=120); print(f"\nGambar disimpan: {save}")
    else:
        plt.show(block=False) if animate else plt.show()
    if animate and not save:
        af = visual.animate_route(env, res, st["scenario"]); plt.show()
    return res


def menu(env, fz, st):
    while True:
        print(f"\n--- DC-Patrol | planner={st['algo']} | skenario={st['scenario']} | seed GA={st['seed']} ---")
        print("1 Pilih algoritma pencarian (BFS/GREEDY/ASTAR)    6 Jalankan misi")
        print("2 Pilih skenario sensor                            7 Jalankan misi + animasi robot")
        print("3 Ubah masukan fuzzy satu rak                      8 Bandingkan BFS/Greedy/A* (1 pasang titik)")
        print("4 Lihat masukan & prioritas fuzzy saat ini         9 Ubah seed GA")
        print("5 Ubah rintangan (balik sel '#' <-> '.')           0 Keluar")
        try:
            ch = input("Pilihan: ").strip()
        except EOFError:
            return
        try:
            if ch == "1":
                a = input("Algoritma [BFS/GREEDY/ASTAR]: ").strip().upper()
                st["algo"] = a if a in ("BFS", "GREEDY", "ASTAR") else st["algo"]
            elif ch == "2":
                print("Skenario:", ", ".join(env.cfg["scenarios"]))
                s = input("Nama skenario: ").strip()
                if s in env.cfg["scenarios"]:
                    st["scenario"], st["readings"] = s, copy.deepcopy(env.scenario(s))
            elif ch == "3":
                print(apply_set(st["readings"], input("Format RAK=SUHU,BEBAN (mis. B=45,90): "), fz))
            elif ch == "4":
                pr = fz.priorities(st["readings"])
                for k in sorted(pr):
                    r = st["readings"][k]
                    print(f"  {k}: suhu={r['suhu']:>5} beban={r['beban']:>5} -> prioritas {pr[k]:.1f}")
            elif ch == "5":
                r, c = (int(x) for x in input("Baris,kolom (mis. 9,10): ").split(","))
                print(toggle_obstacle(env, r, c))
            elif ch in ("6", "7"):
                do_run(env, fz, st, animate=(ch == "7"))
            elif ch == "8":
                a, b = input("Dari,ke (mis. S,E): ").upper().replace(" ", "").split(",")
                pos = {"S": env.start, **env.targets}
                print(f"{'Algo':8}{'Langkah':>8}{'Biaya':>7}{'Diperiksa':>10}{'Waktu(ms)':>11}")
                for al in ("BFS", "GREEDY", "ASTAR"):
                    r = run_search(env, al, pos[a], pos[b], repeats=10)
                    print(f"{al:8}{r['steps']:>8}{r['cost']:>7}{r['examined']:>10}{r['time_ms']:>11.3f}")
            elif ch == "9":
                st["seed"] = int(input("Seed: "))
            elif ch == "0":
                return
        except (ValueError, KeyError) as e:
            print("Masukan tidak valid:", e)


def main():
    env = Environment(args.config)
    fz = FuzzySystem(env.cfg)
    scen = args.scenario or env.cfg["active_scenario"]
    st = {"algo": args.algo, "scenario": scen, "readings": copy.deepcopy(env.scenario(scen)),
          "seed": args.seed if args.seed is not None else env.cfg["ga"]["seed"]}
    for t in args.toggle:
        print(toggle_obstacle(env, *(int(x) for x in t.split(","))))
    for s in args.set:
        print("Masukan diubah:", apply_set(st["readings"], s, fz))
    if args.run or args.save:
        do_run(env, fz, st, animate=args.animate, save=args.save)
    else:
        menu(env, fz, st)


if __name__ == "__main__":
    main()
