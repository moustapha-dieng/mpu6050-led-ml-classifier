# Branchement

## MPU6050

| MPU6050 | ESP32 DevKit |
| --- | --- |
| VCC | 3V3 |
| GND | GND |
| SDA | GPIO21 / D21 |
| SCL | GPIO22 / D22 |

Le projet utilise explicitement `Wire.begin(21, 22)` pour imposer SDA sur GPIO21 et SCL sur GPIO22.

## LEDs

| LED | GPIO |
| --- | --- |
| Gauche | GPIO15 |
| Droite | GPIO4 |
| Avant | GPIO16 |
| Arriere | GPIO17 |
| Milieu / plat | GPIO5 |

Pour chaque LED :

```text
GPIO ESP32 -> resistance 220 ohms ou 330 ohms -> patte longue LED
patte courte LED -> GND
```

## Conseils de test

1. Tester d'abord les LEDs avec `01_test_leds.ino`.
2. Tester ensuite le MPU6050 avec `02_test_mpu6050.ino`.
3. Utiliser `03_mpu6050_led_serial.ino` seulement quand les deux tests precedents sont corrects.

Si une LED ne s'allume pas, verifier son sens : la patte longue va vers la resistance et le GPIO, la patte courte va vers GND.

