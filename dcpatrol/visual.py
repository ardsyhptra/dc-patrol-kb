"""Tahap 5 - Visualisasi Matplotlib: peta + rute, prioritas fuzzy, konvergensi GA, animasi robot."""
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.animation import FuncAnimation
from matplotlib.colors import ListedColormap

CODE = {".": 0, "c": 1, "h": 2, "#": 3}
CMAP = ListedColormap(["#f4f4f0", "#f2c94c", "#eb5757", "#333333"])


def _draw_map(ax, env):
    ax.imshow([[CODE.get(ch, 0) for ch in row] for row in env.grid], cmap=CMAP, vmin=0, vmax=3)
    ax.set_xticks([x - .5 for x in range(env.width + 1)], minor=True)
    ax.set_yticks([y - .5 for y in range(env.height + 1)], minor=True)
    ax.grid(which="minor", color="#cccccc", lw=.5)
    ax.set_xticks(range(env.width)); ax.set_yticks(range(env.height)); ax.tick_params(labelsize=6, length=0)


def _markers(ax, env, order=None):
    ax.text(env.start[1], env.start[0], "S", ha="center", va="center", color="white", fontweight="bold",
            bbox=dict(boxstyle="circle", fc="#2f80ed", ec="none"), zorder=5)
    for k, (r, c) in env.targets.items():
        ax.text(c, r, k, ha="center", va="center", color="white", fontweight="bold", fontsize=9,
                bbox=dict(boxstyle="circle", fc="#27ae60", ec="none"), zorder=5)
        if order and k in order:
            ax.text(c + .45, r - .45, str(order.index(k) + 1), fontsize=7, ha="center", va="center",
                    bbox=dict(boxstyle="round,pad=.15", fc="white", ec="#555"), zorder=6)


def draw_mission(env, res, scenario_name=""):
    fig = plt.figure(figsize=(13.5, 6.8))
    gs = fig.add_gridspec(2, 2, width_ratios=[1.3, 1])
    ax = fig.add_subplot(gs[:, 0]); axp = fig.add_subplot(gs[0, 1]); axc = fig.add_subplot(gs[1, 1])
    _draw_map(ax, env)
    legs = list(zip(["S"] + res["order"][:-1], res["order"]))
    cm = plt.get_cmap("viridis")
    for i, key in enumerate(legs):
        p = res["paths"][key]
        ax.plot([q[1] for q in p], [q[0] for q in p], color=cm(i / max(1, len(legs) - 1)), lw=2.4, alpha=.9, zorder=3)
    _markers(ax, env, res["order"])
    ax.set_title(f"{env.cfg['judul']}\nplanner={res['algo']} | skenario={scenario_name} | biaya={res['cost']} "
                 f"| fitness={res['ga']['fitness']:.1f}", fontsize=9)
    # prioritas fuzzy (urut kunjungan)
    ks = res["order"]; vals = [res["priorities"][k] for k in ks]
    axp.bar(ks, vals, color=plt.get_cmap("RdYlGn_r")(np.array(vals) / 100))
    for x, v in zip(ks, vals):
        axp.text(x, v + 1, f"{v:.0f}", ha="center", fontsize=7)
    axp.set_ylim(0, 105); axp.set_title("Prioritas fuzzy (sesuai urutan kunjungan)", fontsize=9); axp.grid(axis="y", alpha=.3)
    # konvergensi GA
    axc.plot(res["ga"]["hist_best"], label="terbaik"); axc.plot(res["ga"]["hist_mean"], "--", label="rata-rata populasi")
    axc.set_title("Konvergensi GA", fontsize=9); axc.set_xlabel("generasi"); axc.set_ylabel("fitness")
    axc.grid(alpha=.3); axc.legend(fontsize=7)
    fig.tight_layout()
    return fig


def animate_route(env, res, scenario_name="", interval=70):
    fig, ax = plt.subplots(figsize=(7.5, 7.5))
    _draw_map(ax, env); _markers(ax, env, res["order"])
    route = res["route"]
    trail, = ax.plot([], [], color="#2f80ed", lw=2.2, zorder=3)
    robot, = ax.plot([], [], "o", ms=11, color="#2f80ed", mec="white", mew=1.5, zorder=7)
    done = ax.text(0.01, 1.01, "", transform=ax.transAxes, fontsize=9)
    targets = {v: k for k, v in env.targets.items()}

    def update(i):
        trail.set_data([p[1] for p in route[:i + 1]], [p[0] for p in route[:i + 1]])
        robot.set_data([route[i][1]], [route[i][0]])
        visited = [targets[p] for p in route[:i + 1] if p in targets]
        done.set_text(f"planner={res['algo']} | skenario={scenario_name} | langkah {i}/{len(route)-1} | diperiksa: {''.join(dict.fromkeys(visited))}")
        return trail, robot, done
    anim = FuncAnimation(fig, update, frames=len(route), interval=interval, blit=False, repeat=False)
    fig._anim = anim   # jaga referensi agar tidak dibuang
    return fig
