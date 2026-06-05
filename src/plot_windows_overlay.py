from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]
WINDOWS_DATA_DIR = PROJECT_ROOT / "data" / "processed" / "windows"
OUTPUT_DIR = PROJECT_ROOT / "data" / "processed" / "plots" / "windows_overlay"

SENSOR_COLUMNS = ["accX", "accY", "accZ", "gyroX", "gyroY", "gyroZ"]
ANGLE_COLUMNS = ["roll_deg", "pitch_deg"]
CLASS_ORDER = ["plat", "gauche", "droite", "avant", "arriere"]
CLASS_COLORS = {
    "plat": "#222222",
    "gauche": "#1f77b4",
    "droite": "#ff7f0e",
    "avant": "#2ca02c",
    "arriere": "#d62728",
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Superpose des fenetres deja decoupees sur un meme graphe."
    )
    parser.add_argument("--windows-dir", type=Path, default=WINDOWS_DATA_DIR)
    parser.add_argument("--output-dir", type=Path, default=OUTPUT_DIR)
    parser.add_argument("--windows-per-class", type=int, default=20)
    return parser.parse_args()


def select_evenly_spaced_files(files: list[Path], count: int) -> list[Path]:
    if len(files) <= count:
        return files

    if count == 1:
        return [files[0]]

    step = (len(files) - 1) / (count - 1)
    indexes = [round(index * step) for index in range(count)]
    return [files[index] for index in indexes]


def read_csv_auto(csv_file: Path) -> pd.DataFrame:
    return pd.read_csv(csv_file, sep=None, engine="python")


def build_windows_by_class(windows_dir: Path, windows_per_class: int) -> dict[str, list[pd.DataFrame]]:
    if not windows_dir.exists():
        raise SystemExit(
            f"Dossier introuvable : {windows_dir}. Lance d'abord prepare_dataset.py."
        )

    class_dirs = sorted(path for path in windows_dir.iterdir() if path.is_dir())

    if not class_dirs:
        raise SystemExit(
            f"Aucun dossier de classe trouve dans {windows_dir}. Lance d'abord prepare_dataset.py."
        )

    windows_by_class: dict[str, list[pd.DataFrame]] = {}

    for class_dir in class_dirs:
        label = class_dir.name
        window_files = sorted(class_dir.glob("*.csv"))
        selected_files = select_evenly_spaced_files(window_files, windows_per_class)

        windows = []

        for window_file in selected_files:
            window = read_csv_auto(window_file)

            missing_columns = [column for column in SENSOR_COLUMNS if column not in window.columns]
            if missing_columns:
                print(f"Ignore {window_file.name}: colonnes manquantes {missing_columns}")
                continue

            if "sample_index" not in window.columns:
                window.insert(0, "sample_index", range(len(window)))

            window = add_orientation_angles(window)
            windows.append(window)

        if windows:
            windows_by_class[label] = windows
            print(f"{label} | fichiers disponibles={len(window_files)} | fenetres tracees={len(windows)}")

    return windows_by_class


def add_orientation_angles(window: pd.DataFrame) -> pd.DataFrame:
    """Ajoute deux angles simples pour comparer les positions du montage."""
    window = window.copy()

    acc_x = pd.to_numeric(window["accX"], errors="coerce")
    acc_y = pd.to_numeric(window["accY"], errors="coerce")
    acc_z = pd.to_numeric(window["accZ"], errors="coerce")

    window["roll_deg"] = np.degrees(np.arctan2(acc_y, acc_z))
    window["pitch_deg"] = np.degrees(np.arctan2(-acc_x, np.sqrt(acc_y**2 + acc_z**2)))

    return window


def ordered_labels(windows_by_class: dict[str, list[pd.DataFrame]]) -> list[str]:
    known_labels = [label for label in CLASS_ORDER if label in windows_by_class]
    other_labels = sorted(label for label in windows_by_class if label not in CLASS_ORDER)
    return known_labels + other_labels


