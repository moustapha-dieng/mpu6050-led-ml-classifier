# MPU6050 LED ML Classifier

Projet etudiant de data science / machine learning avec un ESP32, un capteur MPU6050, Python et 5 LEDs.

Le but est de reconnaitre automatiquement l'orientation d'un montage electronique, puis d'allumer une LED correspondant a la position detectee.

## 1. Objectif

Le systeme doit reconnaitre 5 classes :

| Classe | Signification | Commande envoyee a l'ESP32 |
| --- | --- | --- |
| `plat` | montage a plat / milieu | `M` |
| `gauche` | montage incline a gauche | `G` |
| `droite` | montage incline a droite | `D` |
| `avant` | montage incline vers l'avant | `A` |
| `arriere` | montage incline vers l'arriere | `R` |

La prediction est faite sur le PC avec Python. L'ESP32 lit le MPU6050, envoie les donnees au PC, puis recoit une commande pour allumer une seule LED.

## 2. Materiel

- ESP32 DevKit
- MPU6050
- Breadboard
- 5 LEDs
- 5 resistances 220 ohms ou 330 ohms
- Fils Dupont
- PC avec Python

## 3. Branchement

### MPU6050

| MPU6050 | ESP32 |
| --- | --- |
| VCC | 3V3 |
| GND | GND |
| SDA | GPIO21 / D21 |
| SCL | GPIO22 / D22 |

Le code utilise explicitement :

```cpp
Wire.begin(21, 22);
```

### LEDs

| Position | GPIO ESP32 |
| --- | --- |
| Gauche | GPIO15 |
| Droite | GPIO4 |
| Avant | GPIO16 |
| Arriere | GPIO17 |
| Milieu / plat | GPIO5 |

Pour chaque LED :

```text
GPIO ESP32 -> resistance -> patte longue LED
patte courte LED -> GND
```

## 4. Structure du projet

```text
mpu6050-led-ml-classifier/
├── esp32/
│   ├── 01_test_leds/
│   ├── 02_test_mpu6050/
│   └── 03_mpu6050_led_serial/
├── data/
│   ├── raw/
│   └── processed/
├── src/
│   ├── collect_data.py
│   ├── prepare_dataset.py
│   ├── train_model.py
│   ├── predict_live.py
│   ├── feature_extraction.py
│   ├── plot_class_balance.py
│   └── plot_windows_overlay.py
├── models/
├── notebooks/
├── docs/
├── requirements.txt
└── README.md
```

## 5. Fonctionnement general

1. L'ESP32 lit les valeurs du MPU6050 :

```text
accX, accY, accZ, gyroX, gyroY, gyroZ
```

2. Python collecte les donnees et ajoute un label :

```text
plat, gauche, droite, avant, arriere
```

3. Les longues acquisitions sont decoupees en fenetres.

4. Pour chaque fenetre, des features statistiques sont calculees :

```text
mean, std, min, max, range, rms
```

5. Un modele `RandomForestClassifier` est entraine avec Scikit-Learn.

6. En temps reel, Python predit la classe et envoie une commande a l'ESP32.

7. L'ESP32 allume uniquement la LED correspondante.

## 6. Donnees collectees

Les acquisitions actuelles contiennent une session d'environ 5 minutes pour chaque classe :

```text
plat
gauche
droite
avant
arriere
```

Apres decoupage avec :

```text
window_size = 100
step_size = 100
```

le dataset contient :

| Jeu | Nombre de fenetres | Detail |
| --- | ---: | --- |
| Train | 225 | 45 fenetres par classe |
| Test | 75 | 15 fenetres par classe |
| Total | 300 | 60 fenetres par classe |

Les fichiers principaux generes sont :

```text
data/processed/all_raw_data.csv
data/processed/features_windows.csv
data/processed/features_train.csv
data/processed/features_test.csv
```

## 7. Modele utilise

Le modele retenu est :

```python
RandomForestClassifier(
    n_estimators=200,
    random_state=42,
    class_weight="balanced"
)
```

Ce choix est adapte car les donnees finales sont tabulaires : une ligne correspond a une fenetre et les colonnes correspondent aux features.

## 8. Resultats actuels

Sur le jeu de test actuel :

```text
Accuracy = 0.987
```

La matrice de confusion montre une seule erreur :

```text
une fenetre gauche est predite comme plat
```

Ces resultats sont encourageants, mais ils doivent rester interpretes comme une premiere validation. Pour une evaluation plus robuste, il faudrait collecter plusieurs acquisitions independantes et reserver certaines acquisitions completes au test.

Figures utiles pour le rapport :

```text
data/processed/plots/class_balance_train_test.png
data/processed/plots/windows_overlay/classes_roll_pitch_scatter.png
data/processed/plots/windows_overlay/classes_roll_pitch_overlay.png
data/processed/plots/confusion_matrix.png
```

## 9. Installation

Depuis le dossier du projet :

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Si VS Code utilise directement Python 3.14 :

```powershell
& 'C:\Users\tapha\AppData\Local\Programs\Python\Python314\python.exe' -m pip install -r requirements.txt
```

## 10. Commandes principales

Preparer les donnees :

```powershell
& 'C:\Users\tapha\AppData\Local\Programs\Python\Python314\python.exe' .\src\prepare_dataset.py
```

Tracer l'equilibre train/test :

```powershell
& 'C:\Users\tapha\AppData\Local\Programs\Python\Python314\python.exe' .\src\plot_class_balance.py
```

Tracer la separation des classes :

```powershell
& 'C:\Users\tapha\AppData\Local\Programs\Python\Python314\python.exe' .\src\plot_windows_overlay.py --windows-per-class 20
```

Entrainer et evaluer le modele :

```powershell
& 'C:\Users\tapha\AppData\Local\Programs\Python\Python314\python.exe' .\src\train_model.py
```

Lancer la prediction temps reel :

```powershell
& 'C:\Users\tapha\AppData\Local\Programs\Python\Python314\python.exe' .\src\predict_live.py --port COM5
```

## 11. Tests ESP32

1. Tester les LEDs :

```text
esp32/01_test_leds/01_test_leds.ino
```

2. Tester le MPU6050 :

```text
esp32/02_test_mpu6050/02_test_mpu6050.ino
```

3. Utiliser le sketch final :

```text
esp32/03_mpu6050_led_serial/03_mpu6050_led_serial.ino
```

## 12. Limites

- Les donnees proviennent d'un montage et d'un protocole precis.
- Une seule grande acquisition par classe limite la robustesse de l'evaluation.
- Les performances peuvent baisser si l'orientation ou la maniere de tenir le montage change beaucoup.
- Le modele tourne sur le PC, pas directement sur l'ESP32.

## 13. Ameliorations possibles

- Collecter plusieurs acquisitions independantes par classe.
- Reserver une acquisition complete par classe pour le test.
- Ajouter les angles `roll` et `pitch` comme features ML.
- Comparer RandomForest avec KNN et DecisionTree.
- Ajouter un vote majoritaire en prediction temps reel pour eviter les changements trop rapides de LED.
- Ajouter un seuil de confiance avant de changer la LED.

