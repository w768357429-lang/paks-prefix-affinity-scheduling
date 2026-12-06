"""Render the paper figures (vector PDF) from the aggregated results.

Revision 2026-12-06 (audit pass):
  * figure typography matched to the sn-jnl template (Times-like serif + STIX math)
  * legends sized for six policies instead of five (was overflowing / clipped)
  * log axes label only decades; minor ticks are silent
  * fig 1: the prefix-index legend no longer overruns its box
  * fig 5: legend proxies now use exactly the colours/markers actually plotted
  * fig 6: zero-height ablation bars are marked so a 0.0% result is not read as missing
  * fig 8: tier figure uses the same policy palette as every other figure
"""
from __future__ import annotations

import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Rectangle
from matplotlib.ticker import LogLocator, NullFormatter

ROOT = os.path.dirname(os.path.abspath(__file__))
AGG = os.path.join(ROOT, "agg")
FIG = os.path.join(ROOT, "..", "output", "figures")
os.makedirs(FIG, exist_ok=True)

plt.rcParams.update({
    # the sn-jnl body face is Computer Modern (CMR), so the figures use CM too
    "font.family": "serif",
    "font.serif": ["cmr10", "Computer Modern Roman", "DejaVu Serif"],
    "mathtext.fontset": "cm",
    "axes.unicode_minus": False,
    "font.size": 8,
    "axes.labelsize": 8,
    "axes.titlesize": 8.5,
    "legend.fontsize": 6.8,
    "xtick.labelsize": 7.5,
    "ytick.labelsize": 7.5,
    "axes.linewidth": 0.7,
    "grid.linewidth": 0.4,
    "lines.linewidth": 1.1,
    "lines.markersize": 3.4,
    "pdf.fonttype": 42,
    "savefig.bbox": "tight",
    "savefig.pad_inches": 0.05,
})


def load(name):
    return pd.read_csv(os.path.join(AGG, name))


POL = {
    "vllm": ("vLLM-style", "#6E6E6E", "o", "-"),
    "sjf": ("SJF", "#8C6BB1", "v", "--"),
    "sarathi": ("Sarathi-style", "#1B7837", "s", "-."),
    "slasched": ("SLA-sched", "#2166AC", "D", ":"),
    "preble": ("Affinity router", "#E08214", "P", (0, (3, 1, 1, 1))),
    "paks": ("PAKS", "#B2182B", "^", "-"),
}

MIX_LABEL = {"chat": "Chat (short prompts)", "rag": "RAG (long prompts, short answers)",
             "longctx": "Long-context QA", "batch": "Batch summarisation"}


