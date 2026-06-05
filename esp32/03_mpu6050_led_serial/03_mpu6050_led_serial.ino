#include <Wire.h>

const int I2C_SDA = 21;
const int I2C_SCL = 22;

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

const int LED_COUNT = sizeof(LED_PINS) / sizeof(LED_PINS[0]);

const byte MPU6050_ADDR = 0x68;
const byte REG_PWR_MGMT_1 = 0x6B;
const byte REG_ACCEL_CONFIG = 0x1C;
const byte REG_GYRO_CONFIG = 0x1B;
const byte REG_ACCEL_XOUT_H = 0x3B;

struct SensorData {
  int16_t accX;
  int16_t accY;
  int16_t accZ;
  int16_t gyroX;
  int16_t gyroY;
  int16_t gyroZ;
};

void allLedsOff() {
  for (int i = 0; i < LED_COUNT; i++) {
    digitalWrite(LED_PINS[i], LOW);
  }
}

void setOnlyLed(int ledPin) {
  allLedsOff();
  digitalWrite(ledPin, HIGH);
}

void handleCommand(char command) {
  if (command >= 'a' && command <= 'z') {
    command = command - 32;
  }

  switch (command) {
    case 'G':
      setOnlyLed(LED_GAUCHE);
      break;
    case 'D':
      setOnlyLed(LED_DROITE);
      break;
    case 'A':
      setOnlyLed(LED_AVANT);
      break;
    case 'R':
      setOnlyLed(LED_ARRIERE);
      break;
    case 'M':
      setOnlyLed(LED_MILIEU);
      break;
    case '\n':
    case '\r':
    case ' ':
      break;
    default:
      allLedsOff();
      break;
  }
}

void readSerialCommands() {
  while (Serial.available() > 0) {
    char command = Serial.read();
    handleCommand(command);
  }
}

void writeRegister(byte reg, byte value) {
  Wire.beginTransmission(MPU6050_ADDR);
  Wire.write(reg);
  Wire.write(value);
  Wire.endTransmission(true);
}

int16_t readInt16() {
  byte highByte = Wire.read();
  byte lowByte = Wire.read();
  return (int16_t)((highByte << 8) | lowByte);
}

bool readMpu6050(SensorData &data) {
  Wire.beginTransmission(MPU6050_ADDR);
  Wire.write(REG_ACCEL_XOUT_H);

  if (Wire.endTransmission(false) != 0) {
    return false;
  }

  int bytesRead = Wire.requestFrom(MPU6050_ADDR, (byte)14, (byte)true);

  if (bytesRead != 14) {
    return false;
  }

  data.accX = readInt16();
  data.accY = readInt16();
  data.accZ = readInt16();
  readInt16(); // Temperature non utilisee.
  data.gyroX = readInt16();
  data.gyroY = readInt16();
  data.gyroZ = readInt16();

  return true;
}

void printCsv(const SensorData &data) {
  Serial.print(data.accX);
  Serial.print(',');
  Serial.print(data.accY);
  Serial.print(',');
  Serial.print(data.accZ);
  Serial.print(',');
  Serial.print(data.gyroX);
  Serial.print(',');
  Serial.print(data.gyroY);
  Serial.print(',');
  Serial.println(data.gyroZ);
}

void setup() {
  Serial.begin(115200);
  delay(1000);

  for (int i = 0; i < LED_COUNT; i++) {
    pinMode(LED_PINS[i], OUTPUT);
    digitalWrite(LED_PINS[i], LOW);
  }

  Wire.begin(I2C_SDA, I2C_SCL);
  Wire.setClock(400000);

  writeRegister(REG_PWR_MGMT_1, 0x00); // Reveil du MPU6050.
  writeRegister(REG_ACCEL_CONFIG, 0x00); // +/- 2g.
  writeRegister(REG_GYRO_CONFIG, 0x00); // +/- 250 deg/s.
  delay(200);

  Serial.println("accX,accY,accZ,gyroX,gyroY,gyroZ");
}

void loop() {
  readSerialCommands();

  SensorData data;

  if (readMpu6050(data)) {
    printCsv(data);
  } else {
    Serial.println("ERROR_MPU6050_READ");
  }

  delay(50);
}

