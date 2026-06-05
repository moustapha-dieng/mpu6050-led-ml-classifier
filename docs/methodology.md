# Methodologie

## Objectif

Le systeme doit reconnaitre cinq orientations du montage :

- `plat`
- `gauche`
- `droite`
- `avant`
- `arriere`

La sortie du modele est transformee en commande serie pour piloter une LED.

## Acquisition

L'ESP32 lit les donnees brutes du MPU6050 :

```text
accX,accY,accZ,gyroX,gyroY,gyroZ
```

Les mesures sont envoyees au PC au format CSV via le port serie a `115200 bauds`.

Pendant la collecte, l'utilisateur indique manuellement le label correspondant a la position du montage. Chaque ligne sauvegardee contient :

```text
timestamp,accX,accY,accZ,gyroX,gyroY,gyroZ,label
```

## Features

Les donnees brutes sont decoupees en fenetres temporelles. Pour chaque axe et chaque fenetre, on calcule :

- moyenne ;
- ecart-type ;
- minimum ;
- maximum ;
- amplitude ;
- RMS.

Ces features sont simples, interpretables et suffisantes pour une premiere version etudiante.

## Modele

Le modele choisi est un `RandomForestClassifier`.

Raisons :

- il fonctionne bien sur des features tabulaires ;
- il demande peu de pretraitement ;
- il est robuste pour une premiere version ;
- il est facile a expliquer a l'oral.

## Evaluation

Le script `train_model.py` affiche :

- l'accuracy ;
- un rapport de classification ;
- une matrice de confusion.

Il ne faut pas conclure que le modele est performant avant d'avoir collecte des donnees reelles, equilibrees et testees dans des conditions proches de l'utilisation finale.

## Limites

- Les donnees peuvent dependre du montage physique exact.
- Un mouvement rapide peut perturber les mesures du gyroscope.
- Si les classes sont collectees trop proprement, le modele peut mal generaliser.
- Une validation croisee ou des sessions de test separees seraient preferables pour une evaluation plus solide.