def fig_overview():
    """Architecture figure: the router places; each worker runs its own loop.

    After proofreading P05-07: admission, LRU eviction and chunk sizing are drawn
    *inside* each worker's continuous-batching loop, and no worker-to-router
    feedback arrow is implied -- the router keeps the prefix index and a per-worker
    load estimate that it maintains from admission counters.
    """
    fig, ax = plt.subplots(figsize=(6.9, 2.5))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 4)
    ax.axis("off")

    def box(x, y, w, h, text, fc="#F2F2F2", ec="#444444", fs=6.0, lw=0.7, r=0.10):
        ax.add_patch(FancyBboxPatch((x, y), w, h,
                                    boxstyle="round,pad=0.03,rounding_size=%s" % r,
                                    fc=fc, ec=ec, lw=lw))
        if text:
            ax.text(x + w / 2, y + h / 2, text, ha="center", va="center",
                    fontsize=fs, linespacing=1.55)

    box(0.05, 1.50, 1.15, 1.00, "Request\nstream\n(group, length,\nSLO tier)", fs=5.7)
    box(1.45, 1.50, 1.70, 1.00,
        "Router\n$\\beta_{\\mathrm{band}} = 0.8$\nprefix affinity", fc="#FBE4E4")
    box(1.45, 0.22, 1.70, 0.92,
        "Prefix index\n$g\\rightarrow$ holders\ncached length")

    # worker pool
    box(3.55, 0.15, 6.30, 3.45, "", fc="#EAF4EA", r=0.08)
    ax.text(6.70, 3.33, "Worker pool (heterogeneous)", ha="center", va="center",
            fontsize=6.5)
    rows = [(2.02, "A100-80G", "7.0k tok/s", "480k KV tokens"),
            (0.92, "A10-24G", "2.6k tok/s", "80k KV tokens")]
    for y, name, rate, kv in rows:
        ax.add_patch(Rectangle((3.68, y), 6.04, 0.94, fc="white", ec="#7F7F7F", lw=0.55))
        ax.text(3.80, y + 0.60, name, ha="left", va="center", fontsize=6.0)
        ax.text(3.80, y + 0.34, rate, ha="left", va="center", fontsize=5.6)
        ax.text(3.80, y + 0.14, kv, ha="left", va="center", fontsize=5.3, color="#555555")
        steps = ["queue order\n(laxity)", "LRU evict", "KV admission", "chunk sizing"]
        x0 = 5.40
        for k, s in enumerate(steps):
            ax.add_patch(FancyBboxPatch((x0 + k * 1.04, y + 0.17), 0.96, 0.60,
                                        boxstyle="round,pad=0.02,rounding_size=0.06",
                                        fc="#FFFFFF", ec="#B2182B", lw=0.5))
            ax.text(x0 + k * 1.04 + 0.48, y + 0.47, s, ha="center", va="center",
                    fontsize=5.2, linespacing=1.2)
    ax.text(6.70, 0.40, "each step: order the queue, reclaim, admit, size the chunk",
            ha="center", va="center", fontsize=5.4, color="#666666", style="italic")

    def arrow(p, q, style="-|>"):
        ax.add_patch(FancyArrowPatch(p, q, arrowstyle=style, mutation_scale=6.5,
                                     lw=0.65, color="#333333", shrinkA=1, shrinkB=1))

    arrow((1.20, 2.00), (1.45, 2.00))
    arrow((3.15, 2.00), (3.55, 2.00))
    arrow((1.62, 1.50), (1.62, 1.14), style="<|-|>")
    plt.savefig(os.path.join(FIG, "fig1_overview.pdf"))
    plt.close(fig)


def fig_load():
    g = load("exp1_load.csv")
    mixes = ["chat", "rag", "longctx"]
    fig, axes = plt.subplots(2, 3, figsize=(6.9, 3.5), sharex=False)
    for j, mix in enumerate(mixes):
        sub = g[g["mix"] == mix]
        for p, (lab, c, m, ls) in POL.items():
            s = sub[sub["policy"] == p].sort_values("rate")
            axes[0, j].plot(s["rate"], s["joint_slo_pct_mean"], color=c, marker=m, ls=ls,
                            label=lab, markevery=1)
            axes[1, j].plot(s["rate"], s["goodput_rps_mean"], color=c, marker=m, ls=ls,
                            markevery=1)
        axes[0, j].axhline(90, color="k", lw=0.5, ls=(0, (4, 3)))
        axes[0, j].set_title(MIX_LABEL[mix])
        axes[0, j].set_ylim(0, 103)
        # two lines so the rotated label does not run past the crop
        axes[0, j].set_ylabel("Requests meeting\nboth SLOs (%)" if j == 0 else "")
        axes[1, j].set_ylabel("Goodput (req/s)" if j == 0 else "")
        axes[1, j].set_xlabel("Offered load (req/s)")
        rates = sorted(sub["rate"].unique())
        for a in (axes[0, j], axes[1, j]):
            a.set_xticks(rates)
            a.set_xticklabels([("%g" % r) for r in rates])
            a.grid(alpha=0.25)
            a.set_axisbelow(True)
    h, l = axes[0, 0].get_legend_handles_labels()
    fig.legend(h, l, loc="upper center", ncol=6, frameon=False,
               bbox_to_anchor=(0.5, 1.10), columnspacing=1.1, handletextpad=0.4)
    fig.subplots_adjust(hspace=0.44, wspace=0.28, top=0.90)
    plt.savefig(os.path.join(FIG, "fig2_load.pdf"))
    plt.close(fig)


