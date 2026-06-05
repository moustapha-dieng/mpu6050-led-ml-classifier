from __future__ import annotations

import argparse
import pickle
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import ConfusionMatrixDisplay, accuracy_score, classification_report, confusion_matrix
from sklearn.model_selection import train_test_split

from feature_extraction import SENSOR_COLUMNS, make_feature_dataframe


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DATA_DIR = PROJECT_ROOT / "data" / "raw"
DEFAULT_FEATURES_PATH = PROJECT_ROOT / "data" / "processed" / "features_windows.csv"
DEFAULT_TRAIN_FEATURES_PATH = PROJECT_ROOT / "data" / "processed" / "features_train.csv"
DEFAULT_TEST_FEATURES_PATH = PROJECT_ROOT / "data" / "processed" / "features_test.csv"
DEFAULT_MODEL_PATH = PROJECT_ROOT / "models" / "model.pkl"
DEFAULT_PLOTS_DIR = PROJECT_ROOT / "data" / "processed" / "plots"
DEFAULT_REPORT_PATH = PROJECT_ROOT / "data" / "processed" / "training_results.txt"
METADATA_COLUMNS = ["source_file", "window_id"]
CLASS_ORDER = ["plat", "gauche", "droite", "avant", "arriere"]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Entraine un modele ML pour reconnaitre l'orientation.")
    parser.add_argument("--data-dir", type=Path, default=DEFAULT_DATA_DIR, help="Dossier contenant les CSV bruts.")
    parser.add_argument(
        "--features-file",
        type=Path,
        default=DEFAULT_FEATURES_PATH,
        help="CSV complet de features prepare par prepare_dataset.py.",
    )
    parser.add_argument(
        "--train-file",
        type=Path,
        default=DEFAULT_TRAIN_FEATURES_PATH,
        help="CSV des features d'entrainement prepare par prepare_dataset.py.",
    )
    parser.add_argument(
        "--test-file",
        type=Path,
        default=DEFAULT_TEST_FEATURES_PATH,
        help="CSV des features de test prepare par prepare_dataset.py.",
    )
    parser.add_argument(
        "--from-raw",
        action="store_true",
        help="Forcer l'extraction des features depuis data/raw au lieu d'utiliser features_windows.csv.",
    )
    parser.add_argument("--model-path", type=Path, default=DEFAULT_MODEL_PATH, help="Chemin du modele sauvegarde.")
    parser.add_argument("--plots-dir", type=Path, default=DEFAULT_PLOTS_DIR, help="Dossier de sortie des figures.")
    parser.add_argument("--report-path", type=Path, default=DEFAULT_REPORT_PATH, help="Fichier texte des resultats.")
    parser.add_argument("--window-size", type=int, default=100, help="Nombre d'echantillons par fenetre.")
    parser.add_argument("--step-size", type=int, default=100, help="Pas entre deux fenetres.")
    parser.add_argument("--test-size", type=float, default=0.25, help="Proportion des donnees pour le test.")
    parser.add_argument("--random-state", type=int, default=42, help="Graine aleatoire.")
    return parser.parse_args()


def read_csv_auto(csv_file: Path) -> pd.DataFrame:
    return pd.read_csv(csv_file, sep=None, engine="python")


def load_prepared_features(features_file: Path) -> pd.DataFrame:
    if not features_file.exists():
        raise SystemExit(
            f"Fichier de features introuvable : {features_file}\n"
            "Lance d'abord : python src/prepare_dataset.py"
        )

    features = read_csv_auto(features_file)

    if "label" not in features.columns:
        raise SystemExit("Le fichier de features doit contenir une colonne label.")

    return features


def load_feature_data(data_dir: Path, window_size: int, step_size: int) -> pd.DataFrame:
    csv_files = sorted(data_dir.glob("*.csv"))

    if not csv_files:
        raise SystemExit(f"Aucun fichier CSV trouve dans {data_dir}. Lance d'abord collect_data.py.")

    feature_frames = []

    for csv_file in csv_files:
        data = read_csv_auto(csv_file)
        features = make_feature_dataframe(data, window_size=window_size, step_size=step_size)

        if features.empty:
            print(f"Ignore {csv_file.name}: pas assez de lignes pour une fenetre de {window_size}.")
            continue

        feature_frames.append(features)

    if not feature_frames:
        raise SystemExit("Aucune fenetre exploitable. Collecter plus de donnees ou reduire --window-size.")

    return pd.concat(feature_frames, ignore_index=True)


def split_data(features: pd.DataFrame, test_size: float, random_state: int):
    columns_to_drop = ["label", *METADATA_COLUMNS]
    x = features.drop(columns=[column for column in columns_to_drop if column in features.columns])
    x = x.select_dtypes(include="number")
    y = features["label"]

    if x.empty:
        raise SystemExit("Aucune colonne numerique de features disponible pour l'entrainement.")

    if y.nunique() < 2:
        raise SystemExit("Il faut au moins deux classes differentes pour entrainer un modele utile.")

    stratify = y if y.value_counts().min() >= 2 else None

    try:
        return train_test_split(
            x,
            y,
            test_size=test_size,
            random_state=random_state,
            stratify=stratify,
        )
    except ValueError:
        print("Split stratifie impossible avec ce volume de donnees. Split simple utilise.")
        return train_test_split(x, y, test_size=test_size, random_state=random_state)


