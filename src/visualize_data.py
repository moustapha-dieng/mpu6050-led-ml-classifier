from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_DATA_DIR = PROJECT_ROOT / "data" / "raw"
OUTPUT_DIR = PROJECT_ROOT / "data" / "processed" / "plots"

SENSOR_COLUMNS = ["accX", "accY", "accZ", "gyroX", "gyroY", "gyroZ"]
ACC_COLUMNS = ["accX", "accY", "accZ"]
GYRO_COLUMNS = ["gyroX", "gyroY", "gyroZ"]


def load_csv_files() -> list[Path]:
    csv_files = sorted(RAW_DATA_DIR.glob("*.csv"))

    if not csv_files:
        raise SystemExit(f"Aucun CSV trouve dans {RAW_DATA_DIR}")

    return csv_files


def read_csv_auto(csv_file: Path) -> pd.DataFrame:
    return pd.read_csv(csv_file, sep=None, engine="python")


def add_relative_time(data: pd.DataFrame) -> pd.DataFrame:
    data = data.copy()

    if "timestamp" not in data.columns:
        data["time_s"] = range(len(data))
        return data

    data["timestamp"] = pd.to_numeric(data["timestamp"], errors="coerce")
    data["time_s"] = data["timestamp"] - data["timestamp"].iloc[0]
    return data


def plot_one_file(csv_file: Path) -> None:
    data = read_csv_auto(csv_file)
    data = add_relative_time(data)

    label = data["label"].iloc[0] if "label" in data.columns and not data.empty else csv_file.stem

    fig, axes = plt.subplots(2, 1, figsize=(14, 8), sharex=True)
    fig.suptitle(f"Acquisition MPU6050 - {label} - {csv_file.name}")

    data.plot(x="time_s", y=ACC_COLUMNS, ax=axes[0])
    axes[0].set_title("Accelerometre")
    axes[0].set_ylabel("Valeur brute")
    axes[0].grid(True)

    data.plot(x="time_s", y=GYRO_COLUMNS, ax=axes[1])
    axes[1].set_title("Gyroscope")
    axes[1].set_xlabel("Temps (s)")
    axes[1].set_ylabel("Valeur brute")
    axes[1].grid(True)

    fig.tight_layout()

    output_path = OUTPUT_DIR / f"{csv_file.stem}_signals.png"
    fig.savefig(output_path, dpi=150)
    plt.close(fig)

    print(f"Graphique sauvegarde : {output_path}")


def plot_class_summary(csv_files: list[Path]) -> None:
    frames = []

    for csv_file in csv_files:
        data = read_csv_auto(csv_file)
        frames.append(data)

    all_data = pd.concat(frames, ignore_index=True)

    if "label" not in all_data.columns:
        print("Pas de colonne label : resume par classe ignore.")
        return

    means = all_data.groupby("label")[SENSOR_COLUMNS].mean()

    fig, ax = plt.subplots(figsize=(12, 6))
    means.plot(kind="bar", ax=ax)
    ax.set_title("Moyenne des valeurs par classe")
    ax.set_ylabel("Valeur brute moyenne")
    ax.grid(True, axis="y")
    fig.tight_layout()

    output_path = OUTPUT_DIR / "class_means.png"
    fig.savefig(output_path, dpi=150)
    plt.close(fig)

    print(f"Graphique sauvegarde : {output_path}")


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    csv_files = load_csv_files()

    print(f"{len(csv_files)} fichiers trouves.")

    for csv_file in csv_files:
        plot_one_file(csv_file)

    plot_class_summary(csv_files)


if __name__ == "__main__":
    main()
