# Rapport de projet

## Titre

Reconnaissance d'orientation avec ESP32, MPU6050 et machine learning.

## 1. Introduction

Ce projet a pour objectif de realiser un systeme capable de reconnaitre automatiquement l'orientation d'un montage electronique a partir des donnees d'un capteur inertiel MPU6050.

La prediction est effectuee avec Python et un modele de machine learning. Le resultat est ensuite envoye a un ESP32, qui allume une LED correspondant a la position detectee.

Les cinq classes etudiees sont :

| Classe | Description |
| --- | --- |
| `plat` | montage pose a plat |
| `gauche` | montage incline a gauche |
| `droite` | montage incline a droite |
| `avant` | montage incline vers l'avant |
| `arriere` | montage incline vers l'arriere |

## 2. Materiel utilise

- ESP32 DevKit
- Capteur MPU6050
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
| SDA | GPIO21 |
| SCL | GPIO22 |

Les broches GPIO21 et GPIO22 sont utilisees pour la communication I2C.

### LEDs

| Position | GPIO |
| --- | --- |
| Gauche | GPIO15 |
| Droite | GPIO4 |
| Avant | GPIO16 |
| Arriere | GPIO17 |
| Plat / milieu | GPIO5 |

Chaque LED est branchee avec une resistance en serie :

```text
GPIO ESP32 -> resistance -> LED -> GND
```

## 4. Acquisition des donnees

Le MPU6050 fournit les donnees suivantes :

```text
accX, accY, accZ, gyroX, gyroY, gyroZ
```

L'ESP32 envoie ces valeurs au PC via le port serie. Pendant la collecte, un label est associe a chaque acquisition.

Le format des donnees brutes est :

```text
timestamp, accX, accY, accZ, gyroX, gyroY, gyroZ, label
```

Une acquisition d'environ 5 minutes a ete realisee pour chaque classe :

```text
plat, gauche, droite, avant, arriere
```

## 5. Preparation du dataset

Les fichiers bruts sont d'abord regroupes dans un seul fichier :

```text
data/processed/all_raw_data.csv
```

Ensuite, chaque acquisition est decoupee en fenetres de taille fixe :

```text
window_size = 100
step_size = 100
```

Les fenetres brutes sont sauvegardees dans des dossiers separes par classe :

```text
data/processed/windows/plat/
data/processed/windows/gauche/
data/processed/windows/droite/
data/processed/windows/avant/
data/processed/windows/arriere/
```

Pour chaque fenetre, des caracteristiques statistiques sont calculees sur les six signaux :

- moyenne ;
- ecart-type ;
- minimum ;
- maximum ;
- amplitude ;
- RMS.

Le dataset final de features est sauvegarde dans :

```text
data/processed/features_windows.csv
```

## 6. Separation train/test

Comme dans le pipeline classique de machine learning vu en cours, les donnees sont separees en deux jeux :

```text
features_train.csv
features_test.csv
```

La repartition actuelle est :

| Jeu | Nombre de fenetres | Repartition |
| --- | ---: | --- |
| Train | 225 | 45 fenetres par classe |
| Test | 75 | 15 fenetres par classe |
| Total | 300 | 60 fenetres par classe |

Cette separation permet d'entrainer le modele sur un premier ensemble de donnees, puis de l'evaluer sur des donnees non utilisees pendant l'apprentissage.

## 7. Visualisation des donnees

Plusieurs visualisations sont generees pour verifier la coherence du dataset.

### Equilibre des classes

Le fichier suivant montre le nombre de fenetres pour chaque classe dans les jeux train et test :

```text
data/processed/plots/class_balance_train_test.png
```

Cette figure permet de verifier que les classes sont bien equilibrees.

### Separation des positions

Les angles `roll` et `pitch` sont calcules a partir de l'accelerometre pour visualiser les orientations :

```text
roll  : tendance gauche / droite
pitch : tendance avant / arriere
```