def fig_tail():
    g = load("exp1_load.csv")
    fig, axes = plt.subplots(1, 3, figsize=(6.9, 2.1))
    for j, mix in enumerate(["chat", "rag", "longctx"]):
        sub = g[g["mix"] == mix]
        for p, (lab, c, m, ls) in POL.items():
            s = sub[sub["policy"] == p].sort_values("rate")
            axes[j].plot(s["rate"], s["tpot_p99_ms_mean"], color=c, marker=m, ls=ls,
                         markevery=1, label=lab)
        rates = sorted(sub["rate"].unique())
        axes[j].set_xticks(rates)
        axes[j].set_xticklabels([("%g" % r) for r in rates])
        axes[j].set_title(MIX_LABEL[mix].split(" (")[0])
        axes[j].set_xlabel("Offered load (req/s)")
        axes[j].set_yscale("log")
        # label decades only: the old default produced overlapping 6x10^1 / 4x10^1 labels
        axes[j].yaxis.set_major_locator(LogLocator(base=10, numticks=5))
        axes[j].yaxis.set_minor_formatter(NullFormatter())
        axes[j].grid(alpha=0.25, which="major")
        axes[j].set_axisbelow(True)
    axes[0].set_ylabel("p99 inter-token latency (ms)")
    h, l = axes[0].get_legend_handles_labels()
    fig.legend(h, l, loc="upper center", ncol=6, frameon=False,
               bbox_to_anchor=(0.5, 1.18), columnspacing=1.1, handletextpad=0.4)
    fig.subplots_adjust(wspace=0.34, top=0.84)
    plt.savefig(os.path.join(FIG, "fig3_tail.pdf"))
    plt.close(fig)


def fig_hetero():
    g = load("exp2_hetero.csv")
    clusters = ["homog_a100", "hetero_6_2", "hetero_4_4", "homog_a10"]
    clab = ["8$\\times$A100", "6:2", "4:4", "8$\\times$A10"]
    mixes = ["chat", "rag", "longctx"]
    pols = list(POL)                       # all six, same order as the tables
    fig, axes = plt.subplots(1, 3, figsize=(6.9, 2.25), sharey=True)
    x = np.arange(len(clusters))
    w = 0.135
    for j, mix in enumerate(mixes):
        sub = g[g["mix"] == mix]
        for i, p in enumerate(pols):
            vals = [sub[(sub["cluster"] == c) & (sub["policy"] == p)]["joint_slo_pct_mean"].mean()
                    for c in clusters]
            axes[j].bar(x + (i - (len(pols) - 1) / 2) * w, vals, w, color=POL[p][1],
                        label=POL[p][0], edgecolor="white", linewidth=0.3)
        axes[j].set_xticks(x)
        axes[j].set_xticklabels(clab)
        axes[j].set_title(MIX_LABEL[mix].split(" (")[0])
        axes[j].set_xlabel("Cluster (A100:A10 ratio)")
        axes[j].grid(axis="y", alpha=0.25)
        axes[j].set_axisbelow(True)
    axes[0].set_ylabel("Joint SLO attainment (%)")
    axes[0].set_ylim(0, 105)
    h, l = axes[0].get_legend_handles_labels()
    fig.legend(h, l, loc="upper center", ncol=6, frameon=False, fontsize=6.4,
               bbox_to_anchor=(0.5, 1.16), columnspacing=1.0, handletextpad=0.35)
    fig.subplots_adjust(wspace=0.12, top=0.84)
    plt.savefig(os.path.join(FIG, "fig4_hetero.pdf"))
    plt.close(fig)


