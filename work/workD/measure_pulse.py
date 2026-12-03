import time
from collections import deque
from datetime import datetime
from pathlib import Path

import japanize_matplotlib  # noqa: F401
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import requests

STUDENT_ID = 12  # 学籍番号の下3桁
URL = f"http://192.168.{STUDENT_ID}.2"
NUM_SAMPLES = 21  # 0.5秒間隔 × 21点 ≒ 10秒間
INTERVAL_SUCCESS = 0.5
INTERVAL_ERROR = 1.0
MAX_ERRORS = 100


def main() -> None:
    queue: deque[float] = deque([np.nan] * NUM_SAMPLES, maxlen=NUM_SAMPLES)
    values: list[float] = []
    error_count = 0
    i = 0

    plt.ion()
    fig, ax = plt.subplots(figsize=(10, 6))

    try:
        while i < NUM_SAMPLES and error_count < MAX_ERRORS:
            start = time.perf_counter()
            try:
                with requests.get(
                    URL,
                    timeout=(2.0, 3.0),
                    headers={"Connection": "close"},
                ) as response:
                    response.raise_for_status()
                    value = float(response.json()["value"])
                    if value <= 0:
                        raise ValueError(f"心拍未検出 (value={value:g})")
                success = True
            except Exception as e:
                error_count += 1
                print(f"データ取得エラー ({error_count}/{MAX_ERRORS}): 再試行します -> {e}")
                success = False

            if not success:
                time.sleep(INTERVAL_ERROR)
                continue

            error_count = 0
            queue.append(value)
            values.append(value)
            i += 1

            ax.cla()
            ax.plot(
                np.arange(NUM_SAMPLES) * INTERVAL_SUCCESS,
                list(queue),
                "o-",
                linewidth=1.8,
                markersize=5,
            )
            ax.grid(True, linestyle="--", alpha=0.6)
            ax.set_xlim(0, 10)
            ax.set_ylim(0, 120)
            ax.set_xlabel("時間 (s)", fontsize=18, labelpad=8)
            ax.set_ylabel("心拍数 (bpm)", fontsize=18, labelpad=8)
            ax.tick_params(labelsize=14)

            current = queue[-1]
            avg = float(np.mean(values))
            ax.text(
                0.02,
                0.95,
                f"現在の心拍数: {current:.0f} bpm\n平均心拍数: {avg:.1f} bpm",
                transform=ax.transAxes,
                va="top",
                bbox={"facecolor": "gray", "alpha": 0.3, "pad": 10},
                fontsize=16,
            )
            fig.tight_layout()
            plt.pause(0.01)

            elapsed = time.perf_counter() - start
            rest = INTERVAL_SUCCESS - elapsed
            if rest > 0:
                time.sleep(rest)

    except KeyboardInterrupt:
        print(f"中断しました ({len(values)} 点を記録)")
    finally:
        plt.ioff()
        if values:
            avg_all = float(np.mean(values))
            print(f"\n記録点数: {len(values)} 点 / 平均心拍数: {avg_all:.1f} bpm")

            df = pd.DataFrame({"heartrate": values})
            base_dir = Path(__file__).resolve().parent
            out_csv = base_dir / "result_D.csv"
            out_png = base_dir / "result_D.png"
            df.to_csv(out_csv, index=False)

            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            trial_csv = base_dir / "trials" / f"result_D_{timestamp}.csv"
            trial_csv.parent.mkdir(parents=True, exist_ok=True)
            df.to_csv(trial_csv, index=False)

            fig.savefig(out_png, dpi=300)
            print(f"保存完了: {out_csv}, {trial_csv}, {out_png}")
        plt.show()


if __name__ == "__main__":
    main()