def plot_angle_overlay(
    angle_column: str,
    windows_by_class: dict[str, list[pd.DataFrame]],
    output_dir: Path,
) -> None:
    fig, ax = plt.subplots(figsize=(14, 7))

    for label in ordered_labels(windows_by_class):
        color = CLASS_COLORS.get(label, None)

        for index, window in enumerate(windows_by_class[label]):
            ax.plot(
                window["sample_index"],
                window[angle_column],
                color=color,
                alpha=0.18,
                linewidth=1.2,
                label=label if index == 0 else None,
            )

    ax.set_title(f"Comparaison des classes - {angle_column}")
    ax.set_xlabel("Echantillons dans la fenetre")
    ax.set_ylabel("Angle estime (degres)")
    ax.grid(True)
    ax.legend()

    fig.tight_layout()
    output_path = output_dir / f"classes_{angle_column}.png"
    fig.savefig(output_path, dpi=150)
    plt.close(fig)

    print(f"Graphique sauvegarde : {output_path}")


def plot_angles_grid(
    windows_by_class: dict[str, list[pd.DataFrame]],
    output_dir: Path,
) -> None:
    fig, axes = plt.subplots(2, 1, figsize=(14, 10), sharex=True)

    for ax, angle_column in zip(axes, ANGLE_COLUMNS):
        for label in ordered_labels(windows_by_class):
            color = CLASS_COLORS.get(label, None)

            for index, window in enumerate(windows_by_class[label]):
                ax.plot(
                    window["sample_index"],
                    window[angle_column],
                    color=color,
                    alpha=0.12,
                    linewidth=0.9,
                    label=label if index == 0 else None,
                )

        ax.set_title(angle_column)
        ax.set_ylabel("Angle estime (degres)")
        ax.grid(True)

    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=len(labels))
    axes[-1].set_xlabel("Echantillons dans la fenetre")
    fig.suptitle("Comparaison des classes par angles d'orientation", y=0.995)
    fig.tight_layout(rect=(0, 0, 1, 0.96))

    output_path = output_dir / "classes_roll_pitch_overlay.png"
    fig.savefig(output_path, dpi=150)
    plt.close(fig)

    print(f"Graphique sauvegarde : {output_path}")


def plot_roll_pitch_scatter(
    windows_by_class: dict[str, list[pd.DataFrame]],
    output_dir: Path,
) -> None:
    fig, ax = plt.subplots(figsize=(10, 8))

    for label in ordered_labels(windows_by_class):
        color = CLASS_COLORS.get(label, None)
        roll_means = []
        pitch_means = []

        for window in windows_by_class[label]:
            roll_means.append(window["roll_deg"].mean())
            pitch_means.append(window["pitch_deg"].mean())

        ax.scatter(
            roll_means,
            pitch_means,
            s=55,
            alpha=0.75,
            color=color,
            label=label,
        )

    ax.set_title("Separation des classes par orientation moyenne")
    ax.set_xlabel("Roll moyen (gauche / droite) en degres")
    ax.set_ylabel("Pitch moyen (avant / arriere) en degres")
    ax.grid(True)
    ax.legend()
    fig.tight_layout()

    output_path = output_dir / "classes_roll_pitch_scatter.png"
    fig.savefig(output_path, dpi=150)
    plt.close(fig)

    print(f"Graphique sauvegarde : {output_path}")


def main() -> None:
    args = parse_args()

    if args.windows_per_class <= 0:
        raise SystemExit("--windows-per-class doit etre positif.")

    args.output_dir.mkdir(parents=True, exist_ok=True)

    windows_by_class = build_windows_by_class(
        windows_dir=args.windows_dir,
        windows_per_class=args.windows_per_class,
    )

    if not windows_by_class:
        raise SystemExit("Aucune fenetre disponible pour les graphiques.")

    print()
    print("Resume :")
    for label in ordered_labels(windows_by_class):
        print(f"{label}: {len(windows_by_class[label])} fenetres")

    print()
    for angle_column in ANGLE_COLUMNS:
        plot_angle_overlay(angle_column, windows_by_class, args.output_dir)

    plot_angles_grid(windows_by_class, args.output_dir)
    plot_roll_pitch_scatter(windows_by_class, args.output_dir)


if __name__ == "__main__":
    main()