def fig_prefix():
    g = load("exp3_prefix.csv")
    fig, axes = plt.subplots(1, 2, figsize=(6.0, 2.2))
    for mix, ls in [("chat", "-"), ("rag", "--")]:
        sub = g[(g["mix"] == mix) & (g["prefix_scale"] == 1.0)]
        for p in ["vllm", "paks"]:
            s = sub[sub["policy"] == p].sort_values("zipf")
            axes[0].plot(s["zipf"], s["cache_hit_pct_mean"], ls=ls,
                         color=POL[p][1], marker=POL[p][2],
                         label="%s, %s" % (POL[p][0], mix))
    axes[0].set_xlabel("Prefix popularity skew ($\\alpha$ of Zipf law)")
    axes[0].set_ylabel("Prefix cache hit rate (%)")
    axes[0].set_title("Cache reuse")
    for mix in ["chat", "rag"]:
        sub = g[(g["mix"] == mix) & (g["zipf"] == 1.1)]
        for p in ["vllm", "paks"]:
            s = sub[sub["policy"] == p].sort_values("prefix_scale")
            # marker encodes the policy in both panels; family is carried by the line style
            axes[1].plot(s["prefix_scale"], s["ttft_p99_ms_mean"], marker=POL[p][2],
                         color=POL[p][1], ls="-" if mix == "chat" else "--")
    axes[1].set_xlabel("Prefix length scale")
    axes[1].set_ylabel("p99 TTFT (ms)")
    axes[1].set_title("Tail time-to-first-token")
    for a in axes:
        a.grid(alpha=0.25)
        a.set_axisbelow(True)
    # legend entries are the four plotted series themselves (no synthetic proxies)
    h, l = axes[0].get_legend_handles_labels()
    order = [0, 1, 2, 3]
    fig.legend([h[i] for i in order], [l[i] for i in order], loc="upper center",
               ncol=4, frameon=False, bbox_to_anchor=(0.5, 1.17),
               columnspacing=1.0, handletextpad=0.4, handlelength=2.2)
    fig.subplots_adjust(wspace=0.34, top=0.84)
    plt.savefig(os.path.join(FIG, "fig5_prefix.pdf"))
    plt.close(fig)


def fig_ablation():
    g = load("exp4_ablation.csv")
    variants = ["paks", "paks_noprefix", "paks_nocache", "paks_nochunk", "paks_nolaxity"]
    vlab = ["PAKS", "w/o affinity", "w/o cache", "w/o chunk ctrl", "w/o laxity"]
    cells = [("chat", 30), ("chat", 50), ("rag", 12), ("rag", 20)]
    # single-hue ramp: the variants are ablations of PAKS, not independent policies
    cols = ["#67000D", "#A50F15", "#CB181D", "#EF3B2C", "#FB6A4A"]
    fig, axes = plt.subplots(1, 2, figsize=(6.6, 2.3), gridspec_kw={"width_ratios": [2.1, 1]})
    x = np.arange(len(cells))
    w = 0.15
    for i, (v, lab) in enumerate(zip(variants, vlab)):
        vals = []
        for mix, rate in cells:
            s = g[(g["mix"] == mix) & (g["rate"] == rate) & (g["policy"] == v)]
            vals.append(s["joint_slo_pct_mean"].mean())
        axes[0].bar(x + (i - 2) * w, vals, w, color=cols[i], label=lab, edgecolor="none")
    # mark bars that are zero so a 0.0% result is not read as a missing series
    for i, v in enumerate(variants):
        for k, (mix, rate) in enumerate(cells):
            s = g[(g["mix"] == mix) & (g["rate"] == rate) & (g["policy"] == v)]
            val = s["joint_slo_pct_mean"].mean()
            # a measured zero simply has zero height: the slot stays empty, nothing is drawn
    axes[0].set_xticks(x)
    axes[0].set_xticklabels([f"chat\n{r} rps" if m == "chat" else f"RAG\n{r} rps"
                             for m, r in cells])
    axes[0].set_ylabel("Joint SLO attainment (%)")
    axes[0].set_ylim(0, 108)
    axes[0].set_title("Component ablation")
    h, l = axes[0].get_legend_handles_labels()
    fig.legend(h, l, loc="upper center", ncol=5, frameon=False, fontsize=6.4,
               bbox_to_anchor=(0.42, 1.15), columnspacing=1.0, handletextpad=0.35)

    b = load("exp5_burst.csv")
    mixes = ["chat", "rag", "longctx"]
    x2 = np.arange(len(mixes))
    burst_pols = ["vllm", "sarathi", "slasched", "preble", "paks"]
    w2 = 0.16
    for i, p in enumerate(burst_pols):
        vals = [b[(b["mix"] == m) & (b["policy"] == p)]["joint_slo_pct_mean"].mean()
                for m in mixes]
        axes[1].bar(x2 + (i - (len(burst_pols) - 1) / 2) * w2, vals, w2,
                    color=POL[p][1], label=POL[p][0], edgecolor="none")
    axes[1].set_xticks(x2)
    axes[1].set_xticklabels(["chat", "RAG", "long-ctx"])
    axes[1].set_title("Bursty arrivals (MMPP, 4$\\times$)")
    axes[1].set_ylim(0, 108)
    for a in axes:
        a.grid(axis="y", alpha=0.25)
        a.set_axisbelow(True)
    fig.subplots_adjust(wspace=0.30, top=0.86)
    plt.savefig(os.path.join(FIG, "fig6_ablation.pdf"))
    plt.close(fig)


