from pathlib import Path

import japanize_matplotlib  # noqa: F401
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent
INPUT_CSV = BASE_DIR / "pulse_pairs.csv"
OUT_PNG = BASE_DIR / "bland_altman.png"
REPORT_PNG = BASE_DIR.parents[1] / "report" / "fig" / "bland_altman.png"
SCATTER_OUT_PNG = BASE_DIR / "scatter_comparison.png"
SCATTER_REPORT_PNG = BASE_DIR.parents[1] / "report" / "fig" / "scatter_comparison.png"


def main() -> None:
    if not INPUT_CSV.exists():
        print(f"{INPUT_CSV} が見つかりません。市販品・開発品の測定値を入力してください。")
        return

    df = pd.read_csv(INPUT_CSV)
    x = df["commercial_bpm"].to_numpy(dtype=float)  # 市販の脈拍計 (A&D UP-200)
    y = df["developed_bpm"].to_numpy(dtype=float)   # 開発した脈拍計

    mean_xy = (x + y) / 2.0
    diff = y - x  # 開発品 - 市販品

    bias = float(np.mean(diff))
    sd = float(np.std(diff, ddof=1))  # 不偏標準偏差 (n - 1 で割る)
    upper_loa = bias + 1.96 * sd
    lower_loa = bias - 1.96 * sd

    print("=== Bland-Altman 分析結果 ===")
    print(f"データ数 n         : {len(diff)}")
    print(f"平均差 (バイアス)  : {bias:.2f} bpm")
    print(f"標準偏差 s_d       : {sd:.2f} bpm")
    print(f"一致限界 上限 (+1.96SD): {upper_loa:.2f} bpm")
    print(f"一致限界 下限 (-1.96SD): {lower_loa:.2f} bpm")
    print(f"95%一致限界 (LoA)  : {bias:.2f} ± {1.96 * sd:.2f} bpm")

    fig, ax = plt.subplots(figsize=(8, 5.5))
    ax.scatter(mean_xy, diff, s=55, alpha=0.85, label="Data points", zorder=3)

    ax.axhline(bias, color="seagreen", linestyle="--", linewidth=1.8, label="Mean difference")
    ax.axhline(upper_loa, color="firebrick", linestyle="--", linewidth=1.8, label="Upper limit (+1.96 SD)")
    ax.axhline(lower_loa, color="firebrick", linestyle="--", linewidth=1.8, label="Lower limit (-1.96 SD)")

    x_min, x_max = mean_xy.min(), mean_xy.max()
    x_pad = max((x_max - x_min) * 0.15, 2.0)
    ax.set_xlim(x_min - x_pad, x_max + x_pad * 1.4)

    y_abs = max(abs(upper_loa), abs(lower_loa), np.max(np.abs(diff)))
    y_lim = max(y_abs * 1.25, 6.0)
    ax.set_ylim(-y_lim, y_lim)

    text_x = ax.get_xlim()[1] - x_pad * 0.15
    y_offset = y_lim * 0.03
    ax.text(text_x, upper_loa + y_offset, f"{upper_loa:.2f}", color="firebrick", fontsize=12, ha="right", va="bottom", fontweight="bold")
    ax.text(text_x, bias + y_offset, f"{bias:.2f}", color="seagreen", fontsize=12, ha="right", va="bottom", fontweight="bold")
    ax.text(text_x, lower_loa + y_offset, f"{lower_loa:.2f}", color="firebrick", fontsize=12, ha="right", va="bottom", fontweight="bold")

    ax.set_xlabel("Mean of Measurements (bpm)", fontsize=15, labelpad=8)
    ax.set_ylabel("Difference of Measurements (bpm)", fontsize=15, labelpad=8)
    ax.tick_params(labelsize=13)
    ax.grid(True, linestyle="-", alpha=0.3)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, 1.15), ncol=2, frameon=False, fontsize=11)

    fig.tight_layout()
    fig.savefig(OUT_PNG, dpi=300, bbox_inches="tight")
    REPORT_PNG.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(REPORT_PNG, dpi=300, bbox_inches="tight")
    print(f"グラフ保存完了: {OUT_PNG} / {REPORT_PNG}")

    # 散布図 (市販品 vs 開発品)
    r = float(np.corrcoef(x, y)[0, 1])
    slope, intercept = np.polyfit(x, y, 1)
    lim_min = min(x.min(), y.min()) - 2.0
    lim_max = max(x.max(), y.max()) + 2.0
    x_line = np.linspace(lim_min, lim_max, 100)

    fig_sc, ax_sc = plt.subplots(figsize=(8, 5.5))
    ax_sc.scatter(x, y, s=55, alpha=0.85, label="Data points", zorder=3)
    ax_sc.plot(
        [lim_min, lim_max],
        [lim_min, lim_max],
        color="seagreen",
        linestyle="--",
        linewidth=1.8,
        label="Identity ($y = x$)",
    )
    ax_sc.plot(
        x_line,
        slope * x_line + intercept,
        color="firebrick",
        linestyle="-",
        linewidth=1.6,
        alpha=0.85,
        label=f"Regression ($r = {r:.3f}$)",
    )
    ax_sc.set_xlim(lim_min, lim_max)
    ax_sc.set_ylim(lim_min, lim_max)
    ax_sc.set_xlabel("Commercial Device (bpm)", fontsize=15, labelpad=8)
    ax_sc.set_ylabel("Developed Device (bpm)", fontsize=15, labelpad=8)
    ax_sc.tick_params(labelsize=13)
    ax_sc.grid(True, linestyle="-", alpha=0.3)
    ax_sc.legend(
        loc="upper center",
        bbox_to_anchor=(0.5, 1.15),
        ncol=2,
        frameon=False,
        fontsize=11,
    )

    fig_sc.tight_layout()
    fig_sc.savefig(SCATTER_OUT_PNG, dpi=300, bbox_inches="tight")
    fig_sc.savefig(SCATTER_REPORT_PNG, dpi=300, bbox_inches="tight")
    print(f"散布図保存完了: {SCATTER_OUT_PNG} / {SCATTER_REPORT_PNG}")
    plt.show()


if __name__ == "__main__":
    main()
