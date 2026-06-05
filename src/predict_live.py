from __future__ import annotations

import argparse
import pickle
import time
from collections import deque
from pathlib import Path

import pandas as pd
import serial

from feature_extraction import SENSOR_COLUMNS, extract_features_from_window


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MODEL_PATH = PROJECT_ROOT / "models" / "model.pkl"

COMMAND_BY_LABEL = {
    "gauche": "G",
    "droite": "D",
    "avant": "A",
    "arriere": "R",
    "plat": "M",
    "milieu": "M",
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Prediction temps reel et commande des LEDs ESP32.")
    parser.add_argument("--port", help="Port serie de l'ESP32, exemple COM3 ou /dev/ttyUSB0.")
    parser.add_argument("--baud", type=int, default=115200, help="Vitesse serie. Defaut: 115200.")
    parser.add_argument("--model-path", type=Path, default=DEFAULT_MODEL_PATH, help="Chemin du modele .pkl.")
    parser.add_argument("--window-size", type=int, help="Nombre d'echantillons par fenetre. Defaut: valeur du modele.")
    parser.add_argument("--predict-every", type=int, default=10, help="Nombre de nouvelles mesures entre deux predictions.")
    return parser.parse_args()


def parse_sensor_line(line: str) -> list[float] | None:
    parts = line.strip().split(",")

    if len(parts) != 6:
        return None

    try:
        return [float(part) for part in parts]
    except ValueError:
        return None


def load_model(model_path: Path) -> dict:
    if not model_path.exists():
        raise SystemExit(f"Modele introuvable : {model_path}. Lance d'abord train_model.py.")

    with model_path.open("rb") as file:
        artifact = pickle.load(file)

    if isinstance(artifact, dict) and "model" in artifact:
        return artifact

    return {
        "model": artifact,
        "feature_columns": None,
        "sensor_columns": SENSOR_COLUMNS,
        "window_size": 50,
    }


def main() -> None:
    args = parse_args()
    artifact = load_model(args.model_path)

    model = artifact["model"]
    feature_columns = artifact.get("feature_columns")
    window_size = args.window_size or artifact.get("window_size", 50)
    port = args.port or input("Port serie ESP32, exemple COM3 : ").strip()

    if args.predict_every <= 0:
        raise SystemExit("--predict-every doit etre strictement positif.")

    window = deque(maxlen=window_size)
    samples_since_prediction = 0
    last_command = None

    print(f"Connexion a {port} a {args.baud} bauds...")

    with serial.Serial(port, args.baud, timeout=1) as ser:
        time.sleep(2)
        ser.reset_input_buffer()
        print("Prediction en temps reel. Ctrl+C pour arreter.")

        while True:
            raw_line = ser.readline().decode("utf-8", errors="ignore").strip()
            values = parse_sensor_line(raw_line)

            if values is None:
                continue

            window.append(values)
            samples_since_prediction += 1

            if len(window) < window_size or samples_since_prediction < args.predict_every:
                continue

            samples_since_prediction = 0
            window_df = pd.DataFrame(list(window), columns=SENSOR_COLUMNS)
            feature_row = extract_features_from_window(window_df)
            x_live = pd.DataFrame([feature_row])

            if feature_columns is not None:
                x_live = x_live.reindex(columns=feature_columns)

            predicted_label = str(model.predict(x_live)[0])
            command = COMMAND_BY_LABEL.get(predicted_label)

            if command is None:
                print(f"Classe inconnue predite : {predicted_label}")
                continue

            if command != last_command:
                ser.write((command + "\n").encode("utf-8"))
                last_command = command
                print(f"{time.strftime('%H:%M:%S')} | prediction={predicted_label} | commande={command}")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nArret de la prediction.")