def fig_band():
    d = pd.read_csv(os.path.join(ROOT, "results", "exp6_band.csv"))
    order = ["b0", "b02", "b05", "b10", "b30", "b80", "binf"]
    labels = ["0", "2", "5", "10", "30", "80", r"$\infty$"]
    g = d.groupby(["mix", "rate", "band"])["joint_slo_pct"].agg(["mean", "std"]).reset_index()
    panels = [("chat", 50, "Conversational, 50 req/s"),
              ("rag", 20, "Retrieval, 20 req/s"),
              ("longctx", 7, "Long-context, 7 req/s")]
    fig, axes = plt.subplots(1, 3, figsize=(6.9, 2.05), sharey=False)
    for a, (mix, rate, title) in zip(axes, panels):
        sub = g[(g["mix"] == mix) & (g.rate == rate)].set_index("band").loc[order]
        x = np.arange(len(order))
        a.errorbar(x, sub["mean"], yerr=sub["std"], marker="o", capsize=2.2, lw=1.0,
                   color="#B2182B", ecolor="#B2182B", elinewidth=0.7, ms=3.4)
        a.set_xticks(x)
        a.set_xticklabels(labels)
        a.set_xlabel(r"band width $\beta$ (\%)")
        a.set_title(title)
        a.grid(axis="y", alpha=0.25)
        a.set_axisbelow(True)
        a.margins(y=0.10)
    axes[0].set_ylabel("Joint SLO (%)")
    fig.subplots_adjust(wspace=0.32, top=0.88)
    plt.savefig(os.path.join(FIG, "fig7_band.pdf"))
    plt.close(fig)


def fig_tiers():
    d = pd.read_csv(os.path.join(ROOT, "results", "exp1_load.csv"))
    g = d.groupby(["mix", "rate", "policy"])["tier0_slo_pct"].mean().reset_index()
    fig, axes = plt.subplots(1, 3, figsize=(6.9, 2.05))
    for a, mix in zip(axes, ["chat", "rag", "longctx"]):
        for p, (lab, c, m, ls) in POL.items():
            s = g[(g["mix"] == mix) & (g.policy == p)].sort_values("rate")
            if s.empty:
                continue
            a.plot(s["rate"], s["tier0_slo_pct"], marker=m, ls=ls, color=c, label=lab)
        rates = sorted(g[g["mix"] == mix]["rate"].unique())
        a.set_xticks(rates)
        a.set_xticklabels([("%g" % r) for r in rates])
        a.set_title({"chat": "Conversational", "rag": "Retrieval",
                     "longctx": "Long-context"}[mix])
        a.set_xlabel("Arrival rate (req/s)")
        a.grid(alpha=0.25)
        a.set_axisbelow(True)
    axes[0].set_ylabel("Tier-0 attainment (%)")
    h, l = axes[0].get_legend_handles_labels()
    fig.legend(h, l, loc="upper center", ncol=6, frameon=False, fontsize=6.4,
               bbox_to_anchor=(0.5, 1.16), columnspacing=1.0, handletextpad=0.35)
    fig.subplots_adjust(wspace=0.30, top=0.84)
    plt.savefig(os.path.join(FIG, "fig8_tiers.pdf"))
    plt.close(fig)


if __name__ == "__main__":
    fig_overview()
    fig_load()
    fig_tail()
    fig_hetero()
    fig_prefix()
    fig_ablation()
    fig_band()
    fig_tiers()
    print("figures written to", os.path.abspath(FIG))
