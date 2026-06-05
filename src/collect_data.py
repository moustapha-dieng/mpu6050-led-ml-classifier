from __future__ import annotations

import time
from datetime import datetime
from pathlib import Path

import pandas as pd
import serial


PORT = "COM6"
BAUD = 115200
LABEL = "arriere"  # Change ici : plat, gauche, droite, avant, arriere
DURATION_SECONDS = 300  # Mets 240 pour 4 min, 300 pour 5 min

VALID_LABELS = ["plat", "gauche", "droite", "avant", "arriere"]

PROJECT_ROOT = Path(__file__).resolve().parents[1]
OUTPUT_DIR = PROJECT_ROOT / "data" / "raw"

CSV_COLUMNS = [
    "timestamp",
    "accX",
    "accY",
    "accZ",
    "gyroX",
    "gyroY",
    "gyroZ",
    "label",
]


def parse_sensor_line(line: str) -> list[float] | None:
    parts = line.strip().split(",")

    if len(parts) != 6:
        return None

    try:
        return [float(part) for part in parts]
    except ValueError:
        return None


def main() -> None:
    if LABEL not in VALID_LABELS:
        raise SystemExit(f"Label invalide : {LABEL}. Choisir parmi {VALID_LABELS}")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    rows = []

    print(f"Port serie : {PORT}")
    print(f"Label : {LABEL}")
    print(f"Duree : {DURATION_SECONDS} secondes")
    print("Connexion a l'ESP32...")

    with serial.Serial(PORT, BAUD, timeout=1) as ser:
        time.sleep(2)
        ser.reset_input_buffer()

        print("Collecte en cours...")
        start_time = time.time()
        end_time = start_time + DURATION_SECONDS

        while time.time() < end_time:
            raw_line = ser.readline().decode("utf-8", errors="ignore").strip()
            values = parse_sensor_line(raw_line)

            if values is None:
                continue

            rows.append([time.time(), *values, LABEL])

    if not rows:
        raise SystemExit("Aucune donnee valide recue. Verifie le port COM6 et le sketch ESP32.")

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_path = OUTPUT_DIR / f"{timestamp}_{LABEL}.csv"

    data = pd.DataFrame(rows, columns=CSV_COLUMNS)
    data.to_csv(output_path, index=False)

    print(f"Collecte terminee.")
    print(f"{len(data)} lignes sauvegardees dans : {output_path}")


if __name__ == "__main__":
    main()