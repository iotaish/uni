import marimo

__generated_with = "0.25.2"
app = marimo.App(width="medium")


@app.cell
def _():
    import marimo as mo

    return (mo,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    # ワークD 結合課題（marimo ノートブック）
    本ノートブックは、ワークD（結合課題）の以下の2課題を単一の環境で統合実行・可視化します：
    1. **リアルタイム脈拍測定**: 組み込みWebサーバから10秒間・21点の脈拍データを収集し、リアルタイム描画します（`result_D.csv`、`trials/result_D_YYYYMMDD_HHMMSS.csv`、`result_D.png`）。
       ※ノートブック起動時には自動実行されず、「計測開始」ボタンを押したときのみ測定します。
    2. **Bland-Altman 分析**: 市販の脈拍計と開発品の測定値ペア（`pulse_pairs.csv`）から平均差と95%一致限界を算出し、プロットを保存します（`bland_altman.png`、`../../report/fig/bland_altman.png`）。
    """)
    return


@app.cell
def _():
    from collections import deque
    from datetime import datetime
    from pathlib import Path
    import threading
    import time

    import japanize_matplotlib
    import matplotlib.pyplot as plt
    import numpy as np
    import pandas as pd
    import requests

    return Path, datetime, deque, np, pd, plt, requests, time


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## 共通設定
    学籍番号からArduino Webサーバの接続先URLを決定し、保存先の基準ディレクトリを設定します。
    """)
    return


@app.cell
def _(Path):
    student_id = 12  # 学籍番号の下3桁
    server_url = f"http://192.168.{student_id}.2"
    base_dir = Path(__file__).resolve().parent  # このノートブックのある work/workD/ ディレクトリ
    return base_dir, server_url


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ---
    ## 1. リアルタイム脈拍測定（10秒間・21点）
    0.5秒間隔で21点（計10秒間）の脈拍数を取得し、グラフをリアルタイム更新します。
    """)
    return


@app.cell
def _(base_dir, datetime, deque, mo, np, pd, plt, requests, server_url, time):
    num_samples = 21
    interval_success = 0.5
    interval_error = 1.0
    val_queue = deque([np.nan] * num_samples, maxlen=num_samples)
    recorded_data = []
    max_errors = 100
    error_count = 0
    i = 0

    fig_rt, ax_rt = plt.subplots(figsize=(10, 6))
    try:
        while i < num_samples and error_count < max_errors:
            start = time.perf_counter()
            try:
                with requests.get(
                    server_url,
                    timeout=(2.0, 3.0),
                    headers={"Connection": "close"},
                ) as response:
                    response.raise_for_status()
                    value = float(response.json()["value"])
                    if value <= 60 or value >= 120:
                        raise ValueError(f"心拍未検出 (value={value:g})")
                success = True
            except Exception as e:
                error_count += 1
                print(f"データ取得エラー ({error_count}/{max_errors}): 再試行します -> {e}")
                success = False

            if not success:
                time.sleep(interval_error)
                continue

            error_count = 0
            val_queue.append(value)
            recorded_data.append(value)
            i += 1

            ax_rt.cla()
            ax_rt.plot(
                np.arange(num_samples) * interval_success,
                list(val_queue),
                "o-",
                linewidth=1.8,
                markersize=5,
            )
            ax_rt.grid(True, linestyle="--", alpha=0.6)
            ax_rt.set_xlim(0, 10)
            ax_rt.set_ylim(0, 120)
            ax_rt.set_xlabel("時間 (s)", fontsize=18, labelpad=8)
            ax_rt.set_ylabel("心拍数 (bpm)", fontsize=18, labelpad=8)
            ax_rt.tick_params(labelsize=14)
            current = val_queue[-1]
            avg = float(np.nanmean(recorded_data))
            ax_rt.text(
                0.02,
                0.95,
                f"現在の心拍数: {current:.0f} bpm\n平均心拍数: {avg:.1f} bpm",
                transform=ax_rt.transAxes,
                va="top",
                bbox={"facecolor": "gray", "alpha": 0.3, "pad": 10},
                fontsize=16,
            )
            fig_rt.tight_layout()
            mo.output.replace(fig_rt)

            elapsed = time.perf_counter() - start
            rest = interval_success - elapsed
            if rest > 0:
                time.sleep(rest)
    finally:
        if recorded_data:
            fig_rt.savefig(base_dir / "result_D.png", dpi=300)
        plt.close(fig_rt)

    if recorded_data:
        df_d = pd.DataFrame({"heartrate": recorded_data})
        out_csv = base_dir / "result_D.csv"
        df_d.to_csv(out_csv, index=False)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        trial_csv = base_dir / "trials" / f"result_D_{timestamp}.csv"
        trial_csv.parent.mkdir(parents=True, exist_ok=True)
        df_d.to_csv(trial_csv, index=False)

        avg_all = float(np.mean(recorded_data))
        print(f"計測完了: {len(recorded_data)} 点 / 平均心拍数: {avg_all:.1f} bpm")
        print(f"保存完了: {out_csv.name}, {trial_csv}, result_D.png")
        if any(v <= 0 for v in recorded_data):
            print("警告: 心拍未検出（0以下）のデータが含まれています。やり直しを推奨します。")
    else:
        print(
            "データが1点も記録されませんでした。Arduinoの接続を確認して、もう一度ボタンを押してください。"
        )
    return


@app.cell
def _():
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ---
    ## 2. Bland-Altman 分析（市販品 vs 開発品の脈拍計）
    `pulse_pairs.csv`（列: `commercial_bpm`, `developed_bpm`）を読み込み、平均差（バイアス）・不偏標準偏差・95%一致限界（LoA）を算出してプロットします。
    """)
    return


