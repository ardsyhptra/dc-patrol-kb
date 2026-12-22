"""Tahap 5 - Pipeline terpadu:  masukan sensor -> FUZZY (prioritas) -> PENCARIAN (biaya antar rak)
-> GA (urutan kunjungan) -> rute lengkap robot."""
from .ga import build_cost_matrix, run_ga


def plan_mission(env, fz, algo, readings, ga_params, seed=None):
    prio = fz.priorities(readings)                                   # 1) fuzzy
    cost, paths, exam = build_cost_matrix(env, algo, with_stats=True)  # 2) pencarian jalur
    labels = sorted(env.targets)
    ga = run_ga(labels, cost, prio, ga_params, seed)                 # 3) GA
    legs, route, prev = [], [env.start], "S"
    for k in ga["order"]:
        seg = paths[(prev, k)]
        legs.append({"dari": prev, "ke": k, "langkah": len(seg) - 1,
                     "biaya": cost[(prev, k)], "diperiksa": exam[(prev, k)]})
        route += seg[1:]
        prev = k
    assert sum(l["biaya"] for l in legs) == ga["cost"]               # konsistensi biaya
    return {"algo": algo.upper(), "readings": readings, "priorities": prio, "order": ga["order"],
            "ga": ga, "legs": legs, "route": route, "paths": paths, "cost": ga["cost"]}


def format_report(res, scenario_name=""):
    g = res["ga"]
    out = [f"=== HASIL MISI | planner={res['algo']} | skenario={scenario_name} ===",
           "Urutan kunjungan : S -> " + " -> ".join(res["order"]),
           "", f"{'Rak':4}{'Suhu':>6}{'Beban':>7}{'Prioritas':>11}   (urut kunjungan)"]
    for k in res["order"]:
        r = res["readings"][k]
        out.append(f"{k:4}{r['suhu']:>6}{r['beban']:>7}{res['priorities'][k]:>11.1f}")
    out += ["", f"{'Leg':8}{'Langkah':>8}{'Biaya':>7}{'Diperiksa':>10}"]
    for l in res["legs"]:
        out.append(f"{l['dari']+'->'+l['ke']:8}{l['langkah']:>8}{l['biaya']:>7}{l['diperiksa']:>10}")
    out += ["", f"Total langkah={sum(l['langkah'] for l in res['legs'])}  total biaya={res['cost']}  "
                f"simpul diperiksa (pencarian)={sum(l['diperiksa'] for l in res['legs'])}",
            f"Fitness GA={g['fitness']:.2f}  keterlambatan berbobot={g['wdelay']:.2f}  waktu GA={g['time_s']:.2f}s"]
    return "\n".join(out)
