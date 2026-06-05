from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd
from sklearn.model_selection import train_test_split

from feature_extraction import SENSOR_COLUMNS, extract_features_from_window


PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_DATA_DIR = PROJECT_ROOT / "data" / "raw"
PROCESSED_DATA_DIR = PROJECT_ROOT / "data" / "processed"
DEFAULT_WINDOWS_DIR = PROCESSED_DATA_DIR / "windows"
DEFAULT_FEATURES_PATH = PROCESSED_DATA_DIR / "features_windows.csv"
DEFAULT_TRAIN_FEATURES_PATH = PROCESSED_DATA_DIR / "features_train.csv"
DEFAULT_TEST_FEATURES_PATH = PROCESSED_DATA_DIR / "features_test.csv"
DEFAULT_RAW_OUTPUT_PATH = PROCESSED_DATA_DIR / "all_raw_data.csv"

VALID_LABELS = ["plat", "gauche", "droite", "avant", "arriere"]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Decoupe les acquisitions en fenetres CSV classees par label."
    )
    parser.add_argument("--raw-dir", type=Path, default=RAW_DATA_DIR)
    parser.add_argument("--windows-dir", type=Path, default=DEFAULT_WINDOWS_DIR)
    parser.add_argument("--features-output", type=Path, default=DEFAULT_FEATURES_PATH)
    parser.add_argument("--train-output", type=Path, default=DEFAULT_TRAIN_FEATURES_PATH)
    parser.add_argument("--test-output", type=Path, default=DEFAULT_TEST_FEATURES_PATH)
    parser.add_argument("--raw-output", type=Path, default=DEFAULT_RAW_OUTPUT_PATH)
    parser.add_argument("--window-size", type=int, default=100)
    parser.add_argument("--step-size", type=int, default=100)
    parser.add_argument("--test-size", type=float, default=0.25)
    parser.add_argument("--random-state", type=int, default=42)
    return parser.parse_args()


def get_label(data: pd.DataFrame, csv_file: Path) -> str:
    if "label" in data.columns and not data["label"].dropna().empty:
        return str(data["label"].dropna().iloc[0]).strip().lower()

    filename = csv_file.stem.lower()
    for label in VALID_LABELS:
        if label in filename:
            return label

    raise ValueError(f"Impossible de trouver le label pour {csv_file.name}")


def read_csv_auto(csv_file: Path) -> pd.DataFrame:
    return pd.read_csv(csv_file, sep=None, engine="python")


def split_train_test(
    dataset: pd.DataFrame,
    test_size: float,
    random_state: int,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    if not 0 < test_size < 1:
        raise SystemExit("--test-size doit etre compris entre 0 et 1.")

    labels = dataset["label"]
    stratify = labels if labels.value_counts().min() >= 2 else None

    train_data, test_data = train_test_split(
        dataset,
        test_size=test_size,
        random_state=random_state,
        stratify=stratify,
        shuffle=True,
    )

    return train_data.reset_index(drop=True), test_data.reset_index(drop=True)


def main() -> None:
    args = parse_args()

    if args.window_size <= 0:
        raise SystemExit("--window-size doit etre positif.")
    if args.step_size <= 0:
        raise SystemExit("--step-size doit etre positif.")

    csv_files = sorted(args.raw_dir.glob("*.csv"))

    if not csv_files:
        raise SystemExit(f"Aucun CSV trouve dans {args.raw_dir}")

    feature_rows = []
    raw_frames = []
    class_counts: dict[str, int] = {}

    for csv_file in csv_files:
        data = read_csv_auto(csv_file)
        label = get_label(data, csv_file)
        data = data.copy()
        data["label"] = label
        data["source_file"] = csv_file.name
        raw_frames.append(data)

        missing_columns = [column for column in SENSOR_COLUMNS if column not in data.columns]
        if missing_columns:
            print(f"Ignore {csv_file.name}: colonnes manquantes {missing_columns}")
            continue

        if len(data) < args.window_size:
            print(f"Ignore {csv_file.name}: moins de {args.window_size} lignes.")
            continue

        class_dir = args.windows_dir / label
        class_dir.mkdir(parents=True, exist_ok=True)

        windows_created_for_file = 0

        for start in range(0, len(data) - args.window_size + 1, args.step_size):
            window = data.iloc[start : start + args.window_size].copy()
            global_window_index = class_counts.get(label, 0)
            window_id = f"{label}_{global_window_index:04d}"

            window.insert(0, "sample_index", range(len(window)))
            window["window_id"] = window_id
            window["source_file"] = csv_file.name
            window["label"] = label

            window_path = class_dir / f"{window_id}_{csv_file.stem}.csv"
            window.to_csv(window_path, index=False)

            feature_row = extract_features_from_window(window)
            feature_row["label"] = label
            feature_row["window_id"] = window_id
            feature_row["source_file"] = csv_file.name
            feature_rows.append(feature_row)

            class_counts[label] = global_window_index + 1
            windows_created_for_file += 1

        print(f"{csv_file.name} | label={label} | fenetres creees={windows_created_for_file}")

    if not feature_rows:
        raise SystemExit("Aucune fenetre creee.")

    all_raw_data = pd.concat(raw_frames, ignore_index=True)
    dataset = pd.DataFrame(feature_rows)
    first_columns = ["source_file", "window_id", "label"]
    other_columns = [column for column in dataset.columns if column not in first_columns]
    dataset = dataset[first_columns + other_columns]
    train_dataset, test_dataset = split_train_test(
        dataset,
        test_size=args.test_size,
        random_state=args.random_state,
    )

    args.features_output.parent.mkdir(parents=True, exist_ok=True)
    args.raw_output.parent.mkdir(parents=True, exist_ok=True)
    all_raw_data.to_csv(args.raw_output, index=False)
    dataset.to_csv(args.features_output, index=False)
    train_dataset.to_csv(args.train_output, index=False)
    test_dataset.to_csv(args.test_output, index=False)

    print()
    print("Decoupage termine.")
    print(f"Dossiers de fenetres : {args.windows_dir}")
    print(f"Donnees brutes concatenees : {args.raw_output}")
    print(f"Features ML : {args.features_output}")
    print(f"Features train : {args.train_output}")
    print(f"Features test : {args.test_output}")
    print(f"Nombre total de lignes brutes : {len(all_raw_data)}")
    print(f"Nombre total de fenetres : {len(dataset)}")
    print(f"Fenetres train : {len(train_dataset)}")
    print(f"Fenetres test : {len(test_dataset)}")
    print()
    print("Repartition des classes :")
    for label, count in sorted(class_counts.items()):
        print(f"{label}: {count}")
    print()
    print("Repartition train :")
    print(train_dataset["label"].value_counts().sort_index().to_string())
    print()
    print("Repartition test :")
    print(test_dataset["label"].value_counts().sort_index().to_string())


if __name__ == "__main__":
    main()
