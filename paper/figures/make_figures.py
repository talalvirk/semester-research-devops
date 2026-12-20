"""Generate manuscript figures from the experiment outputs reported in Colab
(notebook 03_Baseline_Random_Forest, cells 4-10). Values are copied from those
outputs; nothing is simulated."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

C1, C2, C3 = "#257de0", "#f47230", "#00b894"   # E1, E2, E3d (validated slots 1-3)
GRAY, TXT, TXT2 = "#9c9c9c", "#191919", "#666666"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8, "axes.edgecolor": "#cccccc",
                     "axes.labelcolor": TXT, "xtick.color": TXT2, "ytick.color": TXT2,
                     "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.color": "#ececec", "grid.linewidth": 0.6,
                     "axes.axisbelow": True, "legend.frameon": False})

def save(fig, name):
    fig.savefig(f"{name}.pdf", bbox_inches="tight")
    fig.savefig(f"{name}.png", dpi=200, bbox_inches="tight")
    plt.close(fig)

# Fig 1: random split vs spatial block CV
metrics = ["Accuracy", "Balanced acc.", "ROC-AUC"]
rand = {"E1": [0.9308, 0.9309, 0.9815], "E2": [0.9318, 0.9319, 0.9816]}
spat = {"E1": [0.6711, 0.6152, 0.6836], "E2": [0.6694, 0.6140, 0.6534], "E3d": [0.6004, 0.5830, 0.6411]}
spat_sd = {"E1": [0.1119, 0.0893, 0.1252], "E2": [0.1082, 0.0878, 0.1474], "E3d": [0.1408, 0.1369, 0.1863]}
fig, axes = plt.subplots(1, 2, figsize=(7.0, 2.6), sharey=True)
x = np.arange(3); w = 0.26
for ax, data, title, sd in [(axes[0], rand, "Random 70/30 split (n_test = 29,938)", None),
                            (axes[1], spat, "Spatial block 5-fold CV (mean ± SD)", spat_sd)]:
    keys = list(data)
    for i, k in enumerate(keys):
        col = {"E1": C1, "E2": C2, "E3d": C3}[k]
        off = (i - (len(keys) - 1) / 2) * w
        ax.bar(x + off, data[k], w - 0.03, color=col, label=k,
               yerr=None if sd is None else sd[k], error_kw=dict(ecolor=TXT2, lw=0.8, capsize=2))
    ax.set_xticks(x, metrics); ax.set_title(title, fontsize=8.5, color=TXT); ax.set_ylim(0.4, 1.02)
axes[0].set_ylabel("Score")
axes[1].legend(["E1 raw wind/aspect", "E2 engineered", "E3d no wind/aspect"], loc="upper right", fontsize=7)
save(fig, "fig_random_vs_spatial")

# Fig 2: per-fold accuracy vs majority-class baseline
folds = np.arange(1, 6)
maj = [0.7943, 0.6548, 0.6135, 0.5117, 0.5749]
acc = {"E1": [0.7788, 0.7892, 0.6150, 0.6458, 0.5269], "E2": [0.7735, 0.7802, 0.6211, 0.6472, 0.5250],
       "E3d": [0.4024, 0.7992, 0.5920, 0.6195, 0.5892]}
fig, ax = plt.subplots(figsize=(7.0, 2.6))
hs = []
for i, (k, col) in enumerate([("E1", C1), ("E2", C2), ("E3d", C3)]):
    hs.append(ax.bar(folds + (i - 1) * w, acc[k], w - 0.03, color=col))
for f, m in zip(folds, maj):
    ax.hlines(m, f - 0.45, f + 0.45, color=TXT, lw=1.2, linestyles="--")
hs.append(ax.plot([], [], color=TXT, ls="--", lw=1.2)[0])
ax.set_xticks(folds, [f"Fold {f}\n(dmg share {s:.2f})" for f, s in
                      zip(folds, [0.794, 0.655, 0.387, 0.488, 0.425])])
ax.set_ylabel("Accuracy"); ax.set_ylim(0.3, 0.9)
ax.legend(hs, ["E1 raw wind/aspect", "E2 engineered", "E3d no wind/aspect", "Majority-class baseline"],
          ncol=4, loc="upper center", bbox_to_anchor=(0.5, 1.16), fontsize=7)
save(fig, "fig_spatial_folds")

# Fig 3: ablation (random split), change vs full E2
names = ["−Wind_U", "−Wind_V", "−Wind_Slope_Alignment", "−all three"]
d_acc = [0.0000, 0.0002, 0.0004, -0.0006]
d_auc = [-0.0002, -0.0001, -0.0002, -0.0007]
fig, ax = plt.subplots(figsize=(3.4, 2.4))
y = np.arange(4); h = 0.36
ax.barh(y - h / 2, np.array(d_acc) * 100, h - 0.04, color=C1, label="Δ accuracy (pp)")
ax.barh(y + h / 2, np.array(d_auc) * 100, h - 0.04, color=C2, label="Δ ROC-AUC (×100)")
ax.axvline(0, color=TXT2, lw=0.8)
ax.set_yticks(y, names); ax.invert_yaxis(); ax.set_xlabel("Change vs. full E2")
ax.legend(fontsize=7, loc="upper center", bbox_to_anchor=(0.4, 1.2), ncol=2)
save(fig, "fig_ablation")

# Fig 4: permutation importance top features
e1 = {"CBFR": .08830, "tdmean": .01267, "WS10m": .01004, "Srad": .00800, "WD": .00627, "MinRH": .00611,
      "Elevation": .00587, "Tmin": .00463, "MaxRH": .00438, "BuildYear": .00291, "Tmax": .00281, "Aspect": .00048}
e2 = {"CBFR": .08775, "tdmean": .01392, "Srad": .00706, "Wind_U": .00679, "Elevation": .00623, "Tmin": .00520,
      "Wind_V": .00520, "MinRH": .00507, "MaxRH": .00393, "BuildYear": .00290, "Tmax": .00257,
      "Wind_Slope_Alignment": .00032}
wind = {"WS10m", "WD", "Aspect", "Wind_U", "Wind_V", "Wind_Slope_Alignment"}
fig, axes = plt.subplots(1, 2, figsize=(7.0, 3.0), gridspec_kw={"wspace": 0.75})
for ax, d, title in [(axes[0], e1, "E1 (raw wind/aspect)"), (axes[1], e2, "E2 (engineered)")]:
    ks = list(d)[::-1]; vals = [d[k] for k in ks]
    cols = [C2 if k in wind else C1 for k in ks]
    ax.barh(ks, vals, color=cols, height=0.7)
    ax.set_xscale("log"); ax.set_xlim(2e-4, 0.15)
    ax.set_title(title, fontsize=8.5, color=TXT); ax.set_xlabel("Mean drop in ROC-AUC (log scale)")
from matplotlib.patches import Patch
axes[1].legend(handles=[Patch(color=C2, label="Wind / aspect feature"), Patch(color=C1, label="Other feature")],
               loc="upper center", bbox_to_anchor=(-0.45, -0.2), ncol=2, fontsize=7)
save(fig, "fig_permutation_importance")

# Fig 5: per-grid skill (E1 accuracy minus majority baseline), grid cells with n >= 500
grid = [("-122_39",29292,.794,.779,.773),("-123_38",22957,.655,.789,.780),("-121_38",5699,.625,.779,.777),
("-123_37",4786,.658,.788,.789),("-120_37",4428,.717,.588,.578),("-123_40",4036,.712,.403,.379),
("-119_34",3765,.700,.464,.531),("-118_33",3336,.757,.233,.235),("-121_40",3036,.623,.488,.504),
("-120_34",2902,.597,.486,.438),("-122_40",1853,.641,.649,.649),("-119_35",1670,.532,.722,.716),
("-118_34",1431,.783,.730,.698),("-121_39",1148,.713,.575,.582),("-123_41",1103,.679,.510,.590),
("-122_37",919,.682,.332,.421),("-124_39",913,.806,.857,.876),("-119_36",818,.682,.685,.692),
("-122_36",736,.694,.773,.780),("-117_33",722,.713,.555,.450),("-117_32",648,.711,.793,.747),
("-124_40",581,.585,.503,.506),("-123_39",504,.720,.770,.796)]
from matplotlib.colors import TwoSlopeNorm, LinearSegmentedColormap
cmap = LinearSegmentedColormap.from_list("div", ["#c8412b", "#f0f0f0", "#1f6fc4"])
norm = TwoSlopeNorm(vmin=-0.55, vcenter=0, vmax=0.25)
fig, ax = plt.subplots(figsize=(3.6, 3.8))
for gid, n, mj, a1, a2 in grid:
    lon, lat = map(int, gid.split("_"))
    ax.add_patch(plt.Rectangle((lon, lat), 1, 1, facecolor=cmap(norm(a1 - mj)), edgecolor="white", lw=1.5))
    ax.text(lon + 0.5, lat + 0.5, f"{a1-mj:+.2f}\nn={n/1000:.1f}k", ha="center", va="center", fontsize=5.2, color=TXT)
ax.set_xlim(-125, -116); ax.set_ylim(32, 42); ax.set_aspect("equal")
ax.set_xlabel("Longitude (°)"); ax.set_ylabel("Latitude (°)"); ax.grid(False)
sm = plt.cm.ScalarMappable(cmap=cmap, norm=norm)
cb = fig.colorbar(sm, ax=ax, shrink=0.7); cb.set_label("E1 accuracy − majority baseline", fontsize=7)
save(fig, "fig_grid_skill")

# Fig 6: concept of wind-slope alignment
fig, axes = plt.subplots(1, 3, figsize=(7.0, 2.3))
cases = [("Downslope wind\nalignment = +1", 90, 90), ("Cross-slope wind\nalignment ≈ 0", 0, 90),
         ("Upslope wind\nalignment = −1", 270, 90)]
for ax, (title, toward, aspect) in zip(axes, cases):
    ax.set_xlim(-1.4, 1.4); ax.set_ylim(-1.4, 1.4); ax.set_aspect("equal"); ax.axis("off")
    for deg, col, off in [(aspect, C3, -0.12), (toward, C1, 0.12)]:
        r = np.radians(deg)
        px, py = off * np.cos(r), -off * np.sin(r)   # perpendicular offset so arrows never overlap
        ax.annotate("", xy=(np.sin(r) + px, np.cos(r) + py), xytext=(px, py),
                    arrowprops=dict(arrowstyle="-|>", color=col, lw=2))
    ax.text(0, 1.3, "N", ha="center", color=TXT2, fontsize=7)
    ax.set_title(title, fontsize=8, color=TXT)
axes[1].legend(handles=[Patch(color=C3, label="Downslope direction (LANDFIRE Aspect)"),
                        Patch(color=C1, label="Wind travel direction from gridMET WD")],
               loc="lower center", bbox_to_anchor=(0.5, -0.32), ncol=2, fontsize=7)
save(fig, "fig_alignment_concept")
print("figures written")
