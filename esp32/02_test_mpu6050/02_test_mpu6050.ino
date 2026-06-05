#include <Wire.h>

const int I2C_SDA = 21;
const int I2C_SCL = 22;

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

  Wire.begin(I2C_SDA, I2C_SCL);
  Wire.setClock(400000);

  writeRegister(REG_PWR_MGMT_1, 0x00); // Reveil du MPU6050.
  writeRegister(REG_ACCEL_CONFIG, 0x00); // +/- 2g.
  writeRegister(REG_GYRO_CONFIG, 0x00); // +/- 250 deg/s.
  delay(200);

  Serial.println("accX,accY,accZ,gyroX,gyroY,gyroZ");
}

void loop() {
  SensorData data;

  if (readMpu6050(data)) {
    printCsv(data);
  } else {
    Serial.println("ERROR_MPU6050_READ");
  }

  delay(50);
}