Figures generees :

```text
data/processed/plots/windows_overlay/classes_roll_pitch_scatter.png
data/processed/plots/windows_overlay/classes_roll_pitch_overlay.png
```

Ces graphes permettent de verifier visuellement si les positions forment des groupes distincts.

## 8. Modele de machine learning

Le probleme est une classification supervisee multiclasse.

Le modele choisi est un :

```text
RandomForestClassifier
```

Parametres utilises :

```python
RandomForestClassifier(
    n_estimators=200,
    random_state=42,
    class_weight="balanced"
)
```

Ce modele est adapte car les donnees finales sont tabulaires. Chaque ligne correspond a une fenetre, et chaque colonne correspond a une feature statistique.

## 9. Resultats

Sur le jeu de test actuel, le modele obtient :

```text
Accuracy = 0.987
```

Le rapport de classification obtenu est :

```text
              precision    recall  f1-score   support

     arriere       1.00      1.00      1.00        15
       avant       1.00      1.00      1.00        15
      droite       1.00      1.00      1.00        15
      gauche       1.00      0.93      0.97        15
        plat       0.94      1.00      0.97        15

    accuracy                           0.99        75
   macro avg       0.99      0.99      0.99        75
weighted avg       0.99      0.99      0.99        75
```

La matrice de confusion est sauvegardee ici :

```text
data/processed/plots/confusion_matrix.png
```

La seule erreur observee dans ce test est :

```text
une fenetre de la classe gauche est predite comme plat
```

## 10. Prediction en temps reel

En prediction temps reel, Python lit les donnees envoyees par l'ESP32, construit une fenetre de mesures, extrait les memes features que pendant l'entrainement, puis predit la classe.

La classe predite est transformee en commande serie :

| Classe predite | Commande | LED |
| --- | --- | --- |
| `gauche` | `G` | LED gauche |
| `droite` | `D` | LED droite |
| `avant` | `A` | LED avant |
| `arriere` | `R` | LED arriere |
| `plat` | `M` | LED milieu |

Le sketch ESP32 allume uniquement la LED correspondant a la commande recue.

## 11. Discussion

Les resultats sont encourageants : les classes sont equilibrees, la matrice de confusion contient tres peu d'erreurs, et le test en temps reel permet de piloter les LEDs.

Cependant, il faut rester prudent. Les donnees proviennent d'un protocole controle, avec un meme montage et un nombre limite de sessions. Le modele peut etre moins performant si les conditions changent fortement.

Une evaluation plus robuste consisterait a collecter plusieurs acquisitions independantes par classe, puis a reserver certaines acquisitions completes pour le test.

## 12. Limites

- Une seule grande acquisition par classe a ete utilisee.
- La separation train/test est faite au niveau des fenetres.
- Le modele tourne sur le PC, pas directement sur l'ESP32.
- Les resultats dependent de l'orientation physique du montage pendant la collecte.
- Les mouvements rapides peuvent perturber les mesures du gyroscope.

## 13. Ameliorations possibles

- Collecter plusieurs sessions independantes par classe.
- Tester le modele sur des acquisitions completes jamais vues.
- Ajouter `roll` et `pitch` comme features d'entrainement.
- Comparer RandomForest avec KNN et DecisionTree.
- Ajouter un vote majoritaire sur les dernieres predictions.
- Ajouter un seuil de confiance avant de changer la LED.
- Creer une petite interface graphique pour afficher la classe predite.

## 14. Commandes de reproduction

Preparer le dataset :

```powershell
python .\src\prepare_dataset.py
```

Tracer l'equilibre des classes :

```powershell
python .\src\plot_class_balance.py
```

Tracer la separation des classes :

```powershell
python .\src\plot_windows_overlay.py --windows-per-class 20
```

Entrainer et evaluer le modele :

```powershell
python .\src\train_model.py
```

Tester en temps reel :

```powershell
python .\src\predict_live.py --port COM5
```