def build_xy(features: pd.DataFrame):
    columns_to_drop = ["label", *METADATA_COLUMNS]
    x = features.drop(columns=[column for column in columns_to_drop if column in features.columns])
    x = x.select_dtypes(include="number")
    y = features["label"]

    if x.empty:
        raise SystemExit("Aucune colonne numerique de features disponible pour l'entrainement.")

    return x, y


def ordered_labels(y_train: pd.Series, y_test: pd.Series) -> list[str]:
    labels = list(pd.concat([y_train, y_test]).unique())
    known_labels = [label for label in CLASS_ORDER if label in labels]
    other_labels = sorted(label for label in labels if label not in CLASS_ORDER)
    return known_labels + other_labels


def save_confusion_matrix_plot(
    matrix,
    labels: list[str],
    plots_dir: Path,
) -> Path:
    plots_dir.mkdir(parents=True, exist_ok=True)
    output_path = plots_dir / "confusion_matrix.png"

    display = ConfusionMatrixDisplay(confusion_matrix=matrix, display_labels=labels)
    fig, ax = plt.subplots(figsize=(8, 7))
    display.plot(ax=ax, cmap="Blues", values_format="d", colorbar=False)
    ax.set_title("Matrice de confusion - RandomForest")
    ax.set_xlabel("Classe predite")
    ax.set_ylabel("Classe reelle")
    fig.tight_layout()
    fig.savefig(output_path, dpi=150)
    plt.close(fig)

    return output_path


def save_training_report(
    report_path: Path,
    accuracy: float,
    class_report: str,
    matrix_df: pd.DataFrame,
    train_counts: pd.Series,
    test_counts: pd.Series,
    model_path: Path,
    confusion_matrix_path: Path,
) -> None:
    report_path.parent.mkdir(parents=True, exist_ok=True)

    content = [
        "Resultats d'entrainement",
        "=========================",
        "",
        "Modele : RandomForestClassifier",
        f"Modele sauvegarde : {model_path}",
        f"Matrice de confusion : {confusion_matrix_path}",
        "",
        f"Accuracy : {accuracy:.3f}",
        "",
        "Repartition train :",
        train_counts.to_string(),
        "",
        "Repartition test :",
        test_counts.to_string(),
        "",
        "Classification report :",
        class_report,
        "",
        "Matrice de confusion :",
        matrix_df.to_string(),
        "",
    ]

    report_path.write_text("\n".join(content), encoding="utf-8")


def main() -> None:
    args = parse_args()

    if args.from_raw:
        features = load_feature_data(args.data_dir, args.window_size, args.step_size)
        data_source = args.data_dir
        print(f"{len(features)} fenetres de features chargees.")
        print(f"Source : {data_source}")
        print("Repartition des classes :")
        print(features["label"].value_counts().to_string())
        x_train, x_test, y_train, y_test = split_data(features, args.test_size, args.random_state)
        train_counts = y_train.value_counts().sort_index()
        test_counts = y_test.value_counts().sort_index()
    else:
        train_features = load_prepared_features(args.train_file)
        test_features = load_prepared_features(args.test_file)
        print(f"{len(train_features)} fenetres train chargees.")
        print(f"{len(test_features)} fenetres test chargees.")
        print(f"Source train : {args.train_file}")
        print(f"Source test : {args.test_file}")
        print("Repartition train :")
        print(train_features["label"].value_counts().sort_index().to_string())
        print("Repartition test :")
        print(test_features["label"].value_counts().sort_index().to_string())
        x_train, y_train = build_xy(train_features)
        x_test, y_test = build_xy(test_features)
        train_counts = y_train.value_counts().sort_index()
        test_counts = y_test.value_counts().sort_index()

    feature_columns = list(x_train.columns)
    x_test = x_test.reindex(columns=feature_columns)

    model = RandomForestClassifier(
        n_estimators=200,
        random_state=args.random_state,
        class_weight="balanced",
    )
    model.fit(x_train, y_train)

    y_pred = model.predict(x_test)
    accuracy = accuracy_score(y_test, y_pred)
    class_report = classification_report(y_test, y_pred, zero_division=0)

    print("\nAccuracy :")
    print(f"{accuracy:.3f}")

    print("\nClassification report :")
    print(class_report)

    labels = ordered_labels(y_train, y_test)
    matrix = confusion_matrix(y_test, y_pred, labels=labels)
    matrix_df = pd.DataFrame(matrix, index=[f"true_{label}" for label in labels], columns=[f"pred_{label}" for label in labels])

    print("Matrice de confusion :")
    print(matrix_df.to_string())

    confusion_matrix_path = save_confusion_matrix_plot(matrix, labels, args.plots_dir)

    artifact = {
        "model": model,
        "feature_columns": feature_columns,
        "sensor_columns": SENSOR_COLUMNS,
        "window_size": args.window_size,
        "step_size": args.step_size,
        "labels": labels,
    }

    args.model_path.parent.mkdir(parents=True, exist_ok=True)

    with args.model_path.open("wb") as file:
        pickle.dump(artifact, file)

    save_training_report(
        report_path=args.report_path,
        accuracy=accuracy,
        class_report=class_report,
        matrix_df=matrix_df,
        train_counts=train_counts,
        test_counts=test_counts,
        model_path=args.model_path,
        confusion_matrix_path=confusion_matrix_path,
    )

    print(f"\nModele sauvegarde dans : {args.model_path}")
    print(f"Matrice de confusion sauvegardee dans : {confusion_matrix_path}")
    print(f"Rapport texte sauvegarde dans : {args.report_path}")


if __name__ == "__main__":
    main()
