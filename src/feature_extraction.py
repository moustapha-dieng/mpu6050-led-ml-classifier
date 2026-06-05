from __future__ import annotations

import numpy as np
import pandas as pd


SENSOR_COLUMNS = ["accX", "accY", "accZ", "gyroX", "gyroY", "gyroZ"]


def rms(values: np.ndarray) -> float:
    """Calcule la valeur RMS d'un signal."""
    return float(np.sqrt(np.mean(np.square(values))))


def extract_features_from_window(
    window: pd.DataFrame,
    sensor_columns: list[str] | None = None,
) -> dict[str, float]:
    """Extrait des statistiques simples pour une fenetre de mesures."""
    columns = sensor_columns or SENSOR_COLUMNS
    features: dict[str, float] = {}

    for column in columns:
        values = pd.to_numeric(window[column], errors="coerce").dropna().to_numpy(dtype=float)

        if values.size == 0:
            raise ValueError(f"La colonne {column} ne contient aucune valeur numerique.")

        features[f"{column}_mean"] = float(np.mean(values))
        features[f"{column}_std"] = float(np.std(values, ddof=0))
        features[f"{column}_min"] = float(np.min(values))
        features[f"{column}_max"] = float(np.max(values))
        features[f"{column}_range"] = float(np.max(values) - np.min(values))
        features[f"{column}_rms"] = rms(values)

    return features


def make_feature_dataframe(
    data: pd.DataFrame,
    window_size: int = 50,
    step_size: int = 25,
    sensor_columns: list[str] | None = None,
    label_column: str = "label",
) -> pd.DataFrame:
    """Transforme des mesures brutes en lignes de features par fenetre."""
    columns = sensor_columns or SENSOR_COLUMNS

    if window_size <= 0:
        raise ValueError("window_size doit etre strictement positif.")
    if step_size <= 0:
        raise ValueError("step_size doit etre strictement positif.")

    missing_columns = [column for column in columns if column not in data.columns]
    if missing_columns:
        raise ValueError(f"Colonnes manquantes : {missing_columns}")

    records = []

    for start in range(0, len(data) - window_size + 1, step_size):
        window = data.iloc[start : start + window_size]
        record = extract_features_from_window(window, columns)

        if label_column in window.columns:
            labels = window[label_column].dropna()
            if not labels.empty:
                record[label_column] = labels.mode().iloc[0]

        records.append(record)

    return pd.DataFrame(records)