@app.cell
def _(base_dir, mo, np, pd, plt):
    pairs_csv = base_dir / "pulse_pairs.csv"
    if not pairs_csv.exists():
        print(f"{pairs_csv} が見つかりません。市販品・開発品の測定値を入力してください。")
        mo.stop(True)

    df_pairs = pd.read_csv(pairs_csv).dropna(subset=["commercial_bpm", "developed_bpm"])
    if len(df_pairs) < 2:
        print(
            f"有効なデータが {len(df_pairs)} 件のみです（2件以上必要です）。"
            "pulse_pairs.csv に市販品・開発品の測定値を入力してから再実行してください。"
        )
        mo.stop(True)

    x = df_pairs["commercial_bpm"].to_numpy(dtype=float)  # 市販の脈拍計 (A&D UP-200)
    y = df_pairs["developed_bpm"].to_numpy(dtype=float)  # 開発した脈拍計

    mean_xy = (x + y) / 2.0
    diff = y - x  # 開発品 - 市販品

    bias = float(np.mean(diff))
    sd = float(np.std(diff, ddof=1))  # 不偏標準偏差 (n - 1 で割る)
    upper_loa = bias + 1.96 * sd
    lower_loa = bias - 1.96 * sd

    print("=== Bland-Altman 分析結果 ===")
    print(f"データ数 n              : {len(diff)}")
    print(f"平均差 (バイアス)       : {bias:.2f} bpm")
    print(f"標準偏差 s_d            : {sd:.2f} bpm")
    print(f"一致限界 上限 (+1.96SD) : {upper_loa:.2f} bpm")
    print(f"一致限界 下限 (-1.96SD) : {lower_loa:.2f} bpm")
    print(f"95%一致限界 (LoA)       : {bias:.2f} ± {1.96 * sd:.2f} bpm")

    fig_ba, ax_ba = plt.subplots(figsize=(8, 5.5))
    ax_ba.scatter(mean_xy, diff, s=55, alpha=0.85, label="Data points", zorder=3)

    ax_ba.axhline(bias, color="seagreen", linestyle="--", linewidth=1.8, label="Mean difference")
    ax_ba.axhline(
        upper_loa, color="firebrick", linestyle="--", linewidth=1.8, label="Upper limit (+1.96 SD)"
    )
    ax_ba.axhline(
        lower_loa, color="firebrick", linestyle="--", linewidth=1.8, label="Lower limit (-1.96 SD)"
    )

    x_min, x_max = mean_xy.min(), mean_xy.max()
    x_pad = max((x_max - x_min) * 0.15, 2.0)
    ax_ba.set_xlim(x_min - x_pad, x_max + x_pad * 1.4)

    y_abs = max(abs(upper_loa), abs(lower_loa), np.max(np.abs(diff)))
    y_lim = max(y_abs * 1.25, 6.0)
    ax_ba.set_ylim(-y_lim, y_lim)

    text_x = ax_ba.get_xlim()[1] - x_pad * 0.15
    y_offset = y_lim * 0.03
    ax_ba.text(
        text_x,
        upper_loa + y_offset,
        f"{upper_loa:.2f}",
        color="firebrick",
        fontsize=12,
        ha="right",
        va="bottom",
        fontweight="bold",
    )
    ax_ba.text(
        text_x,
        bias + y_offset,
        f"{bias:.2f}",
        color="seagreen",
        fontsize=12,
        ha="right",
        va="bottom",
        fontweight="bold",
    )
    ax_ba.text(
        text_x,
        lower_loa + y_offset,
        f"{lower_loa:.2f}",
        color="firebrick",
        fontsize=12,
        ha="right",
        va="bottom",
        fontweight="bold",
    )

    ax_ba.set_xlabel("Mean of Measurements (bpm)", fontsize=15, labelpad=8)
    ax_ba.set_ylabel("Difference of Measurements (bpm)", fontsize=15, labelpad=8)
    ax_ba.tick_params(labelsize=13)
    ax_ba.grid(True, linestyle="-", alpha=0.3)
    ax_ba.legend(loc="upper center", bbox_to_anchor=(0.5, 1.15), ncol=2, frameon=False, fontsize=11)

    fig_ba.tight_layout()
    out_png = base_dir / "bland_altman.png"
    report_png = base_dir / ".." / ".." / "report" / "fig" / "bland_altman.png"
    report_png.parent.mkdir(parents=True, exist_ok=True)
    fig_ba.savefig(out_png, dpi=300, bbox_inches="tight")
    fig_ba.savefig(report_png, dpi=300, bbox_inches="tight")
    print(f"グラフ保存完了: {out_png} / {report_png}")
    plt.show()
    return


if __name__ == "__main__":
    app.run()
