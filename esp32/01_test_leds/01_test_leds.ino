const int LED_GAUCHE = 15;
const int LED_DROITE = 4;
const int LED_AVANT = 16;
const int LED_ARRIERE = 17;
const int LED_MILIEU = 5;

const int LED_PINS[] = {
  LED_GAUCHE,
  LED_DROITE,
  LED_AVANT,
  LED_ARRIERE,
  LED_MILIEU
};

const char* LED_NAMES[] = {
  "gauche",
  "droite",
  "avant",
  "arriere",
  "milieu"
};

const int LED_COUNT = sizeof(LED_PINS) / sizeof(LED_PINS[0]);

void allLedsOff() {
  for (int i = 0; i < LED_COUNT; i++) {
    digitalWrite(LED_PINS[i], LOW);
  }
}

void setup() {
  Serial.begin(115200);

  for (int i = 0; i < LED_COUNT; i++) {
    pinMode(LED_PINS[i], OUTPUT);
    digitalWrite(LED_PINS[i], LOW);
  }

  Serial.println("Test des 5 LEDs");
}

void loop() {
  for (int i = 0; i < LED_COUNT; i++) {
    allLedsOff();
    Serial.print("LED : ");
    Serial.println(LED_NAMES[i]);
    digitalWrite(LED_PINS[i], HIGH);
    delay(500);
  }

  allLedsOff();
}

