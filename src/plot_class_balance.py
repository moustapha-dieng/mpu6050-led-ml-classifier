from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
TRAIN_FILE = PROCESSED_DIR / "features_train.csv"
TEST_FILE = PROCESSED_DIR / "features_test.csv"
OUTPUT_DIR = PROCESSED_DIR / "plots"

CLASS_ORDER = ["plat", "gauche", "droite", "avant", "arriere"]


def read_csv_auto(csv_file: Path) -> pd.DataFrame:
    return pd.read_csv(csv_file, sep=None, engine="python")


def class_counts(data: pd.DataFrame) -> pd.Series:
    return data["label"].value_counts().reindex(CLASS_ORDER, fill_value=0)


def main() -> None:
    if not TRAIN_FILE.exists():
        raise SystemExit(f"Fichier introuvable : {TRAIN_FILE}")
    if not TEST_FILE.exists():
        raise SystemExit(f"Fichier introuvable : {TEST_FILE}")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    train_data = read_csv_auto(TRAIN_FILE)
    test_data = read_csv_auto(TEST_FILE)

    train_counts = class_counts(train_data)
    test_counts = class_counts(test_data)

    counts_df = pd.DataFrame(
        {
            "train": train_counts,
            "test": test_counts,
        }
    )

    ax = counts_df.plot(kind="bar", figsize=(10, 6), rot=0)
    ax.set_title("Repartition des classes dans train et test")
    ax.set_xlabel("Classe")
    ax.set_ylabel("Nombre de fenetres")
    ax.grid(True, axis="y")

    for container in ax.containers:
        ax.bar_label(container)

    plt.tight_layout()

    output_path = OUTPUT_DIR / "class_balance_train_test.png"
    plt.savefig(output_path, dpi=150)
    plt.close()

    print("Repartition train :")
    print(train_counts.to_string())
    print()
    print("Repartition test :")
    print(test_counts.to_string())
    print()
    print(f"Graphique sauvegarde : {output_path}")


if __name__ == "__main__":
    main()

